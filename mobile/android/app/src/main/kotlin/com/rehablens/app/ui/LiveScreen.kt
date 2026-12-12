package com.rehablens.app.ui

import android.view.ViewGroup
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import com.google.common.util.concurrent.ListenableFuture
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.rehablens.app.R
import com.rehablens.app.session.AnalysisPipeline
import com.rehablens.core.session.UiSnapshot
import kotlin.math.roundToInt

@Composable
fun LiveScreen(pipeline: AnalysisPipeline, frontCamera: Boolean, debug: Boolean, onFront: (Boolean) -> Unit, onDebug: (Boolean) -> Unit, onInfo: () -> Unit) {
    val snap by pipeline.ui.collectAsStateWithLifecycle()
    val landmarks by pipeline.lastLandmarks.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val owner = LocalLifecycleOwner.current
    var showSettings by remember { mutableStateOf(false) }

    Box(Modifier.fillMaxSize().background(Color(0xFF0B1220))) {
        CameraPreview(pipeline, frontCamera)
        SkeletonOverlay(landmarks, frontCamera)
        Column(
            Modifier
                .align(Alignment.TopStart)
                .padding(16.dp)
                .background(Color(0xCC0B1220), RoundedCornerShape(12.dp))
                .padding(12.dp),
        ) {
            StatusCard(snap)
        }
        if (snap?.tiltWarning == true) {
            Text(
                stringResource(R.string.level_phone),
                color = Color(0xFFFFC857),
                modifier = Modifier
                    .align(Alignment.Center)
                    .background(Color(0xCC000000), RoundedCornerShape(8.dp))
                    .padding(12.dp),
            )
        }
        snap?.cue?.let {
            Text(
                it,
                color = Color.White,
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .padding(24.dp)
                    .background(Color(0xCC1B5E7A), RoundedCornerShape(8.dp))
                    .padding(12.dp),
            )
        }
        Row(
            Modifier
                .align(Alignment.TopEnd)
                .padding(12.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            TextButton(onClick = { showSettings = !showSettings }) { Text(stringResource(R.string.settings), color = Color.White) }
            TextButton(onClick = onInfo) { Text("Info", color = Color.White) }
        }
        if (debug && snap != null) {
            Text(
                "fps ${"%.1f".format(snap!!.debugFps)}  pose ${"%.0f".format(snap!!.debugPoseMs)}ms  p ${"%.2f".format(snap!!.debugTopProb)}  tilt ${"%.0f".format(snap!!.debugTiltDeg)}°",
                color = Color(0xFF9BE7FF),
                modifier = Modifier.align(Alignment.BottomStart).padding(12.dp),
            )
        }
        if (showSettings) {
            Column(
                Modifier
                    .align(Alignment.CenterEnd)
                    .padding(16.dp)
                    .background(Color(0xEE1A2332), RoundedCornerShape(12.dp))
                    .padding(16.dp),
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(stringResource(R.string.front_camera), color = Color.White, modifier = Modifier.weight(1f))
                    Switch(checked = frontCamera, onCheckedChange = onFront)
                }
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(stringResource(R.string.debug_overlay), color = Color.White, modifier = Modifier.weight(1f))
                    Switch(checked = debug, onCheckedChange = onDebug)
                }
            }
        }
    }
}

@Composable
private fun StatusCard(snap: UiSnapshot?) {
    val title = when {
        snap == null || snap.detecting -> stringResource(R.string.detecting)
        snap.notSure || snap.exerciseId == null -> stringResource(R.string.not_sure)
        else -> "${snap.exerciseId}  ${snap.exerciseName.orEmpty()}"
    }
    Text(title, color = Color.White, style = MaterialTheme.typography.titleMedium)
    if (snap?.exerciseId != null) {
        Text("${snap.side.orEmpty()} · ${snap.posture.orEmpty()}", color = Color(0xFFB8C4D6))
    }
    if (snap?.angleQ50 != null && snap.tiltWarning.not()) {
        val lo = snap.angleQ05!!.roundToInt()
        val hi = snap.angleQ95!!.roundToInt()
        val mid = snap.angleQ50!!.roundToInt()
        Text("${snap.angleLabel} ${mid}° ($lo–$hi°)", color = Color(0xFF7DFFB3))
    }
    Text(
        "${stringResource(R.string.reps_label)} ${snap?.reps ?: 0}  ·  ${snap?.counterStatus ?: stringResource(R.string.experimental)}",
        color = Color(0xFFB8C4D6),
    )
}

@Composable
private fun CameraPreview(pipeline: AnalysisPipeline, frontCamera: Boolean) {
    val context = LocalContext.current
    val owner = LocalLifecycleOwner.current
    AndroidView(
        modifier = Modifier.fillMaxSize(),
        factory = { ctx ->
            PreviewView(ctx).apply {
                layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
                implementationMode = PreviewView.ImplementationMode.COMPATIBLE
                scaleType = PreviewView.ScaleType.FILL_CENTER
            }
        },
        update = { previewView ->
            val providerFuture: ListenableFuture<ProcessCameraProvider> =
                ProcessCameraProvider.getInstance(context)
            providerFuture.addListener(
                {
                    val provider = providerFuture.get()
                    val previewUseCase = Preview.Builder().build().also { useCase ->
                        useCase.surfaceProvider = previewView.surfaceProvider
                    }
                    val analysis = ImageAnalysis.Builder()
                        .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                        .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                        .build()
                    analysis.setAnalyzer(pipeline.analysisExecutor, pipeline)
                    val selector = if (frontCamera) CameraSelector.DEFAULT_FRONT_CAMERA else CameraSelector.DEFAULT_BACK_CAMERA
                    provider.unbindAll()
                    provider.bindToLifecycle(owner, selector, previewUseCase, analysis)
                    previewView.scaleX = if (frontCamera) -1f else 1f
                },
                ContextCompat.getMainExecutor(context),
            )
        },
    )
}

@Composable
private fun SkeletonOverlay(points: List<Pair<Float, Float>>, mirrored: Boolean) {
    val pairs = listOf(
        11 to 12, 11 to 13, 13 to 15, 12 to 14, 14 to 16,
        11 to 23, 12 to 24, 23 to 24, 23 to 25, 25 to 27, 24 to 26, 26 to 28,
    )
    Canvas(Modifier.fillMaxSize()) {
        if (points.size < 29) return@Canvas
        fun pt(i: Int): Offset {
            val x = if (mirrored) 1f - points[i].first else points[i].first
            return Offset(x * size.width, points[i].second * size.height)
        }
        for ((a, b) in pairs) {
            if (a < points.size && b < points.size) {
                drawLine(Color(0xFF7DFFB3), pt(a), pt(b), strokeWidth = 4f)
            }
        }
        for (i in listOf(0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28)) {
            if (i < points.size) drawCircle(Color.White, 6f, pt(i))
        }
    }
}
