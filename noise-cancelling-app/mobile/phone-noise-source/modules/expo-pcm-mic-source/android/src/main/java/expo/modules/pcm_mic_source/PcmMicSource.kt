package expo.modules.pcm_mic_source

import android.Manifest
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import androidx.annotation.RequiresPermission
import expo.modules.kotlin.AppContext
import expo.modules.kotlin.jni.NativeArrayBuffer
import expo.modules.kotlin.sharedobjects.SharedObject
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import java.nio.ByteBuffer
import java.nio.ByteOrder

internal const val PCM_MIC_BUFFER = "pcmMicBuffer"
internal const val PCM_MIC_STATUS = "pcmMicStatus"

private const val DEFAULT_BUFFER_DURATION_MS = 100
private val FALLBACK_SAMPLE_RATES = intArrayOf(48000, 44100, 16000, 22050, 8000)

/**
 * Mirrors the limited set of [MediaRecorder.AudioSource] values the host app needs.
 * Anything outside this set falls back to [Source.DEFAULT] so the module never crashes
 * an old device that does not advertise a newer source constant.
 */
internal enum class AudioSourceKind(val mediaRecorderValue: Int) {
  DEFAULT(MediaRecorder.AudioSource.DEFAULT),
  MIC(MediaRecorder.AudioSource.MIC),
  UNPROCESSED(MediaRecorder.AudioSource.UNPROCESSED),
  VOICE_RECOGNITION(MediaRecorder.AudioSource.VOICE_RECOGNITION),
  VOICE_COMMUNICATION(MediaRecorder.AudioSource.VOICE_COMMUNICATION),
  VOICE_PERFORMANCE(MediaRecorder.AudioSource.VOICE_PERFORMANCE);

  companion object {
    fun fromName(name: String?): AudioSourceKind = when (name) {
      null, "", "default" -> DEFAULT
      "mic" -> MIC
      "unprocessed" -> UNPROCESSED
      "voice_recognition" -> VOICE_RECOGNITION
      "voice_communication" -> VOICE_COMMUNICATION
      "voice_performance" -> VOICE_PERFORMANCE
      else -> DEFAULT
    }
  }
}

private data class ResolvedAudioConfig(
  val sampleRate: Int,
  val channelCount: Int,
  val channelConfig: Int,
  val audioEncoding: Int,
  val bytesPerSample: Int,
  val bufferSize: Int,
  val readSize: Int,
)

class PcmMicSourceOptions(
  val sampleRate: Int = 48000,
  val channels: Int = 1,
  val encoding: String = "int16",
  val audioSource: String = "default",
)

/**
 * Owns a single [AudioRecord] for the lifetime of the shared object.
 *
 * Reconfiguring the source is a stop + new AudioRecord + start on the same instance.
 * The instance is never replaced; this is the structural OOM fix vs remounting the host.
 */
class PcmMicSource(
  appContext: AppContext,
  private var options: PcmMicSourceOptions,
) : SharedObject(appContext) {

  val id: String = java.util.UUID.randomUUID().toString()

  private val captureScope: CoroutineScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
  private var captureJob: Job? = null
  private var recorder: AudioRecord? = null
  private var resolved: ResolvedAudioConfig? = null
  private var isStreaming: Boolean = false
  private var startTimeNanos: Long = 0L
  private var currentSource: AudioSourceKind = AudioSourceKind.fromName(options.audioSource)
  private var currentSampleRate: Int = options.sampleRate
  private var currentChannels: Int = options.channels
  private var currentEncoding: String = options.encoding

  /** Reports the [MediaRecorder.AudioSource] value this stream is actually using. */
  val activeSourceValue: Int
    get() = currentSource.mediaRecorderValue

  @RequiresPermission(Manifest.permission.RECORD_AUDIO)
  fun start() {
    if (isStreaming) {
      return
    }
    ensureRecorder()
    recorder?.startRecording()
    startTimeNanos = System.nanoTime()
    isStreaming = true
    val active = recorder ?: return
    val config = resolved ?: return
    startCaptureLoop(active, config)
    emitStatus()
  }

  fun stop() {
    if (!isStreaming) {
      return
    }
    isStreaming = false
    captureJob?.cancel()
    captureJob = null
    try {
      recorder?.stop()
    } catch (_: IllegalStateException) {
      // AudioRecord raises this if stop() is called before start() returned; safe to ignore.
    }
    emitStatus()
  }

  /**
   * Reconfigure the same [AudioRecord] for a new [MediaRecorder.AudioSource].
   * Sample rate / channels / encoding are part of the AudioRecord constructor so they
   * only re-resolve if they changed; the source is always respected.
   */
  @RequiresPermission(Manifest.permission.RECORD_AUDIO)
  fun setAudioSource(name: String) {
    val newSource = AudioSourceKind.fromName(name)
    val newSampleRate = options.sampleRate
    val newChannels = options.channels
    val newEncoding = options.encoding
    val needsRebuild =
      newSource != currentSource
        || newSampleRate != currentSampleRate
        || newChannels != currentChannels
        || newEncoding != currentEncoding
    if (!needsRebuild) {
      return
    }
    val wasStreaming = isStreaming
    if (wasStreaming) {
      stop()
    }
    releaseRecorder()
    currentSource = newSource
    currentSampleRate = newSampleRate
    currentChannels = newChannels
    currentEncoding = newEncoding
    if (wasStreaming) {
      start()
    }
  }

  private fun ensureRecorder() {
    if (recorder != null) {
      return
    }
    val config = resolveConfig(currentSampleRate, currentChannels, currentEncoding)
    val built = buildRecorder(currentSource, config)
    recorder = built
    resolved = config
  }

  private fun resolveConfig(sampleRate: Int, channels: Int, encoding: String): ResolvedAudioConfig {
    val channelConfig = if (channels == 1) AudioFormat.CHANNEL_IN_MONO else AudioFormat.CHANNEL_IN_STEREO
    val audioEncoding = if (encoding == "float32") AudioFormat.ENCODING_PCM_FLOAT else AudioFormat.ENCODING_PCM_16BIT
    val bytesPerSample = if (audioEncoding == AudioFormat.ENCODING_PCM_FLOAT) 4 else 2
    val minBuffer = AudioRecord.getMinBufferSize(sampleRate, channelConfig, audioEncoding)
    if (minBuffer <= 0) {
      throw PcmMicSourceInitializationException(
        "AudioRecord.getMinBufferSize failed for ${sampleRate}Hz/${channels}ch/$encoding (minBuffer=$minBuffer).",
      )
    }
    val desiredBufferSize = (sampleRate * channels * bytesPerSample * DEFAULT_BUFFER_DURATION_MS) / 1000
    val bufferSize = maxOf(minBuffer, desiredBufferSize)
    val readSize = bufferSize
    return ResolvedAudioConfig(
      sampleRate = sampleRate,
      channelCount = channels,
      channelConfig = channelConfig,
      audioEncoding = audioEncoding,
      bytesPerSample = bytesPerSample,
      bufferSize = bufferSize,
      readSize = readSize,
    )
  }

  @RequiresPermission(Manifest.permission.RECORD_AUDIO)
  private fun buildRecorder(source: AudioSourceKind, config: ResolvedAudioConfig): AudioRecord {
    var lastError: Throwable? = null
    val sampleRateCandidates = (listOf(config.sampleRate) + FALLBACK_SAMPLE_RATES).distinct()
    for (candidate in sampleRateCandidates) {
      val effectiveConfig =
        if (candidate == config.sampleRate) config
        else resolveConfig(candidate, config.channelCount, if (config.audioEncoding == AudioFormat.ENCODING_PCM_FLOAT) "float32" else "int16")
      try {
        val built = AudioRecord(
          source.mediaRecorderValue,
          effectiveConfig.sampleRate,
          effectiveConfig.channelConfig,
          effectiveConfig.audioEncoding,
          effectiveConfig.bufferSize,
        )
        if (built.state != AudioRecord.STATE_INITIALIZED) {
          built.release()
          throw PcmMicSourceInitializationException(
            "AudioRecord reported STATE_UNINITIALIZED for ${source.name} @ ${effectiveConfig.sampleRate}Hz.",
          )
        }
        if (candidate != config.sampleRate) {
          // Resolved with a fallback rate; keep our local state consistent.
          resolved = effectiveConfig
        }
        return built
      } catch (error: Throwable) {
        lastError = error
      }
    }
    throw PcmMicSourceInitializationException(
      "Failed to build AudioRecord for ${source.name}: ${lastError?.message ?: "unknown error"}.",
    )
  }

  private fun releaseRecorder() {
    recorder?.let { active ->
      try {
        active.release()
      } catch (_: Throwable) {
        // release() on an uninitialized or already-released recorder is a no-op or throws
        // IllegalStateException; both are safe to ignore here.
      }
    }
    recorder = null
    resolved = null
  }

  private fun startCaptureLoop(active: AudioRecord, config: ResolvedAudioConfig) {
    val readSizeBytes = config.readSize
    captureJob = captureScope.launch {
      val byteBuffer = ByteBuffer.allocateDirect(readSizeBytes).order(ByteOrder.nativeOrder())
      while (isActive && isStreaming) {
        byteBuffer.clear()
        val bytesRead = active.read(byteBuffer, readSizeBytes, AudioRecord.READ_BLOCKING)
        if (bytesRead > 0) {
          byteBuffer.limit(bytesRead)
          emitBufferEvent(
            NativeArrayBuffer(byteBuffer),
            config.channelCount,
            config.sampleRate,
          )
        }
      }
    }
  }

  private fun emitBufferEvent(data: NativeArrayBuffer, channels: Int, sampleRate: Int) {
    val timestamp = (System.nanoTime() - startTimeNanos) / 1_000_000_000.0
    appContext?.mainQueue?.launch {
      emit(
        PCM_MIC_BUFFER,
        mapOf(
          "data" to data,
          "sampleRate" to sampleRate,
          "channels" to channels,
          "timestamp" to timestamp,
        ),
      )
    }
  }

  private fun emitStatus() {
    appContext?.mainQueue?.launch {
      emit(
        PCM_MIC_STATUS,
        mapOf("isStreaming" to isStreaming),
      )
    }
  }

  override fun sharedObjectDidRelease() {
    super.sharedObjectDidRelease()
    stop()
    releaseRecorder()
  }
}

class PcmMicSourceInitializationException(message: String) : RuntimeException(message)
