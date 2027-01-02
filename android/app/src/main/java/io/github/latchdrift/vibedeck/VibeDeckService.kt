package io.github.latchdrift.vibedeck

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.wifi.WifiManager
import android.os.Build
import android.os.IBinder
import android.os.PowerManager
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import androidx.media.app.NotificationCompat.MediaStyle
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale

/**
 * Keeps IsmaVibe going in the background and shows what the DJ is doing.
 *
 * Two ways to run:
 *  - on this device (Sonos, TIDAL here, YouTube Music here): starts the
 *    IsmaVibe Python server so the deck and Auto-DJ keep working with the
 *    screen off;
 *  - Pear on a PC (EXTRA_BASE = the PC's address): no server here, only the
 *    notification, read from the PC.
 *
 * The notification shows the DJ's mode, the song now and the next one, with
 * ⏮ ⏯ ⏭. It asks the server for a tiny summary (/api/notify, a few hundred
 * bytes) every 2 s with the screen on and every 5 s with it off, and only
 * redraws when something changed.
 */
class VibeDeckService : Service() {

    private var serverThread: Thread? = null
    private var multicastLock: WifiManager.MulticastLock? = null
    private var wakeLock: PowerManager.WakeLock? = null
    @Volatile private var poller: Thread? = null
    @Volatile private var running = false

    // the narrator: runs here so it keeps working with the app in the background
    private val narrator by lazy { NarratorEngine(this) { base } }
    @Volatile private var narrTicker: Thread? = null
    private var narrLock: PowerManager.WakeLock? = null

    // what the notification shows now
    private var lastKey = ""
    private var artFor = ""
    private var art: Bitmap? = null
    private var playing = false
    private var missed = 0

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_STOP -> { stopSelf(); return START_NOT_STICKY }
            ACTION_PREV -> { send("previous"); return START_STICKY }
            ACTION_TOGGLE -> { send("toggle"); return START_STICKY }
            ACTION_NEXT -> { send("next"); return START_STICKY }
        }
        MediaBridge.init(this)
        // a restart by Android (no intent) keeps the way it ran last time
        base = if (intent == null) savedBase() else intent.getStringExtra(EXTRA_BASE) ?: MainActivity.LOCAL
        lastKey = ""
        artFor = ""
        startInForeground(build(null))
        if (base == MainActivity.LOCAL) {
            acquireLocks()
            startServer()
        } else {
            stopServer()        // the PC does the work: nothing runs here but the notification
            releaseLocks()
        }
        startPolling()
        NarratorEngine.current = narrator
        startNarrator()
        return START_STICKY
    }

    private fun savedBase(): String {
        val p = getSharedPreferences("vd", Context.MODE_PRIVATE)
        val pc = p.getString("server", null)
        return if (BuildConfig.EDITION != "play" && p.getString("mode", "device") == "pc" && pc != null) pc else MainActivity.LOCAL
    }

    // ------------------------------------------------------------ notification
    private fun channel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            nm.createNotificationChannel(
                NotificationChannel(CHANNEL, getString(R.string.notif_channel), NotificationManager.IMPORTANCE_LOW).apply {
                    setShowBadge(false)
                    lockscreenVisibility = Notification.VISIBILITY_PUBLIC
                }
            )
        }
    }

    private fun pending(action: String, code: Int) = PendingIntent.getService(
        this, code, Intent(this, VibeDeckService::class.java).setAction(action),
        PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
    )

    /** n = the server's summary, or null while it isn't answering yet. */
    private fun build(n: JSONObject?): Notification {
        channel()
        val open = PendingIntent.getActivity(
            this, 0, Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_REORDER_TO_FRONT),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        val b = NotificationCompat.Builder(this, CHANNEL)
            .setSmallIcon(R.drawable.ic_notification)
            .setContentIntent(open)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setShowWhen(false)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .setCategory(NotificationCompat.CATEGORY_TRANSPORT)
            .setPriority(NotificationCompat.PRIORITY_LOW)

        val title = n?.optString("title").orEmpty()
        if (n == null || title.isEmpty()) {
            b.setContentTitle(if (n == null && base != MainActivity.LOCAL && missed > 2) getString(R.string.notif_pc_lost)
                              else getString(R.string.notif_title))
                .setContentText(if (n == null) getString(R.string.notif_text) else djLine(n) + " · " + getString(R.string.notif_nothing))
                .addAction(R.drawable.ic_n_stop, getString(R.string.notif_stop), pending(ACTION_STOP, 4))
                .setStyle(MediaStyle().setShowActionsInCompactView(0))
            return b.build()
        }

        val artist = n.optString("artist")
        val now = if (artist.isNotEmpty()) "$title — $artist" else title
        val nx = n.optJSONObject("next")
        val nextLine = when {
            nx != null && nx.optString("title").isNotEmpty() -> {
                val s = nx.optString("title") + (nx.optString("artist").let { if (it.isNotEmpty()) " — $it" else "" })
                getString(if (n.optString("next_by") == "dj") R.string.notif_next_dj else R.string.notif_next_song, s)
            }
            else -> getString(R.string.notif_next_none)
        }
        playing = n.optBoolean("playing")
        b.setContentTitle(now)
            .setContentText(nextLine)
            .setSubText(djLine(n))
            .setStyle(MediaStyle().setShowActionsInCompactView(0, 1, 2))
            .addAction(R.drawable.ic_n_prev, getString(R.string.notif_prev), pending(ACTION_PREV, 1))
            .addAction(if (playing) R.drawable.ic_n_pause else R.drawable.ic_n_play, getString(R.string.notif_toggle), pending(ACTION_TOGGLE, 2))
            .addAction(R.drawable.ic_n_next, getString(R.string.notif_next), pending(ACTION_NEXT, 3))
            .addAction(R.drawable.ic_n_stop, getString(R.string.notif_stop), pending(ACTION_STOP, 4))
        art?.let { b.setLargeIcon(it) }
        return b.build()
    }

    /** "DJ al mando · misma vibra · Colombia · Sonos Sala" */
    private fun djLine(n: JSONObject): String {
        val parts = mutableListOf(getString(when (n.optString("autodj")) {
            "always" -> R.string.dj_always
            "end" -> R.string.dj_end
            else -> R.string.dj_off
        }))
        when (n.optString("filter")) {
            "keep" -> parts += getString(R.string.vibe_keep)
            "up" -> parts += getString(R.string.vibe_up)
            "down" -> parts += getString(R.string.vibe_down)
        }
        when (n.optString("tone")) {
            "light" -> parts += getString(R.string.tone_light)
            "dark" -> parts += getString(R.string.tone_dark)
        }
        if (n.optBoolean("epic")) parts += getString(R.string.epic_on)
        val cc = n.optString("country")
        n.optJSONArray("region")?.takeIf { it.length() == 2 }
            ?.let { parts += it.getString(if (Locale.getDefault().language == "es") 0 else 1) }
        if (cc.length == 2) parts += Locale("", cc).getDisplayCountry(Locale.getDefault()).ifEmpty { cc }
        val where = when (n.optString("mode")) {
            "tidal" -> getString(R.string.where_tidal)
            "ytmusic" -> getString(R.string.where_ytmusic)
            "pear" -> getString(R.string.where_pear)
            else -> n.optString("where").let { if (it.isNotEmpty() && it != "Sonos") "Sonos $it" else getString(R.string.where_sonos) }
        }
        parts += where
        return parts.joinToString(" · ")
    }

    private fun startInForeground(n: Notification) {
        val type = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q)
            ServiceInfo.FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE else 0
        ServiceCompat.startForeground(this, NOTIF_ID, n, type)
    }

    private fun show(n: Notification) {
        (getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager).notify(NOTIF_ID, n)
    }

    // ------------------------------------------------------------ polling
    private fun startPolling() {
        if (poller?.isAlive == true) return
        running = true
        poller = Thread({
            val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
            while (running) {
                try { refresh() } catch (e: Exception) { Log.d(TAG, "notification refresh failed", e) }
                try { Thread.sleep(if (pm.isInteractive) 2_000 else 5_000) } catch (_: InterruptedException) {}
            }
        }, "vibedeck-notify").apply { isDaemon = true; start() }
    }

    @Synchronized
    private fun refresh() {
        val n = try { JSONObject(get(base + "api/notify")) } catch (_: Exception) { null }
        if (n == null) {
            missed++
            if (missed == 3) { lastKey = ""; show(build(null)) }
            return
        }
        missed = 0
        try { narrator.feed(n) } catch (e: Exception) { Log.d(TAG, "narrator feed failed", e) }
        val songKey = n.optString("title") + "|" + n.optString("artist")
        if (songKey != artFor) {
            artFor = songKey
            art = loadArt(n.optString("art"))
        }
        // the notification only redraws when what it shows changes (not the song's position)
        val key = JSONObject(n.toString()).apply { remove("position"); remove("duration") }.toString()
        if (key == lastKey) return
        lastKey = key
        show(build(n))
    }

    /** The cover, small (it's only a thumbnail), once per song. */
    private fun loadArt(path: String): Bitmap? {
        if (path.isEmpty()) return null
        return try {
            val url = if (path.startsWith("http")) path else base + path.removePrefix("/")
            val c = (URL(url).openConnection() as HttpURLConnection).apply { connectTimeout = 2000; readTimeout = 4000 }
            val bytes = c.inputStream.use { it.readBytes() }
            c.disconnect()
            val opts = BitmapFactory.Options().apply { inJustDecodeBounds = true }
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size, opts)
            var sample = 1
            while (maxOf(opts.outWidth, opts.outHeight) / (sample * 2) >= 256) sample *= 2
            BitmapFactory.decodeByteArray(bytes, 0, bytes.size, BitmapFactory.Options().apply { inSampleSize = sample })
        } catch (e: Exception) {
            Log.d(TAG, "no cover for the notification", e); null
        }
    }

    private fun send(action: String) {
        Thread {
            try {
                val c = (URL(base + "api/control").openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"; doOutput = true; connectTimeout = 2000; readTimeout = 8000
                    setRequestProperty("Content-Type", "application/json")
                }
                c.outputStream.use { it.write(JSONObject().put("action", action).toString().toByteArray()) }
                c.responseCode
                c.disconnect()
            } catch (e: Exception) {
                Log.d(TAG, "control $action failed", e)
            }
            try { Thread.sleep(400); refresh() } catch (_: Exception) {}
        }.start()
    }

    private fun get(url: String): String {
        val c = (URL(url).openConnection() as HttpURLConnection).apply { connectTimeout = 1500; readTimeout = 2500 }
        return try {
            if (c.responseCode != 200) throw IllegalStateException("http ${c.responseCode}")
            c.inputStream.bufferedReader().use { it.readText() }
        } finally { c.disconnect() }
    }

    // ------------------------------------------------------------ the server
    private fun acquireLocks() {
        if (multicastLock == null) {
            val wifi = applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
            multicastLock = wifi.createMulticastLock("vibedeck-sonos").apply {
                setReferenceCounted(false); acquire()
            }
        }
        if (wakeLock == null) {
            val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
            wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "vibedeck:server").apply {
                setReferenceCounted(false); acquire()
            }
        }
    }

    private fun releaseLocks() {
        multicastLock?.let { if (it.isHeld) it.release() }
        wakeLock?.let { if (it.isHeld) it.release() }
        multicastLock = null
        wakeLock = null
    }

    private fun startServer() {
        if (serverThread?.isAlive == true) return
        if (!Python.isStarted()) Python.start(AndroidPlatform(this))
        val dir = filesDir.absolutePath
        serverThread = Thread({
            try {
                Python.getInstance().getModule("vibedeck_android").callAttr("serve", dir, BuildConfig.EDITION)
            } catch (t: Throwable) {
                Log.e(TAG, "IsmaVibe server stopped", t)
            }
        }, "vibedeck-server").apply { isDaemon = true; start() }
    }

    private fun stopServer() {
        try {
            if (Python.isStarted() && serverThread?.isAlive == true)
                Python.getInstance().getModule("vibedeck_android").callAttr("stop")
        } catch (t: Throwable) {
            Log.w(TAG, "stop failed", t)
        }
        serverThread = null
    }

    /** Keeps time for the narrator every half second (cheap: no network unless it's time). */
    private fun startNarrator() {
        if (narrTicker?.isAlive == true) return
        narrTicker = Thread({
            while (running) {
                try {
                    narrator.tick()
                    narratorLock(narrator.on)
                } catch (e: Exception) { Log.d(TAG, "narrator tick failed", e) }
                try { Thread.sleep(500) } catch (_: InterruptedException) {}
            }
        }, "vibedeck-narrator").apply { isDaemon = true; start() }
    }

    /** With the narrator on, keep the CPU awake (screen off) so it talks on time. */
    private fun narratorLock(on: Boolean) {
        if (on && narrLock == null) {
            val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
            narrLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "vibedeck:narrator").apply {
                setReferenceCounted(false); acquire()
            }
        } else if (!on && narrLock != null) {
            narrLock?.let { if (it.isHeld) it.release() }
            narrLock = null
        }
    }

    override fun onDestroy() {
        running = false
        narrTicker?.interrupt()
        narrator.release()
        if (NarratorEngine.current === narrator) NarratorEngine.current = null
        narratorLock(false)
        poller?.interrupt()
        stopServer()
        releaseLocks()
        super.onDestroy()
    }

    companion object {
        const val TAG = "IsmaVibe"
        const val CHANNEL = "vibedeck"
        const val NOTIF_ID = 42
        const val ACTION_STOP = "io.github.latchdrift.vibedeck.STOP"
        const val ACTION_PREV = "io.github.latchdrift.vibedeck.PREV"
        const val ACTION_TOGGLE = "io.github.latchdrift.vibedeck.TOGGLE"
        const val ACTION_NEXT = "io.github.latchdrift.vibedeck.NEXT"
        const val EXTRA_BASE = "base"   // a PC's address (Pear on a PC); none = this device

        /** Where the notification reads from and sends ⏮ ⏯ ⏭ to. */
        @Volatile var base: String = MainActivity.LOCAL
    }
}
