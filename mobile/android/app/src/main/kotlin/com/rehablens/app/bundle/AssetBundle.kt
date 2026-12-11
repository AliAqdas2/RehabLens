package com.rehablens.app.bundle

import android.content.Context
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.bundle.loadMvpBundle
import java.io.File

fun installBundleFromAssets(context: Context): MvpBundle {
    val dir = File(context.filesDir, "final_mp_v1")
    dir.mkdirs()
    val names = listOf(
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
    for (name in names) {
        val out = File(dir, name)
        if (out.exists() && out.length() > 0) continue
        context.assets.open("final_mp_v1/$name").use { input ->
            out.outputStream().use { input.copyTo(it) }
        }
    }
    return loadMvpBundle(dir)
}
