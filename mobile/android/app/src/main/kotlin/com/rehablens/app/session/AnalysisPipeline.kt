package com.rehablens.app.session

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Matrix
import android.hardware.SensorManager
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import com.rehablens.app.sensors.TiltMonitor
import com.rehablens.core.Contract
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.session.SessionLogic
import com.rehablens.core.session.UiSnapshot
import com.rehablens.ml.OnDeviceModels
import com.rehablens.ml.PoseEngine
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean

class AnalysisPipeline(
    context: Context,
    bundle: MvpBundle,
    experimentalTips: Boolean,
) : ImageAnalysis.Analyzer, AutoCloseable {
    val ui: StateFlow<UiSnapshot?> get() = _ui
    private val _ui = MutableStateFlow<UiSnapshot?>(null)
    val lastLandmarks = MutableStateFlow<List<Pair<Float, Float>>>(emptyList())
    /** Upright analysis frame size (width, height); the preview box uses the same aspect ratio. */
    val frameSize = MutableStateFlow(3 to 4)

    private val executor: ExecutorService = Executors.newSingleThreadExecutor { r ->
        Thread(r, "rehablens-analysis").apply { priority = Thread.NORM_PRIORITY }
    }
    private val pose = PoseEngine(context)
    private val models = OnDeviceModels(context)
    private val session = SessionLogic(bundle, models, experimentalTips)
    private val running = AtomicBoolean(true)
    private var lastSampleMs = 0L
    private var lastTs = -1L
    private var frames = 0
    private var fpsWindowStart = 0L
    private val tilt = TiltMonitor(
        context.getSystemService(Context.SENSOR_SERVICE) as SensorManager,
    ) { deg, over ->
        session.tiltDeg = deg
        session.tiltOverThreshold = over
    }

    val analysisExecutor get() = executor

    fun start() {
        tilt.start()
        fpsWindowStart = System.nanoTime()
    }

    override fun analyze(image: ImageProxy) {
        if (!running.get()) {
            image.close()
            return
        }
        val t0 = System.nanoTime()
        try {
            val bitmap = image.toUprightBitmap()
            if (frameSize.value != bitmap.width to bitmap.height) frameSize.value = bitmap.width to bitmap.height
            var ts = image.imageInfo.timestamp / 1_000_000L
            if (ts <= lastTs) ts = lastTs + 1
            lastTs = ts
            val detection = pose.detect(bitmap, ts)
            val nowMs = System.currentTimeMillis()
            if (nowMs - lastSampleMs >= (1000.0 / Contract.TIME_BASE_HZ).toLong()) {
                lastSampleMs = nowMs
                val snap = session.step(nowMs / 1000.0, detection.sample)
                _ui.value = snap
            }
            lastLandmarks.value = detection.imagePoints
            frames++
            val elapsed = (System.nanoTime() - fpsWindowStart) / 1e9
            if (elapsed >= 1.0) {
                session.lastFps = frames / elapsed
                frames = 0
                fpsWindowStart = System.nanoTime()
            }
            session.lastPoseMs = (System.nanoTime() - t0) / 1e6
        } finally {
            image.close()
        }
    }

    override fun close() {
        running.set(false)
        tilt.stop()
        pose.close()
        models.close()
        executor.shutdown()
    }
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
