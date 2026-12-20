package io.github.latchdrift.vibedeck

import android.media.MediaCodec
import android.media.MediaExtractor
import android.media.MediaFormat
import android.util.Log
import java.nio.ByteOrder
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.floor
import kotlin.math.ln
import kotlin.math.log2
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * Estimates BPM and key from a short preview (Deezer's 30 s mp3) for
 * "manual matching". Native Kotlin so the APK doesn't grow: Android's own
 * MediaCodec decodes the audio, and the analysis is the same small algorithm
 * as vibedeck/audio_analysis.py (spectral-flux tempo + Krumhansl key).
 *
 * Called from Python (Chaquopy): AudioAnalyzer.analyze(url) -> "bpm;note;scale"
 * or "" when it can't tell.
 */
object AudioAnalyzer {
    private const val TAG = "VibeDeckAnalyzer"
    private const val SR = 11025
    private val NOTES = arrayOf("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
    private val MAJOR = doubleArrayOf(6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88)
    private val MINOR = doubleArrayOf(6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17)

    @JvmStatic
    fun analyze(url: String): String {
        return try {
            val y = decode(url) ?: return ""
            analyzeSamples(y)
        } catch (e: Throwable) {
            Log.w(TAG, "analysis failed: ${e.message}")
            ""
        }
    }

    /** Decode to mono float samples at SR (11025 Hz). */
    private fun decode(url: String): FloatArray? {
        val ex = MediaExtractor()
        var codec: MediaCodec? = null
        try {
            ex.setDataSource(url)
            var track = -1
            for (i in 0 until ex.trackCount) {
                val mime = ex.getTrackFormat(i).getString(MediaFormat.KEY_MIME) ?: ""
                if (mime.startsWith("audio/")) { track = i; break }
            }
            if (track < 0) return null
            ex.selectTrack(track)
            val fmt = ex.getTrackFormat(track)
            codec = MediaCodec.createDecoderByType(fmt.getString(MediaFormat.KEY_MIME)!!)
            codec.configure(fmt, null, null, 0)
            codec.start()

            var srcRate = fmt.getInteger(MediaFormat.KEY_SAMPLE_RATE)
            var channels = fmt.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
            val mono = ArrayList<Float>(srcRate * 32)
            val info = MediaCodec.BufferInfo()
            var inDone = false
            var outDone = false
            val deadline = System.currentTimeMillis() + 20_000
            while (!outDone && System.currentTimeMillis() < deadline) {
                if (!inDone) {
                    val inIdx = codec.dequeueInputBuffer(10_000)
                    if (inIdx >= 0) {
                        val buf = codec.getInputBuffer(inIdx)!!
                        val n = ex.readSampleData(buf, 0)
                        if (n < 0) {
                            codec.queueInputBuffer(inIdx, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM)
                            inDone = true
                        } else {
                            codec.queueInputBuffer(inIdx, 0, n, ex.sampleTime, 0)
                            ex.advance()
                        }
                    }
                }
                val outIdx = codec.dequeueOutputBuffer(info, 10_000)
                if (outIdx == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    val of = codec.outputFormat
                    srcRate = of.getInteger(MediaFormat.KEY_SAMPLE_RATE)
                    channels = of.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
                } else if (outIdx >= 0) {
                    val ob = codec.getOutputBuffer(outIdx)!!
                    ob.position(info.offset); ob.limit(info.offset + info.size)
                    val sb = ob.order(ByteOrder.LITTLE_ENDIAN).asShortBuffer()
                    val frames = sb.remaining() / max(1, channels)
                    for (f in 0 until frames) {
                        var acc = 0f
                        for (c in 0 until channels) acc += sb.get(f * channels + c) / 32768f
                        mono.add(acc / channels)
                    }
                    codec.releaseOutputBuffer(outIdx, false)
                    if (info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM != 0) outDone = true
                }
            }
            if (mono.size < srcRate * 8) return null
            // resample to SR by linear interpolation
            val ratio = srcRate.toDouble() / SR
            val n = (mono.size / ratio).toInt()
            val out = FloatArray(n)
            for (i in 0 until n) {
                val p = i * ratio
                val j = p.toInt()
                val fr = (p - j).toFloat()
                val a = mono[j]
                val b = if (j + 1 < mono.size) mono[j + 1] else a
                out[i] = a + (b - a) * fr
            }
            return out
        } finally {
            try { codec?.stop() } catch (_: Throwable) {}
            try { codec?.release() } catch (_: Throwable) {}
            ex.release()
        }
    }

    // ---------------------------------------------------------------- DSP

    /** In-place radix-2 FFT. re/im length must be a power of two. */
    private fun fft(re: DoubleArray, im: DoubleArray) {
        val n = re.size
        var j = 0
        for (i in 1 until n) {
            var bit = n shr 1
            while (j and bit != 0) { j = j xor bit; bit = bit shr 1 }
            j = j xor bit
            if (i < j) {
                var t = re[i]; re[i] = re[j]; re[j] = t
                t = im[i]; im[i] = im[j]; im[j] = t
            }
        }
        var len = 2
        while (len <= n) {
            val ang = -2 * PI / len
            val wr = cos(ang); val wi = sin(ang)
            var i = 0
            while (i < n) {
                var cr = 1.0; var ci = 0.0
                for (k in 0 until len / 2) {
                    val ur = re[i + k]; val ui = im[i + k]
                    val vr = re[i + k + len / 2] * cr - im[i + k + len / 2] * ci
                    val vi = re[i + k + len / 2] * ci + im[i + k + len / 2] * cr
                    re[i + k] = ur + vr; im[i + k] = ui + vi
                    re[i + k + len / 2] = ur - vr; im[i + k + len / 2] = ui - vi
                    val nr = cr * wr - ci * wi
                    ci = cr * wi + ci * wr; cr = nr
                }
                i += len
            }
            len = len shl 1
        }
    }

    private fun hann(n: Int) = DoubleArray(n) { 0.5 - 0.5 * cos(2 * PI * it / (n - 1)) }

    /** Magnitude spectra (bins 0..n/2) of overlapping frames. */
    private fun stft(y: FloatArray, nFft: Int, hop: Int): Array<DoubleArray> {
        val w = hann(nFft)
        val frames = 1 + (y.size - nFft) / hop
        val re = DoubleArray(nFft); val im = DoubleArray(nFft)
        return Array(frames) { f ->
            for (i in 0 until nFft) { re[i] = y[f * hop + i] * w[i]; im[i] = 0.0 }
            fft(re, im)
            DoubleArray(nFft / 2 + 1) { k -> sqrt(re[k] * re[k] + im[k] * im[k]) }
        }
    }

    fun analyzeSamples(input: FloatArray): String {
        if (input.size < SR * 8) return ""
        var peak = 0f
        for (v in input) peak = max(peak, abs(v))
        val y = if (peak > 0) FloatArray(input.size) { input[it] / peak } else input

        // tempo: spectral flux onset envelope -> autocorrelation
        val nFft = 1024; val hop = 128
        val spec = stft(y, nFft, hop)
        val frames = spec.size
        val flux = DoubleArray(max(0, frames - 1))
        var prev = DoubleArray(nFft / 2 + 1) { ln(1 + 100 * spec[0][it]) }
        for (f in 1 until frames) {
            var s = 0.0
            val cur = DoubleArray(nFft / 2 + 1) { ln(1 + 100 * spec[f][it]) }
            for (k in cur.indices) s += max(0.0, cur[k] - prev[k])
            flux[f - 1] = s
            prev = cur
        }
        val k = 16
        val smooth = DoubleArray(flux.size)
        for (i in flux.indices) {
            var s = 0.0; var c = 0
            for (d in -k / 2 until k / 2) { val j = i + d; if (j in flux.indices) { s += flux[j]; c++ } }
            smooth[i] = max(0.0, flux[i] - s / k)
        }
        val fps = SR.toDouble() / hop
        // autocorrelation up to 4 beats of the slowest tempo, normalized
        val maxLag = min(smooth.size - 2, (fps * 60 / 78 * 4).toInt() + 2)
        val ac = DoubleArray(max(2, maxLag + 2))
        for (lag in 0..maxLag) {
            var s = 0.0
            for (i in 0 until smooth.size - lag) s += smooth[i] * smooth[i + lag]
            ac[lag] = s
        }
        val ac0 = if (ac[0] != 0.0) ac[0] else 1.0
        for (i in ac.indices) ac[i] /= ac0
        fun at(lag: Double): Double {
            val i0 = floor(lag).toInt().coerceIn(0, ac.size - 2)
            val f = lag - i0
            return ac[i0] * (1 - f) + ac[i0 + 1] * f
        }
        // One octave (78-156 BPM), each tempo scored with its half and double,
        // so a 92 BPM song isn't read as 184 (same as audio_analysis.py).
        var bpm = 78.0; var tempoScore = -1e18
        var cand = 78.0
        while (cand < 156.0) {
            val l1 = 60.0 * fps / cand
            val sc = at(l1) + 0.5 * at(l1 * 2) + 0.5 * at(l1 / 2) + 0.25 * at(l1 * 4)
            if (sc > tempoScore) { tempoScore = sc; bpm = cand }
            cand += 0.1
        }

        // key: chroma + Krumhansl-Kessler profiles
        val n2 = 4096; val spec2 = stft(y, n2, 2048)
        val mag = DoubleArray(n2 / 2 + 1)
        for (fr in spec2) for (i in mag.indices) mag[i] += fr[i] / spec2.size
        val chroma = DoubleArray(12)
        for (i in 1 until mag.size) {
            val f = i * SR.toDouble() / n2
            if (f < 65 || f > 2000) continue
            val pc = ((12 * log2(f / 440.0)).roundToInt() + 9).mod(12)
            chroma[pc] += sqrt(mag[i])
        }
        val cz = zscore(chroma)
        var best = -2.0; var tonic = 0; var scale = "MAJOR"
        for ((prof, name) in listOf(MAJOR to "MAJOR", MINOR to "MINOR")) {
            val p = zscore(prof)
            for (t in 0 until 12) {
                var r = 0.0
                for (i in 0 until 12) r += cz[i] * p[(i - t).mod(12)]
                r /= 12
                if (r > best) { best = r; tonic = t; scale = name }
            }
        }
        return String.format(java.util.Locale.US, "%.1f;%s;%s", bpm, NOTES[tonic], scale)
    }

    private fun zscore(a: DoubleArray): DoubleArray {
        val m = a.average()
        var v = 0.0
        for (x in a) v += (x - m) * (x - m)
        val sd = sqrt(v / a.size).let { if (it == 0.0) 1.0 else it }
        return DoubleArray(a.size) { (a[it] - m) / sd }
    }
}
