package com.rehablens.app.live

import android.content.Context
import android.graphics.Matrix
import android.graphics.Bitmap
import android.graphics.Color
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.core.resolutionselector.AspectRatioStrategy
import androidx.camera.core.resolutionselector.ResolutionSelector
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.core.content.ContextCompat
import androidx.lifecycle.LifecycleOwner
import com.rehablens.core.live.FrameSize
import com.rehablens.core.live.Landmark
import com.rehablens.core.live.PoseFrame
import com.rehablens.core.live.PoseSource
import com.rehablens.ml.PoseEngine
import java.util.concurrent.Executors

/**
 * Live poses from CameraX and MediaPipe, all on this phone. Call from the main thread.
 *
 * Create one per camera. [surface] shows the preview; pass null to analyse without showing a picture.
 */
class CameraPoseSource(
    private val context: Context,
    private val owner: LifecycleOwner,
    private val front: Boolean,
    private val surface: Preview.SurfaceProvider?,
) : PoseSource {
    /** PreviewView mirrors the front camera by itself. Analysis frames are never mirrored. */
    override val mirrored: Boolean get() = front

    private val executor = Executors.newSingleThreadExecutor { r -> Thread(r, "rehablens-live-pose") }
    private var provider: ProcessCameraProvider? = null
    private var useCases: List<androidx.camera.core.UseCase> = emptyList()

    @Volatile
    private var active = true

    @Volatile
    private var closed = false

    // Touched only on the executor.
    private var engine: PoseEngine? = null
    private var lastT = -1L
    private var lumaCountdown = 0
    private var luma: Double? = null

    override fun start(onFrame: (PoseFrame) -> Unit, onError: (Throwable) -> Unit) {
        val future = ProcessCameraProvider.getInstance(context)
        future.addListener({
            if (closed) return@addListener
            try {
                bind(future.get(), onFrame, onError)
            } catch (e: Exception) {
                onError(e)
            }
        }, ContextCompat.getMainExecutor(context))
    }

    private fun bind(p: ProcessCameraProvider, onFrame: (PoseFrame) -> Unit, onError: (Throwable) -> Unit) {
        // Preview and analysis share one aspect ratio, so both cover the same field of view.
        val ratio = ResolutionSelector.Builder()
            .setAspectRatioStrategy(AspectRatioStrategy.RATIO_4_3_FALLBACK_AUTO_STRATEGY)
            .build()
        val analysis = ImageAnalysis.Builder()
            .setResolutionSelector(ratio)
            .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST) // drop frames, never queue
            .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
            .build()
        analysis.setAnalyzer(executor) { image ->
            try {
                image.use { analyze(it) }?.let(onFrame)
            } catch (e: Exception) {
                active = false
                onError(e)
            }
        }
        val preview = surface?.let { s ->
            Preview.Builder().setResolutionSelector(ratio).build().also { it.surfaceProvider = s }
        }
        useCases = listOfNotNull(preview, analysis)
        provider = p
        val camera = if (front) CameraSelector.DEFAULT_FRONT_CAMERA else CameraSelector.DEFAULT_BACK_CAMERA
        p.bindToLifecycle(owner, camera, *useCases.toTypedArray())
    }

    private fun analyze(image: ImageProxy): PoseFrame? {
        if (closed || !active) return null
        val t = image.imageInfo.timestamp / 1_000_000
        if (t - lastT < MIN_FRAME_MS) return null // cap at about 30 fps
        lastT = t
        val bitmap = image.toUprightBitmap()
        val detector = engine ?: PoseEngine(context).also { engine = it }
        val found = detector.detect(bitmap, t)
        if (lumaCountdown-- <= 0) {
            luma = meanLuma(bitmap)
            lumaCountdown = LUMA_EVERY
        }
        return PoseFrame(
            t = t,
            landmarks = found.imagePoints.mapIndexed { i, (x, y) ->
                Landmark(x.toDouble(), y.toDouble(), visibility = found.sample.vis[i])
            },
            frameSize = FrameSize(bitmap.width, bitmap.height), // already upright
            world = if (found.sample.detected) found.sample.world.map { it.toList() } else null,
            luma = luma,
        )
    }

    override fun setActive(active: Boolean) {
        this.active = active
    }

    override fun close() {
        if (closed) return
        closed = true
        provider?.unbind(*useCases.toTypedArray())
        executor.execute { engine?.close() }
        executor.shutdown()
    }

    private companion object {
        const val MIN_FRAME_MS = 28L
        const val LUMA_EVERY = 10
    }
}

/** Mean brightness, 0-255, from a 16x16 grid of pixels. */
private fun meanLuma(bitmap: Bitmap): Double {
    var sum = 0.0
    for (i in 0 until 16) for (j in 0 until 16) {
        val c = bitmap.getPixel((i * 2 + 1) * bitmap.width / 32, (j * 2 + 1) * bitmap.height / 32)
        sum += 0.299 * Color.red(c) + 0.587 * Color.green(c) + 0.114 * Color.blue(c)
    }
    return sum / 256
}

internal fun ImageProxy.toUprightBitmap(): Bitmap {
    val plane = planes[0]
    val buffer = plane.buffer
    buffer.rewind()
    val pixelStride = plane.pixelStride
    val rowStride = plane.rowStride
    val rowPadding = rowStride - pixelStride * width
    val raw = Bitmap.createBitmap(width + rowPadding / pixelStride, height, Bitmap.Config.ARGB_8888)
    raw.copyPixelsFromBuffer(buffer)
    val cropped = if (raw.width == width) raw else Bitmap.createBitmap(raw, 0, 0, width, height)
    val rotation = imageInfo.rotationDegrees
    if (rotation == 0) return cropped
    val m = Matrix()
    m.postRotate(rotation.toFloat())
    return Bitmap.createBitmap(cropped, 0, 0, cropped.width, cropped.height, m, true)
}
