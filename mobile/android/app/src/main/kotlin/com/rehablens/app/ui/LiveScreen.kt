package com.rehablens.app.ui

import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.Preview
import androidx.camera.core.resolutionselector.AspectRatioStrategy
import androidx.camera.core.resolutionselector.ResolutionSelector
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.platform.LocalContext
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.rehablens.app.R
import com.rehablens.app.sensors.TILT_LIMIT_DEG
import com.rehablens.app.session.AnalysisPipeline
import com.rehablens.core.session.UiSnapshot
import kotlin.math.roundToInt

private val Bg = Color(0xFF0B1220)
private val Card = Color(0xFF151F31)
private val CardBorder = Color(0xFF24314A)
private val Muted = Color(0xFF93A3BC)
private val Accent = Color(0xFF7DFFB3)
private val Warn = Color(0xFFFFC857)
private val CueBg = Color(0xFF1B4E66)

@Composable
fun LiveScreen(
    pipeline: AnalysisPipeline,
    frontCamera: Boolean,
    debug: Boolean,
    onFront: (Boolean) -> Unit,
    onDebug: (Boolean) -> Unit,
    onInfo: () -> Unit,
    onSession: () -> Unit,
) {
    val snap by pipeline.ui.collectAsStateWithLifecycle()
    val landmarks by pipeline.lastLandmarks.collectAsStateWithLifecycle()
    val frame by pipeline.frameSize.collectAsStateWithLifecycle()
    var showSettings by remember { mutableStateOf(false) }
    val tiltDeg = snap?.debugTiltDeg ?: 0.0
    val tilted = snap?.tiltWarning == true

    Column(
        Modifier
            .fillMaxSize()
            .background(Bg)
            .statusBarsPadding()
            .navigationBarsPadding(),
    ) {
        TopBar(onFlip = { onFront(!frontCamera) }, onSettings = { showSettings = true }, onInfo = onInfo)

        // Camera card: same aspect ratio as the analysis frame, so the skeleton lines up exactly.
        Box(
            Modifier
                .padding(horizontal = 12.dp)
                .fillMaxWidth()
                .weight(1f, fill = false)
                .aspectRatio(frame.first.toFloat() / frame.second.toFloat(), matchHeightConstraintsFirst = true)
                .align(Alignment.CenterHorizontally)
                .clip(RoundedCornerShape(16.dp))
                .border(1.dp, CardBorder, RoundedCornerShape(16.dp)),
        ) {
            CameraPreview(pipeline, frontCamera, Modifier.fillMaxSize())
            SkeletonOverlay(landmarks, mirrored = frontCamera, dim = tilted)
            TiltChip(tiltDeg, tilted, Modifier.align(Alignment.TopStart).padding(10.dp))
            if (debug && snap != null) {
                Text(
                    "fps ${"%.1f".format(snap!!.debugFps)} · pose ${"%.0f".format(snap!!.debugPoseMs)} ms · p ${"%.2f".format(snap!!.debugTopProb)}",
                    color = Color(0xFF9BE7FF),
                    fontSize = 11.sp,
                    modifier = Modifier
                        .align(Alignment.BottomStart)
                        .padding(8.dp)
                        .background(Color(0xAA000000), RoundedCornerShape(6.dp))
                        .padding(horizontal = 6.dp, vertical = 2.dp),
                )
            }
            if (landmarks.isEmpty() && snap != null) {
                Text(
                    stringResource(R.string.step_back),
                    color = Color.White,
                    textAlign = TextAlign.Center,
                    modifier = Modifier
                        .align(Alignment.Center)
                        .padding(24.dp)
                        .background(Color(0xAA000000), RoundedCornerShape(10.dp))
                        .padding(12.dp),
                )
            }
        }

        Column(
            Modifier
                .fillMaxWidth()
                .padding(12.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Button(onClick = onSession, modifier = Modifier.fillMaxWidth()) {
                Text(stringResource(R.string.session_start))
            }
            ExerciseCard(snap)
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                AngleCard(snap, tilted, Modifier.weight(1.4f))
                RepsCard(snap, Modifier.weight(1f))
            }
            CueBanner(snap?.cue)
        }
    }

    if (showSettings) {
        AlertDialog(
            onDismissRequest = { showSettings = false },
            confirmButton = { TextButton(onClick = { showSettings = false }) { Text(stringResource(R.string.close)) } },
            title = { Text(stringResource(R.string.settings)) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    SettingRow(stringResource(R.string.front_camera), frontCamera, onFront)
                    SettingRow(stringResource(R.string.debug_overlay), debug, onDebug)
                }
            },
        )
    }
}

@Composable
private fun TopBar(onFlip: () -> Unit, onSettings: () -> Unit, onInfo: () -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .padding(horizontal = 12.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            stringResource(R.string.app_name),
            color = Color.White,
            fontWeight = FontWeight.SemiBold,
            fontSize = 20.sp,
            modifier = Modifier.weight(1f),
        )
        TextButton(onClick = onFlip) { Text(stringResource(R.string.flip_camera), color = Muted) }
        TextButton(onClick = onSettings) { Text(stringResource(R.string.settings), color = Muted) }
        TextButton(onClick = onInfo) { Text(stringResource(R.string.info), color = Muted) }
    }
}

@Composable
private fun TiltChip(tiltDeg: Double, tilted: Boolean, modifier: Modifier) {
    val color = if (tilted) Warn else Accent
    val label = if (tilted) stringResource(R.string.level_phone) else stringResource(R.string.level_ok)
    Row(
        modifier
            .background(Color(0xCC000000), RoundedCornerShape(50))
            .padding(horizontal = 10.dp, vertical = 5.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.size(8.dp).background(color, CircleShape))
        Spacer(Modifier.width(6.dp))
        Text("$label · ${tiltDeg.roundToInt()}° / ${TILT_LIMIT_DEG.roundToInt()}°", color = color, fontSize = 12.sp)
    }
}

@Composable
private fun CardBox(modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    Box(
        modifier
            .background(Card, RoundedCornerShape(14.dp))
            .border(1.dp, CardBorder, RoundedCornerShape(14.dp))
            .padding(14.dp),
    ) { content() }
}

@Composable
private fun ExerciseCard(snap: UiSnapshot?) {
    CardBox(Modifier.fillMaxWidth()) {
        when {
            snap == null || snap.detecting -> Row(verticalAlignment = Alignment.CenterVertically) {
                CircularProgressIndicator(Modifier.size(18.dp), color = Accent, strokeWidth = 2.dp, strokeCap = StrokeCap.Round)
                Spacer(Modifier.width(10.dp))
                Column {
                    Text(stringResource(R.string.detecting), color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
                    Text("Start the exercise; recognition takes a few seconds.", color = Muted, fontSize = 13.sp)
                }
            }
            snap.notSure || snap.exerciseId == null -> Column {
                Text(stringResource(R.string.not_sure), color = Warn, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
                Text("Keep your whole body in view and keep moving.", color = Muted, fontSize = 13.sp)
            }
            else -> Column {
                Text(snap.exerciseName.orEmpty(), color = Color.White, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
                Spacer(Modifier.height(6.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Chip("#${snap.exerciseId}")
                    snap.side?.let { Chip(it.replaceFirstChar(Char::uppercase)) }
                    snap.posture?.let { Chip(it.replaceFirstChar(Char::uppercase)) }
                }
            }
        }
    }
}

@Composable
private fun Chip(text: String) {
    Text(
        text,
        color = Color.White,
        fontSize = 12.sp,
        modifier = Modifier
            .background(Color(0xFF24314A), RoundedCornerShape(50))
            .padding(horizontal = 10.dp, vertical = 3.dp),
    )
}

@Composable
private fun AngleCard(snap: UiSnapshot?, tilted: Boolean, modifier: Modifier) {
    CardBox(modifier.height(112.dp)) {
        Column {
            Text(snap?.angleLabel ?: "Angle", color = Muted, fontSize = 13.sp)
            val q50 = snap?.angleQ50
            when {
                tilted && snap?.exerciseId != null -> Text(
                    stringResource(R.string.angle_hidden_tilt), color = Warn, fontSize = 14.sp,
                    modifier = Modifier.padding(top = 8.dp),
                )
                q50 != null -> {
                    Text("${q50.roundToInt()}°", color = Accent, fontSize = 40.sp, fontWeight = FontWeight.Bold)
                    Text(
                        "range ${snap.angleQ05!!.roundToInt()}–${snap.angleQ95!!.roundToInt()}°",
                        color = Muted, fontSize = 12.sp,
                    )
                }
                else -> Text("—", color = Muted, fontSize = 40.sp, fontWeight = FontWeight.Bold)
            }
        }
    }
}

@Composable
private fun RepsCard(snap: UiSnapshot?, modifier: Modifier) {
    CardBox(modifier.height(112.dp)) {
        Column {
            Text(stringResource(R.string.reps_label), color = Muted, fontSize = 13.sp)
            Text("${snap?.reps ?: 0}", color = Color.White, fontSize = 40.sp, fontWeight = FontWeight.Bold)
            Text(snap?.counterStatus ?: stringResource(R.string.experimental), color = Warn, fontSize = 11.sp, maxLines = 2)
        }
    }
}

@Composable
private fun CueBanner(cue: String?) {
    if (cue == null) return
    Text(
        cue,
        color = Color.White,
        fontSize = 15.sp,
        modifier = Modifier
            .fillMaxWidth()
            .background(CueBg, RoundedCornerShape(12.dp))
            .padding(14.dp),
    )
}

@Composable
private fun SettingRow(label: String, checked: Boolean, onChange: (Boolean) -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
        Text(label, modifier = Modifier.weight(1f))
        Switch(checked = checked, onCheckedChange = onChange)
    }
}

@Composable
private fun CameraPreview(pipeline: AnalysisPipeline, frontCamera: Boolean, modifier: Modifier) {
    val context = LocalContext.current
    val owner = LocalLifecycleOwner.current
    val previewView = remember {
        PreviewView(context).apply {
            implementationMode = PreviewView.ImplementationMode.COMPATIBLE
            // The box already has the frame's aspect ratio, so FILL shows the full analysed frame.
            scaleType = PreviewView.ScaleType.FILL_CENTER
        }
    }
    DisposableEffect(frontCamera, owner) {
        val future = ProcessCameraProvider.getInstance(context)
        var provider: ProcessCameraProvider? = null
        future.addListener(
            {
                val p = future.get()
                provider = p
                // Preview and analysis both 4:3, so what the user sees is what MediaPipe sees.
                val selector43 = ResolutionSelector.Builder()
                    .setAspectRatioStrategy(AspectRatioStrategy.RATIO_4_3_FALLBACK_AUTO_STRATEGY)
                    .build()
                val preview = Preview.Builder().setResolutionSelector(selector43).build().also {
                    it.surfaceProvider = previewView.surfaceProvider
                }
                val analysis = ImageAnalysis.Builder()
                    .setResolutionSelector(selector43)
                    .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                    .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                    .build()
                analysis.setAnalyzer(pipeline.analysisExecutor, pipeline)
                val camera = if (frontCamera) CameraSelector.DEFAULT_FRONT_CAMERA else CameraSelector.DEFAULT_BACK_CAMERA
                p.unbindAll()
                // PreviewView mirrors the front camera itself; analysis frames stay unmirrored.
                p.bindToLifecycle(owner, camera, preview, analysis)
            },
            ContextCompat.getMainExecutor(context),
        )
        onDispose { provider?.unbindAll() }
    }
    AndroidView(factory = { previewView }, modifier = modifier)
}

@Composable
private fun SkeletonOverlay(points: List<Pair<Float, Float>>, mirrored: Boolean, dim: Boolean) {
    val bones = listOf(
        11 to 12, 11 to 13, 13 to 15, 12 to 14, 14 to 16,
        11 to 23, 12 to 24, 23 to 24, 23 to 25, 25 to 27, 24 to 26, 26 to 28,
    )
    val line = if (dim) Warn.copy(alpha = 0.6f) else Accent
    Canvas(Modifier.fillMaxSize()) {
        if (points.size < 29) return@Canvas
        fun pt(i: Int): Offset {
            val x = if (mirrored) 1f - points[i].first else points[i].first
            return Offset(x * size.width, points[i].second * size.height)
        }
        for ((a, b) in bones) {
            drawLine(line, pt(a), pt(b), strokeWidth = 6f, cap = StrokeCap.Round)
        }
        for (i in listOf(0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28)) {
            drawCircle(Color.White, 7f, pt(i))
            drawCircle(line, 4f, pt(i))
        }
    }
}
