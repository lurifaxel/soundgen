package com.anonymous.phonenoisesource.media_volume

import android.content.Context
import android.media.AudioManager
import android.os.Build
import android.view.KeyEvent
import com.facebook.react.bridge.Arguments
import com.facebook.react.bridge.Promise
import com.facebook.react.bridge.ReactApplicationContext
import com.facebook.react.bridge.ReactContextBaseJavaModule
import com.facebook.react.bridge.ReactMethod

private const val STREAM_NAME = "STREAM_MUSIC"

class PhoneMediaVolumeModule(reactContext: ReactApplicationContext) :
  ReactContextBaseJavaModule(reactContext) {

  override fun getName(): String = NAME

  private fun resolveAudioManager(): AudioManager? =
    reactApplicationContext.getSystemService(Context.AUDIO_SERVICE) as? AudioManager

  private fun getMinVolume(audioManager: AudioManager, streamType: Int): Int =
    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
      audioManager.getStreamMinVolume(streamType)
    } else {
      0
    }

  private fun sendVolumeKeyEvent(audioManager: AudioManager, keyCode: Int) {
    audioManager.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_DOWN, keyCode))
    audioManager.dispatchMediaKeyEvent(KeyEvent(KeyEvent.ACTION_UP, keyCode))
  }

  @ReactMethod
  fun setMediaVolumeStepsFromMin(steps: Int, settleMs: Int, promise: Promise) {
    try {
      val audioManager = resolveAudioManager()
      if (audioManager == null) {
        val result = Arguments.createMap()
        result.putBoolean("ok", false)
        result.putString("detail", "AudioManager unavailable")
        result.putString("stream", STREAM_NAME)
        result.putInt("requested_steps_from_min", steps)
        result.putInt("settle_ms", settleMs)
        result.putString("method", "unavailable")
        promise.resolve(result)
        return
      }

      val streamType = AudioManager.STREAM_MUSIC
      val initialVolume = audioManager.getStreamVolume(streamType)
      val maxVolume = audioManager.getStreamMaxVolume(streamType)
      val minVolume = getMinVolume(audioManager, streamType)
      val targetVolume = (minVolume + steps).coerceIn(minVolume, maxVolume)
      var method = "AudioManager.setStreamVolume"
      var detail = "ok"

      try {
        audioManager.setStreamVolume(streamType, targetVolume, 0)
      } catch (error: Throwable) {
        method = "AudioManager.dispatchMediaKeyEvent"
        detail = error.message ?: error::class.java.simpleName
        val stepsDown = (initialVolume - minVolume).coerceAtLeast(0)
        repeat(stepsDown) {
          sendVolumeKeyEvent(audioManager, KeyEvent.KEYCODE_VOLUME_DOWN)
        }
        repeat((targetVolume - minVolume).coerceAtLeast(0)) {
          sendVolumeKeyEvent(audioManager, KeyEvent.KEYCODE_VOLUME_UP)
        }
      }

      try {
        Thread.sleep(settleMs.toLong().coerceAtLeast(0L))
      } catch (_: InterruptedException) {
        Thread.currentThread().interrupt()
      }

      val finalVolume = audioManager.getStreamVolume(streamType)
      val ok = finalVolume == targetVolume
      val result = Arguments.createMap()
      result.putBoolean("ok", ok)
      result.putString("detail", if (ok) "ok" else "final media volume did not match target")
      result.putString("stream", STREAM_NAME)
      result.putInt("requested_steps_from_min", steps)
      result.putInt("min_volume", minVolume)
      result.putInt("max_volume", maxVolume)
      result.putInt("initial_volume", initialVolume)
      result.putInt("target_volume", targetVolume)
      result.putInt("final_volume", finalVolume)
      result.putInt("settle_ms", settleMs)
      result.putString("method", method)
      result.putString("method_detail", detail)
      promise.resolve(result)
    } catch (error: Throwable) {
      val result = Arguments.createMap()
      result.putBoolean("ok", false)
      result.putString("detail", error.message ?: error::class.java.simpleName)
      result.putString("stream", STREAM_NAME)
      result.putInt("requested_steps_from_min", steps)
      result.putInt("settle_ms", settleMs)
      result.putString("method", "error")
      promise.resolve(result)
    }
  }

  companion object {
    const val NAME = "PhoneMediaVolume"
  }
}
