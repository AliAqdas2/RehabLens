package com.rehablens.app.bundle

import android.content.Context
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.bundle.loadMvpBundle
import java.io.File
import java.io.InputStream

private const val CHECKSUMS = "SHA256SUMS"

private val BUNDLE_FILES = listOf(
    "pose_landmarker_full.task",
    "recognizer.tflite",
    "angle.tflite",
    "feature_spec.json",
    "catalog_v1.json",
    "policy_mvp_v1.json",
    "cue_text_v1.json",
    "final_mp_v1.json",
    CHECKSUMS,
)

/** Copy the model bundle out of the APK if this build hasn't done so yet, then load it. Not on the main thread. */
fun installBundleFromAssets(context: Context): MvpBundle {
    val dir = File(context.filesDir, "final_mp_v1")
    val app = context.packageManager.getPackageInfo(context.packageName, 0)
    refreshCopies(dir, "${app.longVersionCode}/${app.lastUpdateTime}", BUNDLE_FILES) {
        context.assets.open("final_mp_v1/$it")
    }
    return loadMvpBundle(dir)
}

/**
 * Copies every file again when the build or the checksum file is not the one the copies came from. The
 * note about their origin is written last, so a copy that was cut off is repeated.
 */
internal fun refreshCopies(dir: File, build: String, names: List<String>, open: (String) -> InputStream) {
    val origin = File(dir, "copied_from")
    val wanted = build + "\n" + open(CHECKSUMS).bufferedReader().use { it.readText() }
    if (origin.isFile && origin.readText() == wanted && names.all { File(dir, it).isFile }) return
    dir.mkdirs()
    origin.delete()
    for (name in names) open(name).use { input -> File(dir, name).outputStream().use { input.copyTo(it) } }
    origin.writeText(wanted)
}
