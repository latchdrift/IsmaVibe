package io.github.latchdrift.vibedeck

import android.Manifest
import android.annotation.SuppressLint
import android.app.ActivityManager
import android.app.UiModeManager
import android.content.res.Configuration
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.WindowManager
import android.webkit.RenderProcessGoneDetail
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import java.net.HttpURLConnection
import java.net.URL

/** Full-screen deck: starts the background server and shows its UI. */
class MainActivity : AppCompatActivity() {

    private lateinit var web: WebView
    private val handler = Handler(Looper.getMainLooper())
    private var pageReady = false
    @Volatile private var waiting = false

    private val isTv by lazy {
        (getSystemService(UI_MODE_SERVICE) as UiModeManager).currentModeType == Configuration.UI_MODE_TYPE_TELEVISION
    }
    // Tells the deck how strong this device is (see "Visual effects" in index.html):
    // "lite" for 32-bit systems, low-RAM devices or few cores; otherwise "probe" and
    // the deck measures its own frame rate once and picks full or lite.
    private val fxHint by lazy {
        val am = getSystemService(ACTIVITY_SERVICE) as ActivityManager
        val mem = ActivityManager.MemoryInfo().also { am.getMemoryInfo(it) }
        val is64 = Build.SUPPORTED_64_BIT_ABIS.isNotEmpty()
        val cores = Runtime.getRuntime().availableProcessors()
        if (!is64 || am.isLowRamDevice || mem.totalMem < 2_500_000_000L || cores < 4) "lite" else "probe"
    }
    private val deckUrl get() = DECK_URL + "?hint=" + fxHint + (if (isTv) "&tv=1" else "")

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        MediaBridge.init(this)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        goImmersive()

        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        }
        ContextCompat.startForegroundService(this, Intent(this, VibeDeckService::class.java))

        web = newWebView()
        setContentView(web)
        showSplash()
        loadWhenReady()

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                // let the page close its own panels first (queue, song sheet)
                web.evaluateJavascript("(window.vdBack && window.vdBack()) ? 'y' : 'n'") { r ->
                    if (r?.contains("y") == true) return@evaluateJavascript
                    // from the setup page go back to the deck; from the deck leave the app running
                    if (web.url?.contains("/setup") == true && web.canGoBack()) web.goBack() else moveTaskToBack(true)
                }
            }
        })
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun newWebView() = WebView(this).apply {
        setBackgroundColor(Color.parseColor("#0B0B10"))
        settings.javaScriptEnabled = true
        settings.domStorageEnabled = true
        settings.mediaPlaybackRequiresUserGesture = true
        webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, req: WebResourceRequest): Boolean {
                val url = req.url
                // our own pages stay inside; anything else (e.g. developer.tidal.com) opens in the browser
                if (url.host == "127.0.0.1" || url.host == "localhost") return false
                startActivity(Intent(Intent.ACTION_VIEW, url))
                return true
            }

            override fun onReceivedError(view: WebView, req: WebResourceRequest, err: WebResourceError) {
                // server went away for a moment: show the splash (never Android's error page) and retry
                if (req.isForMainFrame) { showSplash(); loadWhenReady() }
            }

            override fun onPageFinished(view: WebView, url: String) {
                pageReady = true
            }

            override fun onRenderProcessGone(view: WebView, detail: RenderProcessGoneDetail): Boolean {
                // the page's renderer crashed or was killed (low memory on TVs): start a fresh one
                rebuildWebView()
                return true
            }
        }
    }

    private fun rebuildWebView() {
        pageReady = false
        val old = web
        web = newWebView()
        setContentView(web)
        (old.parent as? android.view.ViewGroup)?.removeView(old)
        old.destroy()
        showSplash()
        loadWhenReady()
    }

    private fun showSplash() = web.loadDataWithBaseURL(null, splashHtml(), "text/html", "utf-8", null)

    /** Waits in the background until the local server answers, then opens the deck. */
    private fun loadWhenReady() {
        if (waiting) return
        waiting = true
        Thread {
            val until = System.currentTimeMillis() + 90_000
            while (System.currentTimeMillis() < until && !isFinishing) {
                if (serverUp()) break
                Thread.sleep(300)
            }
            waiting = false
            handler.post { if (!isFinishing) loadDeck() }
        }.start()
    }

    private fun serverUp(): Boolean = try {
        (URL(DECK_URL).openConnection() as HttpURLConnection).run {
            connectTimeout = 400; readTimeout = 1500
            val ok = responseCode == 200
            disconnect(); ok
        }
    } catch (e: Exception) { false }

    private fun loadDeck() = web.loadUrl(deckUrl)

    // Watchdog: every few seconds check the page still answers. On weak TVs the
    // page's renderer can freeze (no spinning, remote ignored); then start a fresh one.
    private val watchdog = object : Runnable {
        override fun run() {
            if (pageReady && !isFinishing) {
                var answered = false
                web.evaluateJavascript("1") { answered = true }
                handler.postDelayed({ if (!answered && pageReady && !isFinishing) rebuildWebView() }, 4000)
            }
            handler.postDelayed(this, 10_000)
        }
    }

    override fun onResume() {
        super.onResume()
        handler.removeCallbacks(watchdog)
        handler.postDelayed(watchdog, 1500)
    }

    override fun onPause() {
        handler.removeCallbacks(watchdog)
        super.onPause()
    }

    override fun onWindowFocusChanged(hasFocus: Boolean) {
        super.onWindowFocusChanged(hasFocus)
        if (hasFocus) goImmersive()
    }

    private fun goImmersive() {
        WindowCompat.setDecorFitsSystemWindows(window, false)
        WindowInsetsControllerCompat(window, window.decorView).apply {
            hide(WindowInsetsCompat.Type.systemBars())
            systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        }
    }

    private fun splashHtml() = """
        <html><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;
        background:#0B0B10;color:#9a9aab;font-family:sans-serif;font-size:18px">${getString(R.string.starting)}</body></html>
    """.trimIndent()

    override fun onDestroy() {
        handler.removeCallbacksAndMessages(null)
        web.destroy()
        super.onDestroy()
    }

    companion object {
        const val DECK_URL = "http://127.0.0.1:5000/"
    }
}
