package io.github.latchdrift.vibedeck

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.os.Build
import android.os.Bundle
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import android.speech.tts.Voice
import android.util.Log
import java.util.Locale

/**
 * The narrator's voice inside the app: Android's own text-to-speech (the
 * Google voices the phone or TV already has; nothing to download here).
 * While it talks it asks Android for "transient, may duck" audio focus, so
 * TIDAL or YouTube Music on this phone lower their volume by themselves and
 * come back up when it's done. Picks the most natural voice installed for the
 * language (network/neural voices first, then those without "low" quality).
 */
class Narrator(context: Context, private val onDone: () -> Unit) {
    private val app = context.applicationContext
    private val audio = app.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    private var tts: TextToSpeech? = null
    private var ready = false
    private var pending: Pair<String, String>? = null
    private var focus: AudioFocusRequest? = null
    private var toFile: ((Boolean) -> Unit)? = null

    private val attrs = AudioAttributes.Builder()
        .setUsage(AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE)
        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
        .build()

    private fun engine(): TextToSpeech {
        tts?.let { return it }
        val t = TextToSpeech(app) { status ->
            ready = status == TextToSpeech.SUCCESS
            if (!ready) { Log.w(TAG, "no text-to-speech on this device"); finish(); return@TextToSpeech }
            pending?.let { (text, lang) -> pending = null; speak(text, lang) }
        }
        t.setAudioAttributes(attrs)
        t.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
            override fun onStart(id: String?) {}
            override fun onDone(id: String?) = if (id == FILE_ID) fileDone(true) else finish()
            @Deprecated("Deprecated in Java") override fun onError(id: String?) = if (id == FILE_ID) fileDone(false) else finish()
            override fun onError(id: String?, code: Int) = if (id == FILE_ID) fileDone(false) else finish()
            override fun onStop(id: String?, interrupted: Boolean) = finish()
        })
        tts = t
        return t
    }

    private fun fileDone(ok: Boolean) {
        val cb = toFile
        toFile = null
        cb?.invoke(ok)
    }

    /** Records the text to a WAV instead of speaking it (for the Sonos speakers to play). */
    fun record(text: String, lang: String, file: java.io.File, done: (Boolean) -> Unit) {
        val t = engine()
        if (!ready) {
            // the engine is still starting: try again in a moment
            android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({
                if (ready) record(text, lang, file, done) else done(false)
            }, 1500)
            return
        }
        setVoice(t, lang)
        toFile = done
        if (t.synthesizeToFile(text, Bundle(), file, FILE_ID) != TextToSpeech.SUCCESS) fileDone(false)
    }

    private fun setVoice(t: TextToSpeech, lang: String) {
        val loc = if (lang == "en") Locale.US else Locale("es", "US")
        t.language = if (t.isLanguageAvailable(loc) >= TextToSpeech.LANG_AVAILABLE) loc
                     else if (lang == "en") Locale.ENGLISH else Locale("es")
        bestVoice(t, lang)?.let { t.voice = it }
        t.setSpeechRate(1.04f)
        t.setPitch(0.95f)
    }

    fun speak(text: String, lang: String, gain: Float = 0.85f) {
        val t = engine()
        if (!ready) { pending = text to lang; return }
        val loc = if (lang == "en") Locale.US else Locale("es", "US")
        t.language = if (t.isLanguageAvailable(loc) >= TextToSpeech.LANG_AVAILABLE) loc
                     else if (lang == "en") Locale.ENGLISH else Locale("es")
        bestVoice(t, lang)?.let { t.voice = it }
        t.setSpeechRate(1.04f)
        t.setPitch(0.95f)
        duck(true)
        val p = Bundle().apply { putFloat(TextToSpeech.Engine.KEY_PARAM_VOLUME, gain.coerceIn(0.1f, 1f)) }
        t.speak(text, TextToSpeech.QUEUE_FLUSH, p, "vibedeck-intro")
    }

    private fun bestVoice(t: TextToSpeech, lang: String): Voice? = try {
        t.voices?.filter { it.locale.language == lang && !it.features.contains(TextToSpeech.Engine.KEY_FEATURE_NOT_INSTALLED) }
            ?.sortedWith(compareByDescending<Voice> { it.quality }
                .thenBy { if (it.isNetworkConnectionRequired) 0 else 1 }
                .thenBy { if (it.locale.country == "US" || it.locale.country == "MX") 0 else 1 })
            ?.firstOrNull()
    } catch (e: Exception) { null }

    fun stop() {
        try { tts?.stop() } catch (_: Exception) {}
        finish()
    }

    private fun duck(on: Boolean) {
        if (Build.VERSION.SDK_INT < 26) return
        if (on) {
            val f = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
                .setAudioAttributes(attrs).build()
            focus = f
            audio.requestAudioFocus(f)
        } else {
            focus?.let { audio.abandonAudioFocusRequest(it) }
            focus = null
        }
    }

    private fun finish() {
        duck(false)
        onDone()
    }

    fun release() {
        try { tts?.shutdown() } catch (_: Exception) {}
        tts = null
        duck(false)
    }

    companion object {
        const val TAG = "IsmaVibe"
        const val FILE_ID = "vibedeck-intro-file"
    }
}
