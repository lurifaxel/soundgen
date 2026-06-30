package com.anonymous.phonenoisesource.pcm_mic_source

import android.Manifest
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import androidx.annotation.RequiresPermission
import com.facebook.react.bridge.Arguments
import com.facebook.react.bridge.Promise
import com.facebook.react.bridge.ReactApplicationContext
import com.facebook.react.bridge.ReactContextBaseJavaModule
import com.facebook.react.bridge.ReactMethod
import com.facebook.react.bridge.ReadableMap
import com.facebook.react.bridge.WritableMap
import com.facebook.react.modules.core.DeviceEventManagerModule
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch

internal const val PCM_MIC_BUFFER_EVENT = "pcmMicBuffer"
internal const val PCM_MIC_STATUS_EVENT = "pcmMicStatus"

private const val DEFAULT_BUFFER_DURATION_MS = 100
private val FALLBACK_SAMPLE_RATES = intArrayOf(48000, 44100, 16000, 22050, 8000)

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

class PcmMicSourceModule(reactContext: ReactApplicationContext) :
  ReactContextBaseJavaModule(reactContext) {

  override fun getName(): String = NAME

  private val captureScope: CoroutineScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
  private var captureJob: Job? = null
  private var statusJob: Job? = null
  private var recorder: AudioRecord? = null
  private var resolved: ResolvedAudioConfig? = null
  private var isStreaming: Boolean = false
  private var startTimeNanos: Long = 0L
  @Volatile private var bufferCount: Long = 0L
  @Volatile private var lastBufferAtMs: Long = 0L
  @Volatile private var lastReadBytes: Int = 0
  private var currentSource: AudioSourceKind = AudioSourceKind.DEFAULT
  private var currentSampleRate: Int = 48000
  private var currentChannels: Int = 1
  private var currentEncoding: String = "int16"

  val activeSourceValue: Int
    get() = currentSource.mediaRecorderValue

  @ReactMethod
  fun create(options: ReadableMap, promise: Promise) {
    try {
      val sampleRate = if (options.hasKey("sampleRate")) options.getInt("sampleRate") else 48000
      val channels = if (options.hasKey("channels")) options.getInt("channels") else 1
      val encoding = if (options.hasKey("encoding")) options.getString("encoding") ?: "int16" else "int16"
      val audioSource = if (options.hasKey("audioSource")) options.getString("audioSource") else "default"

      releaseRecorder()
      // Brief sleep so the previous AudioRecord fully releases the mic resource
      // before the new one initializes. Without this, the new recorder can be
      // built but never receive data on some devices after a rapid remount.
      try { Thread.sleep(50) } catch (_: InterruptedException) {}
      currentSource = AudioSourceKind.fromName(audioSource)
      currentSampleRate = sampleRate
      currentChannels = channels
      currentEncoding = encoding
      val config = resolveConfig(currentSampleRate, currentChannels, currentEncoding)
      recorder = buildRecorder(currentSource, config)
      resolved = config
      isStreaming = false
      android.util.Log.d("PcmMicSource", "create: built recorder source=${'$'}{audioSource} sampleRate=${'$'}{sampleRate}")

      val result: WritableMap = Arguments.createMap()
      result.putInt("id", streamId)
      result.putInt("activeSourceValue", currentSource.mediaRecorderValue)
      result.putInt("sampleRate", config.sampleRate)
      result.putInt("channels", config.channelCount)
      promise.resolve(result)
    } catch (error: Throwable) {
      promise.reject("ERR_PCM_MIC_CREATE", error.message ?: "create failed", error)
    }
  }

  @RequiresPermission(Manifest.permission.RECORD_AUDIO)
  @ReactMethod
  fun start(promise: Promise) {
    try {
      if (isStreaming) {
        promise.resolve(true)
        return
      }
      val active = recorder ?: run {
        val config = resolveConfig(currentSampleRate, currentChannels, currentEncoding)
        recorder = buildRecorder(currentSource, config)
        resolved = config
        recorder!!
      }
      active.startRecording()
      android.util.Log.d("PcmMicSource", "startRecording done")
      startTimeNanos = System.nanoTime()
      bufferCount = 0L
      lastBufferAtMs = System.currentTimeMillis()
      lastReadBytes = 0
      isStreaming = true
      val config = resolved ?: throw PcmMicSourceException("no resolved config")
      startCaptureLoop(active, config)
      startStatusHeartbeat()
      android.util.Log.d("PcmMicSource", "startCaptureLoop launched")
      emitStatus()
      promise.resolve(true)
    } catch (error: Throwable) {
      promise.reject("ERR_PCM_MIC_START", error.message ?: "start failed", error)
    }
  }

  @ReactMethod
  fun stop(promise: Promise) {
    try {
      if (!isStreaming) {
        promise.resolve(true)
        return
      }
      android.util.Log.d("PcmMicSource", "stop: cancel captureJob and recorder.stop")
      isStreaming = false
      captureJob?.cancel()
      captureJob = null
      statusJob?.cancel()
      statusJob = null
      try {
        recorder?.stop()
        android.util.Log.d("PcmMicSource", "stop: recorder.stop ok")
      } catch (_: IllegalStateException) {
        // Safe to ignore; AudioRecord raises this if stop() is called too early.
      }
      emitStatus()
      promise.resolve(true)
    } catch (error: Throwable) {
      promise.reject("ERR_PCM_MIC_STOP", error.message ?: "stop failed", error)
    }
  }

  @RequiresPermission(Manifest.permission.RECORD_AUDIO)
  @ReactMethod
  fun setAudioSource(name: String, promise: Promise) {
    try {
      val newSource = AudioSourceKind.fromName(name)
      val newSampleRate = currentSampleRate
      val newChannels = currentChannels
      val newEncoding = currentEncoding
      val needsRebuild =
        newSource != currentSource
          || newSampleRate != currentSampleRate
          || newChannels != currentChannels
          || newEncoding != currentEncoding
      if (!needsRebuild) {
        promise.resolve(false)
        return
      }
      val wasStreaming = isStreaming
      if (wasStreaming) {
        isStreaming = false
        captureJob?.cancel()
        captureJob = null
        statusJob?.cancel()
        statusJob = null
        try {
          recorder?.stop()
        } catch (_: IllegalStateException) {
          // Safe to ignore.
        }
      }
      releaseRecorder()
      currentSource = newSource
      currentSampleRate = newSampleRate
      currentChannels = newChannels
      currentEncoding = newEncoding
      val config = resolveConfig(currentSampleRate, currentChannels, currentEncoding)
      recorder = buildRecorder(currentSource, config)
      resolved = config
      if (wasStreaming) {
        recorder!!.startRecording()
        startTimeNanos = System.nanoTime()
        bufferCount = 0L
        lastBufferAtMs = System.currentTimeMillis()
        lastReadBytes = 0
        isStreaming = true
        startCaptureLoop(recorder!!, config)
        startStatusHeartbeat()
      }
      emitStatus()
      promise.resolve(true)
    } catch (error: Throwable) {
      promise.reject("ERR_PCM_MIC_SET_SOURCE", error.message ?: "setAudioSource failed", error)
    }
  }

  @ReactMethod
  fun getActiveSourceValue(promise: Promise) {
    promise.resolve(currentSource.mediaRecorderValue)
  }

  @ReactMethod
  fun getRuntimeInfo(promise: Promise) {
    val result: WritableMap = Arguments.createMap()
    result.putString("native_marker", NATIVE_RUNTIME_MARKER)
    result.putInt("activeSourceValue", currentSource.mediaRecorderValue)
    result.putInt("sampleRate", currentSampleRate)
    result.putInt("channels", currentChannels)
    result.putString("encoding", currentEncoding)
    result.putBoolean("isStreaming", isStreaming)
    promise.resolve(result)
  }

  @ReactMethod
  fun addListener(eventName: String) {
    // No-op: DeviceEventManager handles listener bookkeeping.
  }

  @ReactMethod
  fun removeListeners(count: Int) {
    // No-op.
  }

  private fun resolveConfig(sampleRate: Int, channels: Int, encoding: String): ResolvedAudioConfig {
    val channelConfig = if (channels == 1) AudioFormat.CHANNEL_IN_MONO else AudioFormat.CHANNEL_IN_STEREO
    val audioEncoding = if (encoding == "float32") AudioFormat.ENCODING_PCM_FLOAT else AudioFormat.ENCODING_PCM_16BIT
    val bytesPerSample = if (audioEncoding == AudioFormat.ENCODING_PCM_FLOAT) 4 else 2
    val minBuffer = AudioRecord.getMinBufferSize(sampleRate, channelConfig, audioEncoding)
    if (minBuffer <= 0) {
      throw PcmMicSourceException(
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
    val sampleRateCandidates = (listOf(config.sampleRate) + FALLBACK_SAMPLE_RATES.toList()).distinct()
    for (candidate in sampleRateCandidates) {
      val effectiveConfig =
        if (candidate == config.sampleRate) config
        else resolveConfig(
          candidate,
          config.channelCount,
          if (config.audioEncoding == AudioFormat.ENCODING_PCM_FLOAT) "float32" else "int16",
        )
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
          throw PcmMicSourceException(
            "AudioRecord reported STATE_UNINITIALIZED for ${source.name} @ ${effectiveConfig.sampleRate}Hz.",
          )
        }
        if (candidate != config.sampleRate) {
          resolved = effectiveConfig
        }
        return built
      } catch (error: Throwable) {
        lastError = error
      }
    }
    throw PcmMicSourceException(
      "Failed to build AudioRecord for ${source.name}: ${lastError?.message ?: "unknown error"}.",
    )
  }

  private fun releaseRecorder() {
    recorder?.let { active ->
      try {
        active.release()
      } catch (_: Throwable) {
        // release() on an uninitialized or already-released recorder is a no-op or throws.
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
        val state = active.recordingState
        val bytesRead = active.read(byteBuffer, readSizeBytes, AudioRecord.READ_BLOCKING)
        android.util.Log.d("PcmMicSource", "read bytesRead=${'$'}{bytesRead} recordingState=${'$'}{state} isStreaming=${'$'}{isStreaming} isActive=${'$'}{isActive}")
        if (bytesRead > 0) {
          bufferCount += 1
          lastBufferAtMs = System.currentTimeMillis()
          lastReadBytes = bytesRead
          byteBuffer.limit(bytesRead)
          emitBufferEvent(byteBuffer, config.channelCount, config.sampleRate, bytesRead)
        }
      }
    }
  }

  private fun startStatusHeartbeat() {
    statusJob?.cancel()
    statusJob = captureScope.launch {
      while (isActive && isStreaming) {
        emitStatus()
        delay(1000)
      }
    }
  }

  private fun emitBufferEvent(byteBuffer: ByteBuffer, channels: Int, sampleRate: Int, bytesRead: Int) {
    val timestamp = (System.nanoTime() - startTimeNanos) / 1_000_000_000.0
    val payload = ByteArray(bytesRead)
    byteBuffer.get(payload)
    val event: WritableMap = Arguments.createMap()
    event.putString("encoding", currentEncoding)
    event.putInt("sampleRate", sampleRate)
    event.putInt("channels", channels)
    event.putDouble("timestamp", timestamp)
    val dataMap: WritableMap = Arguments.createMap()
    dataMap.putInt("byteLength", payload.size)
    dataMap.putString(
      "base64",
      android.util.Base64.encodeToString(payload, android.util.Base64.NO_WRAP),
    )
    event.putMap("data", dataMap)
    reactApplicationContext
      .getJSModule(DeviceEventManagerModule.RCTDeviceEventEmitter::class.java)
      .emit(PCM_MIC_BUFFER_EVENT, event)
  }

  private fun emitStatus() {
    val event: WritableMap = Arguments.createMap()
    event.putBoolean("isStreaming", isStreaming)
    event.putInt("activeSourceValue", currentSource.mediaRecorderValue)
    event.putDouble("updatedAtMs", System.currentTimeMillis().toDouble())
    event.putDouble("bufferCount", bufferCount.toDouble())
    event.putDouble("lastBufferAtMs", lastBufferAtMs.toDouble())
    event.putDouble("lastBufferAgeMs", if (lastBufferAtMs > 0L) (System.currentTimeMillis() - lastBufferAtMs).toDouble() else -1.0)
    event.putDouble("lastReadBytes", lastReadBytes.toDouble())
    event.putString("detail", if (isStreaming) "Mic meter active" else "Mic meter stopped")
    reactApplicationContext
      .getJSModule(DeviceEventManagerModule.RCTDeviceEventEmitter::class.java)
      .emit(PCM_MIC_STATUS_EVENT, event)
  }

  override fun invalidate() {
    super.invalidate()
    isStreaming = false
    captureJob?.cancel()
    captureJob = null
    statusJob?.cancel()
    statusJob = null
    releaseRecorder()
  }

  companion object {
    const val NAME = "PcmMicSource"
    const val NATIVE_RUNTIME_MARKER = "pcm-native-lifecycle-2026-06-17_15-43"
    private val streamId: Int = java.util.UUID.randomUUID().hashCode()
  }
}

class PcmMicSourceException(message: String) : RuntimeException(message)
