import java.net.URI
import java.security.MessageDigest

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.chaquo.python")
}

// IsmaVibe for Android TV, tablets and phones. One app, four situations:
//  - Sonos at home, TIDAL on this device, YouTube Music on this device: the
//    IsmaVibe server runs inside the app (Chaquopy).
//  - Pear on a PC: the app finds the PC running IsmaVibe + Pear Desktop on the
//    home network and shows its console.
// The Python server lives at the repo root (../../vibedeck). Copy it into the
// build so Chaquopy packages exactly that package and nothing else.
val syncVibedeck by tasks.registering(Sync::class) {
    from(rootDir.parentFile.resolve("vibedeck")) {
        exclude("**/__pycache__/**", "**/*.pyc")
    }
    into(layout.buildDirectory.dir("vdpy/vibedeck"))
}
tasks.named("preBuild") { dependsOn(syncVibedeck) }
// Chaquopy's Python tasks read build/vdpy, so they must run after the sync.
tasks.matching { it.name.contains("Python") }.configureEach { dependsOn(syncVibedeck) }

android {
    namespace = "io.github.latchdrift.vibedeck"
    compileSdk = 36

    defaultConfig {
        applicationId = "io.github.latchdrift.vibedeck"
        minSdk = 26
        targetSdk = 36
        versionCode = 63
        versionName = "0.14.0-beta.2"
        ndk {
            // 64-bit phones/tablets plus 32-bit ARM, which most Android TVs run
            // (Chaquopy ships 32-bit ARM only up to Python 3.11)
            abiFilters += listOf("arm64-v8a", "armeabi-v7a")
        }
    }

    // Two editions from the same code:
    //  full  GitHub Releases / Obtainium: the four modes (APK)
    //  play  Google Play: Sonos speakers with TIDAL only, no lyrics, a welcome note (AAB)
    // Same app id and signing key, so settings carry over between them.
    buildFeatures { buildConfig = true }
    flavorDimensions += "edition"
    productFlavors {
        create("full") {
            dimension = "edition"
            isDefault = true
            buildConfigField("String", "EDITION", "\"full\"")
        }
        create("play") {
            dimension = "edition"
            buildConfigField("String", "EDITION", "\"play\"")
        }
    }

    // Release signing comes from environment variables (set by GitHub Actions
    // from repository secrets). Without them the release build stays unsigned.
    val ksPath = System.getenv("VD_KEYSTORE_PATH")
    signingConfigs {
        if (!ksPath.isNullOrBlank()) {
            create("release") {
                storeFile = file(ksPath)
                storePassword = System.getenv("VD_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("VD_KEY_ALIAS") ?: "vibedeck"
                keyPassword = System.getenv("VD_KEY_PASSWORD") ?: System.getenv("VD_KEYSTORE_PASSWORD")
                storeType = "pkcs12"
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            if (!ksPath.isNullOrBlank()) signingConfig = signingConfigs.getByName("release")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }

    packaging {
        jniLibs {
            // sherpa-onnx (the narrator's Kokoro voice): only the 64-bit JNI + ONNX Runtime;
            // 32-bit devices and TVs keep the system voice
            excludes += listOf(
                "lib/armeabi-v7a/libsherpa-onnx-jni.so", "lib/armeabi-v7a/libonnxruntime.so",
                "lib/*/libsherpa-onnx-c-api.so", "lib/*/libsherpa-onnx-cxx-api.so",
            )
        }
    }

    dependenciesInfo {
        // no Google-encrypted dependency blob in the APK (cleaner for F-Droid later)
        includeInApk = false
        includeInBundle = false
    }
}

chaquopy {
    defaultConfig {
        version = "3.11"
        pip {
            install("soco>=0.30")
            install("requests>=2.28")
            install("ytmusicapi>=1.10")
        }
    }
    sourceSets {
        getByName("main") {
            srcDir("build/vdpy")
        }
    }
}

// sherpa-onnx 1.12.21 (Apache-2.0, https://github.com/k2-fsa/sherpa-onnx): runs the
// Kokoro voice on the phone. Fetched once from its official mirror and checked.
val sherpaAar = file("libs/sherpa-onnx-1.12.21.aar")
if (!sherpaAar.exists()) {
    sherpaAar.parentFile.mkdirs()
    val tmp = file("libs/sherpa-onnx.download")
    URI("https://huggingface.co/csukuangfj/sherpa-onnx-libs/resolve/main/android/aar/sherpa-onnx-1.12.21.aar")
        .toURL().openStream().use { inp -> tmp.outputStream().use { inp.copyTo(it) } }
    val sha = MessageDigest.getInstance("SHA-256").digest(tmp.readBytes())
        .joinToString("") { "%02x".format(it) }
    check(sha == "4ce353cda9ab9e4c2e398dfd45aeb43cca1b5f97279051d354ebcdbd043e74ef") { "sherpa-onnx AAR checksum mismatch: $sha" }
    tmp.renameTo(sherpaAar)
}

dependencies {
    implementation(files("libs/sherpa-onnx-1.12.21.aar"))
    implementation("androidx.core:core-ktx:1.16.0")
    implementation("androidx.appcompat:appcompat:1.7.1")
    // MediaStyle for the "now playing" notification (⏮ ⏯ ⏭)
    implementation("androidx.media:media:1.7.0")
}
