package io.github.latchdrift.vibedeck

import android.app.ActivityManager
import android.app.UiModeManager
import android.content.Context
import android.content.res.Configuration
import android.os.Build
import android.util.Log
import com.k2fsa.sherpa.onnx.OfflineTts
import com.k2fsa.sherpa.onnx.OfflineTtsConfig
import com.k2fsa.sherpa.onnx.OfflineTtsKokoroModelConfig
import com.k2fsa.sherpa.onnx.OfflineTtsModelConfig
import org.json.JSONObject
import java.io.File
import java.io.RandomAccessFile
import java.net.HttpURLConnection
import java.net.URL

/**
 * Michael, the narrator's Kokoro voice, made right on the phone or tablet
 * (the same voice the PC uses), with sherpa-onnx.
 *
 * Downloaded once when the user picks it in Settings (~122 MB): the Kokoro
 * v1.0 int8 model, the English word list, a few espeak-ng files for names the
 * word list doesn't know, and only Michael's slice of the voices file (the
 * other 53 voices stay as zeros, so 0.5 MB instead of 28 MB).
 *
 * Making a line takes the CPU for a few seconds (roughly as long as the line
 * itself on a recent phone), once per song, well before it is said. Only on
 * 64-bit phones and tablets with 3 GB of RAM or more; TVs keep the system voice.
 */
object KokoroVoice {
    private const val TAG = "IsmaVibe"
    private const val REV = "d384ef19c482b7ada4a247f3441a652c9c3a7c87"
    private const val BASE = "https://huggingface.co/csukuangfj/kokoro-int8-multi-lang-v1_0/resolve/$REV/"
    const val SID = 16                         // am_michael in kokoro-multi-lang-v1_0
    private const val VOICES = 54
    private const val VOICE_BYTES = 522_240L   // one voice: 510 × 256 floats

    private val FILES = linkedMapOf(
        "model.int8.onnx" to 114_260_535L,
        "lexicon-us-en.txt" to 5_956_885L,
        "tokens.txt" to 687L,
        "espeak-ng-data/en_dict" to 166_944L,
        "espeak-ng-data/intonations" to 2_040L,
        "espeak-ng-data/phondata" to 550_424L,
        "espeak-ng-data/phondata-manifest" to 21_821L,
        "espeak-ng-data/phonindex" to 39_074L,
        "espeak-ng-data/phontab" to 55_796L,
        "espeak-ng-data/lang/gmw/en" to 140L,
        "espeak-ng-data/lang/gmw/en-US" to 257L,
        "espeak-ng-data/lang/gmw/en-US-nyc" to 271L,
        "espeak-ng-data/lang/gmw/en-029" to 335L,
        "espeak-ng-data/lang/gmw/en-GB-scotland" to 295L,
        "espeak-ng-data/lang/gmw/en-GB-x-gbclan" to 238L,
        "espeak-ng-data/lang/gmw/en-GB-x-gbcwmd" to 188L,
        "espeak-ng-data/lang/gmw/en-GB-x-rp" to 249L,
    )
    private val TOTAL = FILES.values.sum() + VOICE_BYTES

    @Volatile var state = "none"      // none | downloading | ready | error
        private set
    @Volatile private var done = 0L
    @Volatile private var error = ""
    private var tts: OfflineTts? = null

    private fun dir(c: Context) = File(c.filesDir, "kokoro-michael")

    /** 64-bit, 3 GB of RAM or more, and not a TV. */
    fun supported(c: Context): Boolean {
        if (!Build.SUPPORTED_ABIS.contains("arm64-v8a")) return false
        val ui = c.getSystemService(Context.UI_MODE_SERVICE) as UiModeManager
        if (ui.currentModeType == Configuration.UI_MODE_TYPE_TELEVISION) return false
        val mi = ActivityManager.MemoryInfo()
        (c.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager).getMemoryInfo(mi)
        return mi.totalMem >= 2_800L * 1024 * 1024
    }

    fun ready(c: Context): Boolean {
        if (state == "ready") return true
        if (state == "downloading") return false
        val d = dir(c)
        val ok = FILES.all { (n, size) -> File(d, n).length() == size } &&
                 File(d, "voices.bin").length() == VOICES * VOICE_BYTES
        if (ok) state = "ready"
        return ok
    }

    fun info(c: Context): String = JSONObject()
        .put("supported", supported(c))
        .put("state", if (ready(c)) "ready" else state)
        .put("progress", if (TOTAL > 0) done.toDouble() / TOTAL else 0.0)
        .put("mb", TOTAL / 1_000_000)
        .put("error", error)
        .toString()

    /** Downloads what's missing, in the background. */
    @Synchronized
    fun prepare(c: Context) {
        if (!supported(c) || ready(c) || state == "downloading") return
        state = "downloading"; done = 0; error = ""
        val app = c.applicationContext
        Thread {
            try {
                val d = dir(app)
                for ((name, size) in FILES) {
                    val f = File(d, name)
                    if (f.length() == size) { done += size; continue }
                    fetch(BASE + name, f, size, null)
                }
                val v = File(d, "voices.bin")
                if (v.length() != VOICES * VOICE_BYTES) {
                    val slice = File(d, "michael.part")
                    fetch(BASE + "voices.bin", slice, VOICE_BYTES, SID * VOICE_BYTES)
                    val tmp = File(d, "voices.bin.tmp")
                    RandomAccessFile(tmp, "rw").use { out ->
                        out.setLength(VOICES * VOICE_BYTES)        // zeros
                        out.seek(SID * VOICE_BYTES)
                        out.write(slice.readBytes())
                    }
                    slice.delete()
                    if (!tmp.renameTo(v)) throw IllegalStateException("could not save the voice")
                } else done += VOICE_BYTES
                state = "ready"
                Log.i(TAG, "Kokoro (Michael) ready on this device")
            } catch (e: Exception) {
                Log.w(TAG, "Kokoro download failed", e)
                error = e.message ?: e.javaClass.simpleName
                state = "error"
            }
        }.start()
    }

    private fun fetch(url: String, f: File, size: Long, from: Long?) {
        f.parentFile?.mkdirs()
        val tmp = File(f.path + ".tmp")
        val c = (URL(url).openConnection() as HttpURLConnection).apply {
            connectTimeout = 15000; readTimeout = 30000; instanceFollowRedirects = true
            setRequestProperty("User-Agent", "IsmaVibe (https://github.com/latchdrift/IsmaVibe)")
            if (from != null) setRequestProperty("Range", "bytes=$from-${from + size - 1}")
        }
        try {
            if (c.responseCode !in 200..299) throw IllegalStateException("HTTP ${c.responseCode} for ${f.name}")
            c.inputStream.use { inp ->
                tmp.outputStream().use { out ->
                    val buf = ByteArray(64 * 1024)
                    var got = 0L
                    while (true) {
                        val n = inp.read(buf)
                        if (n < 0) break
                        out.write(buf, 0, n); got += n; done += n
                    }
                    if (got != size) throw IllegalStateException("${f.name}: got $got of $size bytes")
                }
            }
            if (f.exists()) f.delete()
            if (!tmp.renameTo(f)) throw IllegalStateException("could not save ${f.name}")
        } finally {
            c.disconnect()
            tmp.delete()
        }
    }

    /** Says the text into a WAV file with Michael's voice. False if it can't. */
    @Synchronized
    fun synth(c: Context, text: String, out: File): Boolean {
        if (!ready(c) || text.isBlank()) return false
        return try {
            val t = tts ?: load(c).also { tts = it }
            val t0 = System.currentTimeMillis()
            val audio = t.generate(text, SID, 1.0f)
            if (audio.samples.isEmpty()) return false
            val ok = audio.save(out.absolutePath)
            Log.i(TAG, "Kokoro: %.1f s of voice in %.1f s".format(
                audio.samples.size.toDouble() / audio.sampleRate, (System.currentTimeMillis() - t0) / 1000.0))
            ok && out.length() > 1000
        } catch (e: Throwable) {
            Log.w(TAG, "Kokoro couldn't speak", e)
            false
        }
    }

    private fun load(c: Context): OfflineTts {
        val d = dir(c).absolutePath
        val kokoro = OfflineTtsKokoroModelConfig(
            model = "$d/model.int8.onnx", voices = "$d/voices.bin", tokens = "$d/tokens.txt",
            dataDir = "$d/espeak-ng-data", lexicon = "$d/lexicon-us-en.txt", lang = "en-us", dictDir = "", lengthScale = 1.0f)
        val threads = Runtime.getRuntime().availableProcessors().coerceIn(1, 4)
        val model = OfflineTtsModelConfig(kokoro = kokoro, numThreads = threads, debug = false, provider = "cpu")
        return OfflineTts(assetManager = null, config = OfflineTtsConfig(model = model))
    }

    /** Frees the model's memory (~300 MB) when the narrator is turned off. */
    @Synchronized
    fun free() {
        try { tts?.release() } catch (_: Throwable) {}
        tts = null
    }
}
