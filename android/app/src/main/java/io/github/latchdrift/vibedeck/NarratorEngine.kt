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
 * With Michael (Kokoro) chosen and downloaded on this phone, the words are
 * spoken by KokoroVoice right here: it starts ~110 s before the end, since
 * making the line takes a few seconds of CPU; if it isn't ready in time, the
 * system voice says it instead.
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

    val on: Boolean
        get() = prefs.getBoolean("narrator", true)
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
    private var ready = true
    private var seenAt = 0L
    private var firstSeen = true

    // the plan for this song's ending
    private var preparedFor = ""
    private var plan: JSONObject? = null
    private var planWav: File? = null
    @Volatile private var pending: JSONObject? = null   // words fetched, voice still being made
    @Volatile private var michael = false               // the last words asked for Michael (Kokoro)
    private var saidFor = ""
    private var announced = ""
    @Volatile private var presented = ""   // the song presented "now" (never twice)

    /** Turned on from the deck: presents the song playing right away. */
    fun turn(v: Boolean) {
        prefs.edit().putBoolean("narrator", v).apply()
        reset()
        if (v) Thread { sayNow() }.start() else { stop(); Thread { KokoroVoice.free() }.start() }
    }

    private fun reset() {
        preparedFor = ""; plan = null; planWav = null; pending = null; saidFor = ""; announced = ""; presented = ""
    }

    /** Called with each /api/notify summary (every 2 s, 5 s with the screen off). */
    @Synchronized
    fun feed(n: JSONObject) {
        val k = n.optString("key")
        mode = n.optString("mode")
        position = n.optDouble("position", 0.0)
        duration = n.optDouble("duration", 0.0)
        playing = n.optString("state") == "PLAYING" || n.optString("state") == "TRANSITIONING"
        // quiet until IsmaVibe is set up (a fresh install never talks through the speakers by itself)
        ready = n.optBoolean("ready", true)
        seenAt = SystemClock.elapsedRealtime()
        if (k != key) {
            val wasFirst = firstSeen
            firstSeen = false
            key = k
            preparedFor = ""; plan = null; planWav = null; pending = null
            if (on && ready && playing && k.isNotEmpty()) {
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
        if (!on || !ready || key.isEmpty() || duration <= 0 || !playing) return
        val k = key
        val rem = remaining()
        val lead = if (michael && KokoroVoice.ready(context)) 110 else 75
        if (preparedFor != k && rem <= lead && rem > TAIL + 4) {
            preparedFor = k
            Thread { prepare(k) }.start()
            return
        }
        val w = pending
        if (plan == null && w != null && saidFor != k && !talking && w.optString("for") == k) {
            // Michael is still being made and time's up: the system voice says it
            val len = w.optDouble("seconds", 10.0)
            if (rem <= len + TAIL + 0.5) {
                saidFor = k
                if (rem < len + 3) return
                announced = w.optString("key")
                Thread { say(w, if (mode == "sonos") record(w) else null) }.start()
            }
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
            pending = n
            val wav = voiceFor(n)
            if (k != key || saidFor == k) return       // too late: the system voice already said it
            planWav = wav
            plan = n
            pending = null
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
            val wav = voiceFor(n)
            if (!on || k != key) return
            say(n, wav)
        } catch (e: Exception) {
            Log.d(TAG, "narrator: couldn't present this song", e)
        }
    }

    /** The audio for these words: the PC's Kokoro, Michael made here, or the phone's voice. */
    private fun voiceFor(n: JSONObject): File? {
        val audio = n.optString("audio")
        michael = n.optString("voice") == "kokoro" && n.optString("lang", "en") == "en"
        // Michael is the default voice: fetch him once by himself on Wi-Fi (~122 MB); until then the phone's voice
        if (michael && !KokoroVoice.ready(context) && KokoroVoice.supported(context) && onWifi()) KokoroVoice.prepare(context)
        return when {
            mode == "sonos" && audio.isNotEmpty() -> null                  // the server has it
            audio.isNotEmpty() -> download(audio)                           // the PC made it
            michael && KokoroVoice.ready(context) -> kokoro(n) ?: if (mode == "sonos") record(n) else null
            mode == "sonos" -> record(n)                                    // the phone's voice, for the speakers
            else -> null                                                    // the phone's voice, live
        }
    }

    private fun onWifi(): Boolean = try {
        val cm = context.getSystemService(Context.CONNECTIVITY_SERVICE) as android.net.ConnectivityManager
        cm.activeNetwork != null && !cm.isActiveNetworkMetered
    } catch (_: Exception) { false }

    /** Michael (Kokoro) right on this phone; its length goes into n["seconds"]. */
    private fun kokoro(n: JSONObject): File? {
        val f = File(context.cacheDir, "narrator-k-${n.optString("text").hashCode()}.wav")
        if (!(f.length() > 1000 || KokoroVoice.synth(context, n.optString("text"), f))) return null
        context.cacheDir.listFiles { x -> x.name.startsWith("narrator-k-") && x != f }?.forEach { it.delete() }
        wavSeconds(f)?.let { n.put("seconds", it) }
        return f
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

    /** The phone's voice recorded to a WAV (waits up to 15 s); its length goes into n["seconds"]. */
    private fun record(n: JSONObject): File? {
        val f = File(context.cacheDir, "narrator-sonos-${n.optString("text").hashCode()}.wav")
        val latch = java.util.concurrent.CountDownLatch(1)
        var ok = false
        main.post {
            val t = tts ?: Narrator(context) { main.post { done() } }.also { tts = it }
            t.record(n.optString("text"), n.optString("lang", "en"), f) { r -> ok = r; latch.countDown() }
        }
        latch.await(15, java.util.concurrent.TimeUnit.SECONDS)
        if (!ok || !f.exists() || f.length() < 1000) return null
        context.cacheDir.listFiles { x -> x.name.startsWith("narrator-sonos-") && x != f }?.forEach { it.delete() }
        wavSeconds(f)?.let { n.put("seconds", it) }
        return f
    }

    private fun wavSeconds(f: File): Double? = try {
        val h = ByteArray(44)
        f.inputStream().use { it.read(h) }
        val rate = (h[24].toInt() and 0xFF) or ((h[25].toInt() and 0xFF) shl 8) or ((h[26].toInt() and 0xFF) shl 16)
        val bytesPerSec = (h[28].toInt() and 0xFF) or ((h[29].toInt() and 0xFF) shl 8) or ((h[30].toInt() and 0xFF) shl 16)
        if (rate > 0 && bytesPerSec > 0) (f.length() - 44).toDouble() / bytesPerSec else null
    } catch (_: Exception) { null }

    /** Sonos: the speakers play it over the music (they lower it themselves). */
    private fun onSonos(n: JSONObject, wav: File?): Boolean {
        val audio = n.optString("audio")
        val res = try {
            if (audio.isNotEmpty()) postJson("api/clip", JSONObject().put("k", audio.substringAfter("k=").substringBefore("&")))
            else if (wav != null) postWav("api/clip", wav)
            else null
        } catch (e: Exception) { Log.d(TAG, "Sonos clip failed", e); null }
        return res?.optBoolean("ok") == true
    }

    private fun say(n: JSONObject, wav: File?) {
        if (mode == "sonos") {
            Thread {
                if (on && !talking && onSonos(n, wav)) {
                    talking = true
                    main.postDelayed({ talking = false }, ((n.optDouble("seconds", 8.0) + 0.5) * 1000).toLong())
                } else sayHere(n, wav)          // the speakers didn't take it: this device talks
            }.start()
        } else sayHere(n, wav)
    }

    private fun sayHere(n: JSONObject, wav: File?) = main.post {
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
                val g = n.optDouble("gain", 0.85).toFloat().coerceIn(0.1f, 1f)   // Settings → Narrator → voice volume
                setVolume(g, g)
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
        t.speak(n.optString("text"), n.optString("lang", "en"), n.optDouble("gain", 0.85).toFloat())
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

    private fun postJson(path: String, body: JSONObject): JSONObject {
        val c = (URL(base() + path).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"; doOutput = true; connectTimeout = 3000; readTimeout = 30000
            setRequestProperty("Content-Type", "application/json")
        }
        return try {
            c.outputStream.use { it.write(body.toString().toByteArray()) }
            JSONObject(c.inputStream.bufferedReader().use { it.readText() })
        } finally { c.disconnect() }
    }

    private fun postWav(path: String, f: File): JSONObject {
        val c = (URL(base() + path).openConnection() as HttpURLConnection).apply {
            requestMethod = "POST"; doOutput = true; connectTimeout = 3000; readTimeout = 30000
            setRequestProperty("Content-Type", "audio/wav")
            setFixedLengthStreamingMode(f.length())
        }
        return try {
            c.outputStream.use { out -> f.inputStream().use { it.copyTo(out) } }
            JSONObject(c.inputStream.bufferedReader().use { it.readText() })
        } finally { c.disconnect() }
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
