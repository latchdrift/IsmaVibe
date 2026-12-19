plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.chaquo.python")
}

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
        versionCode = 6
        versionName = "0.5.1"
        ndk {
            // Python 3.12+ on Android is 64-bit only; arm64 covers real tablets/phones
            abiFilters += listOf("arm64-v8a")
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

    dependenciesInfo {
        // no Google-encrypted dependency blob in the APK (cleaner for F-Droid later)
        includeInApk = false
        includeInBundle = false
    }
}

chaquopy {
    defaultConfig {
        version = "3.12"
        pip {
            install("soco>=0.30")
            install("requests>=2.28")
        }
    }
    sourceSets {
        getByName("main") {
            srcDir("build/vdpy")
        }
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.16.0")
    implementation("androidx.appcompat:appcompat:1.7.1")
}
