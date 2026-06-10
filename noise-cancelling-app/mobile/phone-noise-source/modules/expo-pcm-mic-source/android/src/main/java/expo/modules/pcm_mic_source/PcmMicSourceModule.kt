package expo.modules.pcm_mic_source

import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

/**
 * Expo module definition: exposes the [PcmMicSource] shared object to JS so it can be
 * instantiated via `requireNativeModule('ExpoPcmMicSource').PcmMicSource(options)`.
 *
 * Intentionally minimal. The class is registered as a SharedObject so the JS side can
 * hang listeners on the same instance and the runtime can release it on unmount.
 */
class PcmMicSourceModule : Module() {
  override fun definition() = ModuleDefinition {
    Name("ExpoPcmMicSource")

    Constants {
      // Surface the supported source names so JS can validate without a hard-coded list.
      mapOf(
        "supportedSources" to listOf(
          "default",
          "mic",
          "unprocessed",
          "voice_recognition",
          "voice_communication",
          "voice_performance",
        ),
        "supportedEncodings" to listOf("int16", "float32"),
        "bufferEvent" to PCM_MIC_BUFFER,
        "statusEvent" to PCM_MIC_STATUS,
      )
    }

    Class(PcmMicSource::class) {
      Constructor { sampleRate: Int, channels: Int, encoding: String, audioSource: String ->
        PcmMicSource(
          appContext,
          PcmMicSourceOptions(
            sampleRate = sampleRate,
            channels = channels,
            encoding = encoding,
            audioSource = audioSource,
          ),
        )
      }

      Property("id") { stream: PcmMicSource -> stream.id }
      Property("activeSourceValue") { stream: PcmMicSource -> stream.activeSourceValue }

      AsyncFunction("start") { stream: PcmMicSource -> stream.start() }
      Function("stop") { stream: PcmMicSource -> stream.stop() }
      AsyncFunction("setAudioSource") { stream: PcmMicSource, name: String ->
        stream.setAudioSource(name)
      }
    }
  }
}
