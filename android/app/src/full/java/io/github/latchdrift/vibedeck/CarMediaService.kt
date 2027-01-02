package io.github.latchdrift.vibedeck

import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.media.browse.MediaBrowser
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.support.v4.media.MediaBrowserCompat.MediaItem
import android.support.v4.media.MediaDescriptionCompat
import android.support.v4.media.MediaMetadataCompat
import android.support.v4.media.session.MediaSessionCompat
import android.support.v4.media.session.PlaybackStateCompat
import android.util.Log
import androidx.core.content.ContextCompat
import androidx.media.MediaBrowserServiceCompat
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.text.Normalizer
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.Executors
import kotlin.math.abs

/**
 * IsmaVibe in Android Auto (first test).
 *
 * The car draws the screen: this gives it the song on now, ⏮ ⏯ ⏭ and lists (the radios by
 * style, what goes well now, the favorites). The sound is still the music app's on this phone:
 * the same IsmaVibe server as always picks the songs and starts them there.
 */
class CarMediaService : MediaBrowserServiceCompat() {
    private lateinit var session: MediaSessionCompat
    private val work = Executors.newSingleThreadExecutor()      // what the driver asks for, in order
    private val lists = Executors.newCachedThreadPool()
    private val main = Handler(Looper.getMainLooper())
    private val songs = HashMap<String, JSONObject>()           // songs shown in a list, by id
    private var styles: JSONObject? = null
    @Volatile private var running = true
    @Volatile private var busy = ""                             // "looking for songs: Folk metal"
    @Volatile private var asked = 0                             // the newest request wins
    private var poller: Thread? = null
    private var waker: MediaBrowser? = null

    private var artFor = ""
    private var art: Bitmap? = null
    private var shown = ""
    private var shownPlaying = false
    private var shownPos = 0L
    private var shownAt = 0L
    private var hadPlayer: Boolean? = null

    private val es get() = Locale.getDefault().language == "es"
    private fun t(s: String, e: String) = if (es) s else e

    // ------------------------------------------------------------ life
    override fun onCreate() {
        super.onCreate()
        MediaBridge.init(this)
        session = MediaSessionCompat(this, "IsmaVibe").apply {
            setCallback(Controls())
            isActive = true
        }
        sessionToken = session.sessionToken
        note(t("El carro se conectó", "The car connected"))
        idle(t("Elige una radio", "Pick a radio"))
        startServer()
        poller = Thread({
            while (running) {
                try { refresh() } catch (e: Exception) { Log.d(TAG, "car refresh failed", e) }
                try { Thread.sleep(2_000) } catch (_: InterruptedException) {}
            }
        }, "ismavibe-car").apply { isDaemon = true; start() }
    }

    override fun onDestroy() {
        running = false
        asked++
        poller?.interrupt()
        work.shutdownNow()
        lists.shutdownNow()
        try { waker?.disconnect() } catch (_: Exception) {}
        session.isActive = false
        session.release()
        super.onDestroy()
    }

    /** The IsmaVibe server lives in VibeDeckService. Android may refuse to start it from the background. */
    private fun startServer() {
        lists.execute {
            if (answers()) { note(t("IsmaVibe ya estaba abierto", "IsmaVibe was already running")); return@execute }
            try {
                ContextCompat.startForegroundService(this, Intent(this, VibeDeckService::class.java))
                note(t("IsmaVibe arrancó desde el carro", "IsmaVibe started from the car"))
            } catch (e: Exception) {
                note(t("Android no dejó arrancar IsmaVibe: ", "Android didn't let IsmaVibe start: ") + e.javaClass.simpleName)
                fail(t("Abre IsmaVibe en el celular", "Open IsmaVibe on the phone"))
            }
        }
    }

    private fun answers() = try { get("api/health"); true } catch (_: Exception) { false }

    /** The music app only listens once it's awake: connect to it as a car would, so it opens its session. */
    private fun wakePlayer() {
        main.post {
            if (waker != null || !running) return@post
            try {
                val i = Intent("android.media.browse.MediaBrowserService").setPackage(MediaBridge.APP)
                @Suppress("DEPRECATION")
                val s = packageManager.queryIntentServices(i, 0).firstOrNull()?.serviceInfo ?: return@post
                waker = MediaBrowser(this, ComponentName(s.packageName, s.name), object : MediaBrowser.ConnectionCallback() {
                    override fun onConnected() = note(t("La app de música despertó", "The music app woke up"))
                    override fun onConnectionFailed() = note(t("La app de música no aceptó la conexión", "The music app refused the connection"))
                }, null).apply { connect() }
            } catch (e: Exception) {
                note(t("No pude despertar la app de música: ", "Couldn't wake the music app: ") + e.javaClass.simpleName)
            }
        }
    }

    // ------------------------------------------------------------ what the car shows
    private fun refresh() {
        val n = try { JSONObject(get("api/notify")) } catch (_: Exception) { return }
        val mode = n.optString("mode")
        if (mode == "tidal" || mode == "ytmusic") {
            val p = JSONObject(MediaBridge.state())
            val player = p.has("package")
            if (player != hadPlayer) {
                hadPlayer = player
                note(when {
                    !p.optBoolean("access") -> t("Falta el permiso «Acceso a notificaciones»", "\"Notification access\" is missing")
                    player -> t("IsmaVibe ya ve la app de música", "IsmaVibe sees the music app")
                    else -> t("La app de música está dormida", "The music app is asleep")
                })
            }
            if (!player) wakePlayer()
        }
        if (busy.isNotEmpty()) return
        val title = n.optString("title")
        if (title.isEmpty()) { if (shown.isNotEmpty()) { shown = ""; idle(t("Elige una radio", "Pick a radio")) }; return }
        val song = title + "|" + n.optString("artist")
        if (song != artFor) { artFor = song; art = cover(n.optString("art")) }
        val nx = n.optJSONObject("next")
        val next = nx?.optString("title").orEmpty().let {
            if (it.isEmpty()) "IsmaVibe" else t("Sigue: ", "Next: ") + it + " – " + nx!!.optString("artist") }
        val dur = (n.optDouble("duration", 0.0) * 1000).toLong()
        val key = "$song|$next|$dur|${art != null}"
        if (key != shown) {
            if (!shown.startsWith("$song|")) note("▶ " + n.optString("artist") + " – " + title)
            shown = key
            shownAt = 0
            session.setMetadata(MediaMetadataCompat.Builder()
                .putString(MediaMetadataCompat.METADATA_KEY_MEDIA_ID, song)
                .putString(MediaMetadataCompat.METADATA_KEY_TITLE, title)
                .putString(MediaMetadataCompat.METADATA_KEY_ARTIST, n.optString("artist"))
                .putString(MediaMetadataCompat.METADATA_KEY_ALBUM, next)
                .putLong(MediaMetadataCompat.METADATA_KEY_DURATION, dur)
                .apply { art?.let { putBitmap(MediaMetadataCompat.METADATA_KEY_ALBUM_ART, it) } }
                .build())
        }
        val playing = n.optBoolean("playing")
        val pos = (n.optDouble("position", 0.0) * 1000).toLong()
        val now = SystemClock.elapsedRealtime()
        val guess = shownPos + if (shownPlaying) now - shownAt else 0
        if (shownAt == 0L || playing != shownPlaying || abs(guess - pos) > 3_000) {
            shownPlaying = playing; shownPos = pos; shownAt = now
            state(if (playing) PlaybackStateCompat.STATE_PLAYING else PlaybackStateCompat.STATE_PAUSED, pos)
        }
    }

    private fun state(s: Int, pos: Long = 0, error: String = "") {
        val b = PlaybackStateCompat.Builder()
            .setActions(PlaybackStateCompat.ACTION_PLAY or PlaybackStateCompat.ACTION_PAUSE or
                PlaybackStateCompat.ACTION_PLAY_PAUSE or PlaybackStateCompat.ACTION_SKIP_TO_NEXT or
                PlaybackStateCompat.ACTION_SKIP_TO_PREVIOUS or PlaybackStateCompat.ACTION_SEEK_TO or
                PlaybackStateCompat.ACTION_PLAY_FROM_MEDIA_ID or PlaybackStateCompat.ACTION_PLAY_FROM_SEARCH)
            .setState(s, pos, if (s == PlaybackStateCompat.STATE_PLAYING) 1f else 0f)
        if (error.isNotEmpty()) b.setErrorMessage(PlaybackStateCompat.ERROR_CODE_APP_ERROR, error)
        session.setPlaybackState(b.build())
    }

    private fun words(title: String, under: String) = session.setMetadata(MediaMetadataCompat.Builder()
        .putString(MediaMetadataCompat.METADATA_KEY_TITLE, title)
        .putString(MediaMetadataCompat.METADATA_KEY_ARTIST, under).build())

    private fun idle(text: String) { words(text, "IsmaVibe"); state(PlaybackStateCompat.STATE_PAUSED) }

    private fun fail(text: String) { busy = ""; shown = ""; shownAt = 0; state(PlaybackStateCompat.STATE_ERROR, 0, text) }

    private fun cover(path: String): Bitmap? {
        if (path.isEmpty()) return null
        return try {
            val c = open(path)
            val bytes = try { c.inputStream.use { it.readBytes() } } finally { c.disconnect() }
            val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size, o)
            var n = 1
            while (maxOf(o.outWidth, o.outHeight) / (n * 2) >= 400) n *= 2
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size, BitmapFactory.Options().apply { inSampleSize = n })
        } catch (e: Exception) { null }
    }

    // ------------------------------------------------------------ what the driver asks for
    private inner class Controls : MediaSessionCompat.Callback() {
        override fun onPlay() = send("play")
        override fun onPause() = send("pause")
        override fun onSkipToNext() = send("next")
        override fun onSkipToPrevious() = send("previous")
        override fun onSeekTo(pos: Long) = send("seek", pos / 1000)

        override fun onPlayFromMediaId(id: String?, extras: Bundle?) {
            when {
                id == null -> Unit
                id.startsWith("radio:") -> radio(id.removePrefix("radio:"))
                id.startsWith("song:") -> song(id.removePrefix("song:"))
            }
        }

        override fun onPlayFromSearch(query: String?, extras: Bundle?) {
            val q = plain(query.orEmpty())
            if (q.isBlank()) { send("play"); return }
            note(t("Voz: ", "Voice: ") + query)
            work.execute {
                // the longest style name said: "pon folk metal" is folk metal, not metal
                val hit = try { all(loadStyles().getJSONArray("styles")) } catch (_: Exception) { emptyList() }
                    .mapNotNull { s -> (0..2).map { plain(s.getString(it)) }.filter { " $q ".contains(" $it ") }
                        .maxOfOrNull { it.length }?.let { s.getString(0) to it } }
                    .maxByOrNull { it.second }?.first
                if (hit != null) radio(hit) else fail(t("No conozco ese estilo", "I don't know that style"))
            }
        }
    }

    private fun send(action: String, value: Long? = null) {
        work.execute {
            try {
                post("api/control", JSONObject().put("action", action).apply { value?.let { put("value", it) } })
                shownAt = 0
            } catch (e: Exception) {
                note("$action: " + (e.message ?: e.javaClass.simpleName))
            }
            poller?.interrupt()
        }
    }

    /** A new radio of this style, the whole world: waits for its first songs and starts it. */
    private fun radio(style: String) {
        val turn = ++asked
        val name = label(style)
        busy = t("Buscando canciones…", "Looking for songs…")
        words("📻 $name", busy)
        state(PlaybackStateCompat.STATE_BUFFERING)
        note("📻 $name")
        lists.execute {
            try {
                ready()
                post("api/newradio", JSONObject().put("country", "").put("style", style))
                val until = SystemClock.elapsedRealtime() + 90_000
                while (running && turn == asked) {
                    try { get("api/suggest"); post("api/control", JSONObject().put("action", "play")); break }
                    catch (e: Exception) {
                        if (SystemClock.elapsedRealtime() > until) throw e
                        Thread.sleep(2_000)
                    }
                }
                if (turn == asked) { busy = ""; shown = ""; note(t("La radio arrancó", "The radio started")) }
            } catch (e: Exception) {
                if (turn == asked && running) {
                    note("📻 " + (e.message ?: e.javaClass.simpleName))
                    fail(t("No pude arrancar la radio. Abre IsmaVibe en el celular", "Couldn't start the radio. Open IsmaVibe on the phone"))
                }
            }
        }
    }

    private fun song(id: String) {
        val s = synchronized(songs) { songs[id] } ?: return
        asked++
        busy = ""
        work.execute {
            try {
                post("api/enqueue", JSONObject().put("id", id).put("mode", "now").put("title", s.optString("title"))
                    .put("artist", s.optString("artist")).put("album", s.optString("album")).put("cover", s.optString("cover")))
            } catch (e: Exception) { note("♪ " + (e.message ?: e.javaClass.simpleName)) }
        }
    }

    // ------------------------------------------------------------ the lists
    override fun onGetRoot(pkg: String, uid: Int, hints: Bundle?): BrowserRoot? =
        if (pkg in CARS || pkg == packageName) BrowserRoot(ROOT, null) else null

    override fun onLoadChildren(parent: String, result: Result<MutableList<MediaItem>>) {
        result.detach()
        lists.execute {
            val out = try { children(parent) } catch (e: Exception) {
                note(t("Lista vacía: ", "Empty list: ") + (e.message ?: e.javaClass.simpleName))
                mutableListOf(folder(DIAG, t("IsmaVibe no responde todavía", "IsmaVibe isn't answering yet"),
                    t("Ábrelo en el celular", "Open it on the phone")))
            }
            try { result.sendResult(out) } catch (e: Exception) { Log.d(TAG, "list not sent", e) }
        }
    }

    private fun children(parent: String): MutableList<MediaItem> = when {
        parent == ROOT -> mutableListOf(
            folder(RADIOS, t("Radios", "Radios")), folder(NOW, t("Va bien ahora", "Goes well now")),
            folder(FAVS, t("Favoritas", "Favorites")), folder(DIAG, t("Prueba", "Test")))
        parent == RADIOS -> all(loadStyles().getJSONArray("families"))
            .map { folder("fam:" + it.getString(0), familyName(it)) }.toMutableList()
        parent.startsWith("fam:") -> all(loadStyles().getJSONArray("styles"))
            .filter { it.getString(3) == parent.removePrefix("fam:") }
            .map { play("radio:" + it.getString(0), it.getString(if (es) 1 else 2), "📻") }.toMutableList()
        parent == NOW -> tracks(JSONObject(get("api/suggest")).optJSONArray("items"))
        parent == FAVS -> tracks(JSONObject(get("api/favorites")).optJSONArray("items"))
        parent == DIAG -> synchronized(LOG) { LOG.toList() }.asReversed()
            .mapIndexed { i, s -> folder("diag:$i", s) }.toMutableList()
        else -> mutableListOf()
    }

    private fun tracks(a: JSONArray?): MutableList<MediaItem> {
        val out = mutableListOf<MediaItem>()
        for (i in 0 until minOf(a?.length() ?: 0, 40)) {
            val s = a!!.getJSONObject(i)
            val id = s.optString("id")
            if (id.isEmpty()) continue
            synchronized(songs) { songs[id] = s }
            out += play("song:$id", s.optString("title"), s.optString("artist"))
        }
        return out
    }

    private fun item(id: String, title: String, under: String, flag: Int) = MediaItem(
        MediaDescriptionCompat.Builder().setMediaId(id).setTitle(title)
            .setSubtitle(under.ifEmpty { null }).build(), flag)
    private fun folder(id: String, title: String, under: String = "") = item(id, title, under, MediaItem.FLAG_BROWSABLE)
    private fun play(id: String, title: String, under: String) = item(id, title, under, MediaItem.FLAG_PLAYABLE)

    private fun all(a: JSONArray) = (0 until a.length()).map { a.getJSONArray(it) }

    @Synchronized private fun loadStyles(): JSONObject = styles ?: run { ready(); JSONObject(get("api/styles")).also { styles = it } }

    private fun familyName(f: JSONArray): String = when (val l = f.opt(1)) {
        is JSONArray -> l.optString(if (es) 0 else 1)
        is JSONObject -> l.optString(if (es) "es" else "en")
        null, JSONObject.NULL -> f.getString(0)
        else -> l.toString()
    }

    private fun label(style: String): String = try {
        styles?.getJSONArray("styles")?.let { all(it) }?.firstOrNull { it.getString(0) == style }?.getString(if (es) 1 else 2)
    } catch (_: Exception) { null } ?: style

    private fun plain(s: String) = Normalizer.normalize(s.lowercase(), Normalizer.Form.NFD)
        .replace(Regex("\\p{M}+"), "").replace(Regex("[^a-z0-9]+"), " ").trim()

    // ------------------------------------------------------------ the server
    /** Just started, the server takes a few seconds to answer. */
    private fun ready() {
        val until = SystemClock.elapsedRealtime() + 25_000
        while (running && !answers()) {
            if (SystemClock.elapsedRealtime() > until) throw IllegalStateException(t("IsmaVibe no responde", "IsmaVibe isn't answering"))
            Thread.sleep(700)
        }
    }

    private fun open(path: String) = (URL(if (path.startsWith("http")) path else VibeDeckService.base + path.removePrefix("/"))
        .openConnection() as HttpURLConnection).apply { connectTimeout = 2_000; readTimeout = 15_000 }

    private fun read(c: HttpURLConnection): String = try {
        val ok = c.responseCode == 200
        val body = (if (ok) c.inputStream else c.errorStream)?.bufferedReader()?.use { it.readText() }.orEmpty()
        if (!ok) throw IllegalStateException(try { JSONObject(body).getString("error") } catch (_: Exception) { "http ${c.responseCode}" })
        body
    } finally { c.disconnect() }

    private fun get(path: String) = read(open(path))

    private fun post(path: String, body: JSONObject) = read(open(path).apply {
        requestMethod = "POST"; doOutput = true
        setRequestProperty("Content-Type", "application/json")
        outputStream.use { it.write(body.toString().toByteArray()) }
    })

    /** What happened, for the "Test" list: a photo of it says what worked in the car. */
    private fun note(s: String) {
        Log.i(TAG, s)
        synchronized(LOG) {
            LOG += SimpleDateFormat("HH:mm:ss", Locale.US).format(Date()) + "  " + s
            while (LOG.size > 30) LOG.removeAt(0)
        }
        main.post { try { notifyChildrenChanged(DIAG) } catch (_: Exception) {} }
    }

    companion object {
        private const val TAG = "IsmaVibe/Car"
        private const val ROOT = "root"
        private const val RADIOS = "radios"
        private const val NOW = "now"
        private const val FAVS = "favs"
        private const val DIAG = "diag"
        private val LOG = mutableListOf<String>()
        /** Android Auto and Google's assistant in the car. */
        private val CARS = setOf("com.google.android.projection.gearhead", "com.google.android.googlequicksearchbox",
            "com.google.android.carassistant")
    }
}
