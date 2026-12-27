package io.github.latchdrift.vibedeck

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFocusRequest
import android.media.AudioManager
import android.media.MediaPlayer
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/**
 * The narrator, run by the background service so it keeps talking with the app
 * in the background or the screen off (a page's timers stop there).
 *
 * Like a radio DJ: ~75 s before a song ends it asks the IsmaVibe server for the
 * words about the NEXT song (and, if the PC has Kokoro, downloads that audio),
 * then starts talking so it finishes about 10 s before the song ends. It
 * presents the song playing only when it's turned on, or for a song nobody
 * announced. The service feeds it the small summary it already reads for the
 * notification (/api/notify), so it adds no polling of its own: one request for
 * the words per song, one WAV (~100–300 KB) if the PC has Kokoro.
 *
 * While it talks: Android lowers this phone's music by itself (audio focus,
 * "may duck"); for Sonos and Pear the server lowers their volume (/api/duck).
 */
class NarratorEngine(private val context: Context, private val base: () -> String) {
    private val main = Handler(Looper.getMainLooper())
    private val audio = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    private val prefs = context.getSharedPreferences("vd", Context.MODE_PRIVATE)
    private val attrs = AudioAttributes.Builder()
        .setUsage(AudioAttributes.USAGE_ASSISTANCE_NAVIGATION_GUIDANCE)
        .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
        .build()

    var on: Boolean
        get() = prefs.getBoolean("narrator", false)
        set(v) = prefs.edit().putBoolean("narrator", v).apply()
    @Volatile var talking = false
        private set

    private var tts: Narrator? = null
    private var player: MediaPlayer? = null
    private var focus: AudioFocusRequest? = null
    private var ducked = false

    // the song now, as of the last summary
    private var key = ""
    private var mode = ""
    private var position = 0.0
    private var duration = 0.0
    private var playing = false
    private var seenAt = 0L
    private var firstSeen = true

    // the plan for this song's ending
    private var preparedFor = ""
    private var plan: JSONObject? = null
    private var planWav: File? = null
    private var saidFor = ""
    private var announced = ""
    @Volatile private var presented = ""   // the song presented "now" (never twice)

    /** Turned on from the deck: presents the song playing right away. */
    fun setOn(v: Boolean) {
        on = v
        reset()
        if (v) Thread { sayNow() }.start() else stop()
    }

    private fun reset() {
        preparedFor = ""; plan = null; planWav = null; saidFor = ""; announced = ""; presented = ""
    }

    /** Called with each /api/notify summary (every 2 s, 5 s with the screen off). */
    @Synchronized
    fun feed(n: JSONObject) {
        val k = n.optString("key")
        mode = n.optString("mode")
        position = n.optDouble("position", 0.0)
        duration = n.optDouble("duration", 0.0)
        playing = n.optString("state") == "PLAYING" || n.optString("state") == "TRANSITIONING"
        seenAt = SystemClock.elapsedRealtime()
        if (k != key) {
            val wasFirst = firstSeen
            firstSeen = false
            key = k
            preparedFor = ""; plan = null; planWav = null
            if (on && k.isNotEmpty()) {
                if (announced.isNotEmpty() && announced.equals(k, ignoreCase = true)) announced = ""
                else if (!(wasFirst && position > 20)) { announced = ""; Thread { sayNow() }.start() }
            }
        }
    }

    private fun remaining(): Double {
        val elapsed = if (playing) (SystemClock.elapsedRealtime() - seenAt) / 1000.0 else 0.0
        return duration - (position + elapsed)
    }

    /** Every half second, from the service's thread. */
    fun tick() {
        if (!on || key.isEmpty() || duration <= 0 || !playing) return
        val k = key
        val rem = remaining()
        if (preparedFor != k && rem <= 75 && rem > TAIL + 4) {
            preparedFor = k
            Thread { prepare(k) }.start()
            return
        }
        val p = plan ?: return
        if (saidFor == k || talking || p.optString("for") != k) return
        val len = p.optDouble("seconds", 10.0)
        if (rem <= len + TAIL + 0.5) {
            saidFor = k
            if (rem < len + 3) return                 // too late to finish before the song ends
            announced = p.optString("key")
            say(p, planWav)
        }
    }

    private fun prepare(k: String) {
        try {
            val n = JSONObject(get(base() + "api/narration?which=next"))
            if (n.optString("text").isEmpty() || k != key) return
            n.put("for", k)
            planWav = n.optString("audio").takeIf { it.isNotEmpty() }?.let { download(it) }
            plan = n
        } catch (e: Exception) {
            Log.d(TAG, "narrator: nothing next", e)
            preparedFor = ""
        }
    }

    private fun sayNow() {
        try {
            val k = key
            if (k.isEmpty() || presented == k) return
            presented = k
            val n = JSONObject(get(base() + "api/narration?which=now"))
            if (n.optString("text").isEmpty() || !on || k != key) return
            val wav = n.optString("audio").takeIf { it.isNotEmpty() }?.let { download(it) }
            say(n, wav)
        } catch (e: Exception) {
            Log.d(TAG, "narrator: couldn't present this song", e)
        }
    }

    private fun download(path: String): File? = try {
        val url = if (path.startsWith("http")) path else base() + path.removePrefix("/")
        val c = (URL(url).openConnection() as HttpURLConnection).apply { connectTimeout = 3000; readTimeout = 30000 }
        val f = File(context.cacheDir, "narrator-${path.hashCode()}.wav")
        c.inputStream.use { inp -> f.outputStream().use { inp.copyTo(it) } }
        c.disconnect()
        context.cacheDir.listFiles { x -> x.name.startsWith("narrator-") && x != f }?.forEach { it.delete() }
        f
    } catch (e: Exception) {
        Log.d(TAG, "narrator audio not downloaded, the phone's voice will speak", e); null
    }

    private fun say(n: JSONObject, wav: File?) = main.post {
        if (!on || talking) return@post
        talking = true
        if (mode == "sonos" || mode == "pear") {
            ducked = true
            Thread { post("api/duck", JSONObject().put("on", true)) }.start()
        }
        if (wav != null) playWav(wav, n) else speak(n)
        main.postDelayed({ if (talking) done() }, 40_000)          // never stay ducked
    }

    private fun playWav(f: File, n: JSONObject) {
        try {
            requestFocus()
            player = MediaPlayer().apply {
                setAudioAttributes(attrs)
                setDataSource(f.absolutePath)
                setOnCompletionListener { done() }
                setOnErrorListener { _, _, _ -> done(); true }
                prepare()
                start()
            }
        } catch (e: Exception) {
            Log.d(TAG, "narrator audio failed, using the phone's voice", e)
            releasePlayer()
            speak(n)
        }
    }

    private fun speak(n: JSONObject) {
        // the TTS helper asks for its own audio focus
        val t = tts ?: Narrator(context) { main.post { done() } }.also { tts = it }
        t.speak(n.optString("text"), n.optString("lang", "en"))
    }

    private fun done() {
        if (!talking) return
        talking = false
        releasePlayer()
        abandonFocus()
        if (ducked) {
            ducked = false
            Thread { post("api/duck", JSONObject().put("on", false)) }.start()
        }
    }

    fun stop() = main.post {
        try { tts?.stop() } catch (_: Exception) {}
        releasePlayer()
        done()
    }

    fun release() {
        stop()
        main.post { tts?.release(); tts = null }
    }

    private fun releasePlayer() {
        try { player?.release() } catch (_: Exception) {}
        player = null
    }

    private fun requestFocus() {
        val f = AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK).setAudioAttributes(attrs).build()
        focus = f
        audio.requestAudioFocus(f)
    }

    private fun abandonFocus() {
        focus?.let { audio.abandonAudioFocusRequest(it) }
        focus = null
    }

    private fun get(url: String): String {
        val c = (URL(url).openConnection() as HttpURLConnection).apply { connectTimeout = 3000; readTimeout = 60000 }
        return try { c.inputStream.bufferedReader().use { it.readText() } } finally { c.disconnect() }
    }

    private fun post(path: String, body: JSONObject) = try {
        val c = (URL(base() + path).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"; doOutput = true; connectTimeout = 2000; readTimeout = 5000
            setRequestProperty("Content-Type", "application/json")
        }
        c.outputStream.use { it.write(body.toString().toByteArray()) }
        c.responseCode
        c.disconnect()
    } catch (_: Exception) {}

    companion object {
        const val TAG = "IsmaVibe"
        const val TAIL = 10.0          // seconds of song left when the narrator stops talking

        /** The running service's narrator (the deck talks to it through MainActivity). */
        @Volatile var current: NarratorEngine? = null
    }
}
