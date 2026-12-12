package com.rehablens.ml

import android.content.Context
import android.graphics.Bitmap
import com.google.mediapipe.framework.image.BitmapImageBuilder
import com.google.mediapipe.tasks.core.BaseOptions
import com.google.mediapipe.tasks.core.Delegate
import com.google.mediapipe.tasks.vision.core.RunningMode
import com.google.mediapipe.tasks.vision.poselandmarker.PoseLandmarker
import com.rehablens.core.session.PoseSample

class PoseEngine(
    context: Context,
    assetPath: String = "final_mp_v1/pose_landmarker_full.task",
) : AutoCloseable {
    private val landmarker: PoseLandmarker = PoseLandmarker.createFromOptions(
        context,
        PoseLandmarker.PoseLandmarkerOptions.builder()
            .setBaseOptions(
                BaseOptions.builder()
                    .setModelAssetPath(assetPath)
                    .setDelegate(Delegate.CPU)
                    .build(),
            )
            .setRunningMode(RunningMode.VIDEO)
            .setNumPoses(1)
            .setMinPoseDetectionConfidence(0.5f)
            .setMinPosePresenceConfidence(0.5f)
            .setMinTrackingConfidence(0.5f)
            .setOutputSegmentationMasks(false)
            .build(),
    )

    data class Detection(
        val sample: PoseSample,
        val imagePoints: List<Pair<Float, Float>>,
    )

    fun detect(bitmap: Bitmap, timestampMs: Long): Detection {
        val mpImage = BitmapImageBuilder(bitmap).build()
        val result = landmarker.detectForVideo(mpImage, timestampMs)
        val pose = result.landmarks().firstOrNull()
        val worldLm = result.worldLandmarks().firstOrNull()
        if (pose == null || worldLm == null) {
            return Detection(PoseSample(Array(33) { DoubleArray(3) }, DoubleArray(33), false), emptyList())
        }
        val world = Array(33) { i ->
            val p = worldLm[i]
            doubleArrayOf(p.x().toDouble(), p.y().toDouble(), p.z().toDouble())
        }
        val vis = DoubleArray(33) { i -> pose[i].visibility().orElse(0f).toDouble() }
        val points = pose.map { it.x() to it.y() }
        return Detection(PoseSample(world, vis, true), points)
    }

    override fun close() {
        landmarker.close()
    }
}
