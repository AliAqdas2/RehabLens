import java.security.MessageDigest

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.google.devtools.ksp")
    id("io.github.takahirom.roborazzi")
}

val bundleSrc = rootProject.projectDir.resolve("../../artifacts/final_mp_v1")
val bundleDst = layout.projectDirectory.dir("src/main/assets/final_mp_v1")

fun sha256(file: File): String {
    val digest = MessageDigest.getInstance("SHA-256")
    file.inputStream().use { input ->
        val buf = ByteArray(64 * 1024)
        while (true) {
            val n = input.read(buf)
            if (n <= 0) break
            digest.update(buf, 0, n)
        }
    }
    return digest.digest().joinToString("") { "%02x".format(it) }
}

val requiredBundleFiles = listOf(
    "pose_landmarker_full.task",
    "recognizer.tflite",
    "angle.tflite",
    "feature_spec.json",
    "catalog_v1.json",
    "policy_mvp_v1.json",
    "cue_text_v1.json",
    "final_mp_v1.json",
    "SHA256SUMS",
)

val syncFinalMpBundle by tasks.registering {
    group = "rehablens"
    description = "Copy artifacts/final_mp_v1 into app assets and verify SHA-256."
    inputs.dir(bundleSrc)
    outputs.dir(bundleDst)
    doLast {
        require(bundleSrc.isDirectory) {
            "Missing model bundle at ${bundleSrc.invariantSeparatorsPath}. Download artifacts/final_mp_v1 first."
        }
        val sumsFile = bundleSrc.resolve("SHA256SUMS")
        require(sumsFile.isFile) { "Missing SHA256SUMS in bundle" }
        val expected = sumsFile.readLines()
            .map { it.trim() }
            .filter { it.isNotEmpty() && !it.startsWith("#") }
            .associate { line ->
                val parts = line.split(Regex("\\s+"), limit = 2)
                require(parts.size == 2) { "Bad SHA256SUMS line: $line" }
                parts[1] to parts[0].lowercase()
            }
        bundleDst.asFile.deleteRecursively()
        bundleDst.asFile.mkdirs()
        for (name in requiredBundleFiles) {
            val src = bundleSrc.resolve(name)
            require(src.isFile) { "Missing bundle file: $name" }
            if (name != "SHA256SUMS") {
                val exp = expected[name] ?: error("SHA256SUMS has no entry for $name")
                val got = sha256(src)
                require(got == exp) { "SHA-256 mismatch for $name: expected $exp got $got" }
            }
            src.copyTo(bundleDst.file(name).asFile, overwrite = true)
        }
        val spec = bundleSrc.resolve("feature_spec.json").readText()
        require(spec.contains("\"contract\": \"mvp_tasks_v1\"")) {
            "feature_spec.json contract is not mvp_tasks_v1"
        }
    }
}

android {
    namespace = "com.rehablens.app"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.rehablens.app"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        ndk {
            // 64-bit only: arm64 phones and x86_64 emulators. All native libs here are 16 KB-aligned.
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
    }
    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
        }
        debug {
            applicationIdSuffix = ".debug"
            versionNameSuffix = "-debug"
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_21
        targetCompatibility = JavaVersion.VERSION_21
    }
    kotlinOptions {
        jvmTarget = "21"
    }
    buildFeatures {
        compose = true
    }
    // Synthetic replay recordings: debug builds and tests only.
    sourceSets.getByName("debug").assets.srcDir(rootProject.file("replay"))
    sourceSets.getByName("androidTest").assets.srcDir(bundleSrc.resolve("golden"))
    testOptions {
        unitTests {
            isIncludeAndroidResources = true
            all { it.systemProperty("robolectric.graphicsMode", "NATIVE") }
        }
    }
    packaging {
        resources.excludes += "/META-INF/{AL2.0,LGPL2.1}"
        // Keep .so files uncompressed so AGP page-aligns them (16 KB) and Android loads them in place.
        jniLibs.useLegacyPackaging = false
    }
}

ksp {
    arg("room.schemaLocation", "$projectDir/schemas")
    arg("room.generateKotlin", "true")
}

tasks.named("preBuild").configure {
    dependsOn(syncFinalMpBundle)
}

dependencies {
    implementation(project(":core"))
    implementation(project(":ml"))
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.7.3")
    implementation("androidx.room:room-runtime:2.7.2")
    implementation("androidx.room:room-ktx:2.7.2")
    ksp("androidx.room:room-compiler:2.7.2")
    val composeBom = platform("androidx.compose:compose-bom:2024.10.01")
    implementation(composeBom)
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.ui:ui-tooling-preview")
    debugImplementation("androidx.compose.ui:ui-tooling")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.8.7")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.8.7")
    implementation("androidx.navigation:navigation-compose:2.8.4")
    implementation("androidx.camera:camera-camera2:1.4.1")
    implementation("androidx.camera:camera-lifecycle:1.4.1")
    implementation("androidx.camera:camera-view:1.4.1")
    implementation("androidx.camera:camera-core:1.4.1")
    implementation("com.google.guava:guava:33.3.1-android")
    implementation("androidx.concurrent:concurrent-futures:1.2.0")
    androidTestImplementation("androidx.test:runner:1.6.2")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.jetbrains.kotlinx:kotlinx-coroutines-test:1.7.3")
    testImplementation("org.robolectric:robolectric:4.14.1")
    testImplementation("androidx.test.ext:junit:1.2.1")
    testImplementation(composeBom)
    testImplementation("androidx.compose.ui:ui-test-junit4")
    debugImplementation("androidx.compose.ui:ui-test-manifest")
    testImplementation("io.github.takahirom.roborazzi:roborazzi:1.32.2")
    testImplementation("io.github.takahirom.roborazzi:roborazzi-compose:1.32.2")
}

roborazzi {
    outputDir.set(file("src/test/snapshots"))
}
