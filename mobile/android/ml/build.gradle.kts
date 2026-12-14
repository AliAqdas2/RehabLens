plugins {
    id("com.android.library")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.rehablens.ml"
    compileSdk = 35
    defaultConfig {
        minSdk = 26
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_21
        targetCompatibility = JavaVersion.VERSION_21
    }
    kotlinOptions {
        jvmTarget = "21"
    }
}

dependencies {
    implementation(project(":core"))
    // 0.10.32 / LiteRT 1.4.0: 16 KB-aligned native libraries (Android 15+ 16 KB page devices).
    // MediaPipe must match the version the bundle was trained with (feature_spec.json).
    implementation("com.google.mediapipe:tasks-vision:0.10.32")
    implementation("com.google.ai.edge.litert:litert:1.4.0")
}
