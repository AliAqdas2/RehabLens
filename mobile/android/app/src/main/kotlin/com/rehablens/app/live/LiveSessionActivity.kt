package com.rehablens.app.live

import android.Manifest
import android.app.Application
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.hardware.SensorManager
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import android.view.HapticFeedbackConstants
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.view.PreviewView
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.toggleable
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LifecycleEventEffect
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.lifecycle.viewmodel.initializer
import androidx.lifecycle.viewmodel.viewModelFactory
import com.rehablens.app.R
import com.rehablens.app.RehabLensApp
import com.rehablens.app.data.AppContainer
import com.rehablens.app.design.AppDialog
import com.rehablens.app.design.LiveColors
import com.rehablens.app.design.LiveType
import com.rehablens.app.design.PrimaryButton
import com.rehablens.app.design.RehabTheme
import com.rehablens.app.sensors.TiltMonitor
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.live.PoseRecording
import com.rehablens.core.live.ReplayPoseSource
import com.rehablens.core.live.ScriptedModels
import com.rehablens.core.live.SessionPlan
import com.rehablens.core.live.SessionResult
import com.rehablens.core.live.SessionStatus
import com.rehablens.core.live.parseRecording
import com.rehablens.core.program.sessionPlan
import com.rehablens.ml.OnDeviceModels
import java.time.LocalDate
import java.util.Locale
import kotlin.math.roundToInt
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.withContext

class LiveSessionActivity : ComponentActivity() {
    private var hasCamera by mutableStateOf(false)
    private var askedForCamera by mutableStateOf(false)
    private val askCamera = registerForActivityResult(ActivityResultContracts.RequestPermission()) {
        hasCamera = it
        askedForCamera = true
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(
            SystemBarStyle.dark(android.graphics.Color.TRANSPARENT),
            SystemBarStyle.dark(android.graphics.Color.TRANSPARENT),
        )
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        val recordingName = intent.getStringExtra(EXTRA_RECORDING)
        val selected = intent.getStringExtra(EXTRA_EXERCISE)
        if (recordingName == null && !cameraGranted()) askCamera.launch(Manifest.permission.CAMERA)

        setContent {
            RehabTheme(live = true) {
                val loaded by produceState<Result<Loaded>?>(null) {
                    value = withContext(Dispatchers.IO) {
                        runCatching {
                            val container = (application as RehabLensApp).container
                            val bundle = container.bundle()
                            val recording = recordingName?.let { name ->
                                parseRecording(assets.open(name).bufferedReader().use { it.readText() })
                            }
                            Loaded(
                                bundle,
                                container.todaysPlan(bundle, selected ?: recording?.let { bundle.catalog.getValue(it.exerciseId).name }),
                                recording,
                            )
                        }
                    }
                }
                val settings = remember { SessionSettings(this) }
                val session = loaded?.getOrNull()
                val failure = loaded?.exceptionOrNull()
                when {
                    failure != null -> MessagePane(
                        stringResource(R.string.session_error), failure.message ?: failure.toString(),
                        stringResource(R.string.close), ::finish,
                    )
                    session == null -> Box(Modifier.fillMaxSize().background(LiveColors.bg))
                    !session.plan.hasWork -> MessagePane(
                        stringResource(R.string.today_title_none), stringResource(R.string.today_none_text),
                        stringResource(R.string.close), ::finish,
                    )
                    session.recording != null || hasCamera ->
                        Session(session.bundle, session.plan, session.recording, settings, onClose = ::finish)
                    askedForCamera -> MessagePane(
                        stringResource(R.string.session_camera_title), stringResource(R.string.session_camera_text),
                        stringResource(R.string.session_open_settings),
                    ) {
                        startActivity(
                            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", packageName, null)),
                        )
                    }
                    else -> Box(Modifier.fillMaxSize().background(LiveColors.bg)) // system dialog is open
                }
            }
        }
    }

    override fun onResume() {
        super.onResume()
        hasCamera = cameraGranted() // may have changed in system settings
    }

    private fun cameraGranted() =
        ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED

    /** What is left of today's plan, or only the [selected] exercise. */
    private suspend fun AppContainer.todaysPlan(bundle: MvpBundle, selected: String?): SessionPlan {
        refreshStarterPlan()
        val today = LocalDate.now()
        return sessionPlan(today, program.plan.first(), sessions.sessions(today, today).first(), bundle.catalog, selected)
    }

    private class Loaded(val bundle: MvpBundle, val plan: SessionPlan, val recording: PoseRecording?)

    companion object {
        /** Name of the only exercise to do. Without it, the session goes through today's plan. */
        const val EXTRA_EXERCISE = "exercise"

        /** Asset name of a synthetic recording. Only debug builds contain any. */
        const val EXTRA_RECORDING = "recording"
    }
}

@Composable
private fun Session(
    bundle: MvpBundle,
    plan: SessionPlan,
    recording: PoseRecording?,
    settings: SessionSettings,
    onClose: () -> Unit,
) {
    val context = LocalContext.current
    val view = LocalView.current
    val owner = LocalLifecycleOwner.current
    val vm = viewModel<LiveSessionViewModel>(
        factory = viewModelFactory {
            initializer {
                val app = context.applicationContext as Application
                // The trained models can't be judged on a synthetic body, so replays use a script instead.
                val models = if (recording != null) ScriptedModels(recording.exerciseId) else OnDeviceModels(app)
                LiveSessionViewModel(app, bundle, models, plan)
            }
        },
    )
    val state by vm.state.collectAsStateWithLifecycle()
    val overlay = vm.overlay.collectAsStateWithLifecycle()
    val debugLine by vm.debugLine.collectAsStateWithLifecycle()
    val result by vm.result.collectAsStateWithLifecycle()
    val error by vm.error.collectAsStateWithLifecycle()

    var front by remember { mutableStateOf(settings.frontCamera) }
    var voice by remember { mutableStateOf(settings.voiceCues) }
    var noticeSeen by remember { mutableStateOf(settings.noticeSeen) }
    var showSettings by rememberSaveable { mutableStateOf(false) }
    var confirmEnd by rememberSaveable { mutableStateOf(false) }
    var resumeOnCancel by rememberSaveable { mutableStateOf(false) }

    result?.let {
        SummaryPane(it, bundle.cueText, error, onClose)
        return
    }
    error?.let {
        MessagePane(stringResource(R.string.session_error), it, stringResource(R.string.session_end), vm::end)
        return
    }

    val previewView = remember {
        PreviewView(context).apply {
            implementationMode = PreviewView.ImplementationMode.COMPATIBLE
            scaleType = PreviewView.ScaleType.FILL_CENTER // the crop uprightToView() assumes
        }
    }
    DisposableEffect(front, owner) {
        val source = if (recording != null) {
            ReplayPoseSource(recording)
        } else {
            CameraPoseSource(context.applicationContext, owner, front, previewView.surfaceProvider)
        }
        vm.attach(source)
        onDispose {
            vm.detach(source)
            source.close()
        }
    }
    if (recording == null) {
        DisposableEffect(Unit) {
            val sensors = context.getSystemService(Context.SENSOR_SERVICE) as SensorManager
            val tilt = TiltMonitor(sensors) { _, over -> vm.setTilted(over) }
            tilt.start()
            onDispose { tilt.stop() }
        }
    }
    LaunchedEffect(noticeSeen) { if (noticeSeen) vm.start() }
    LaunchedEffect(voice) { vm.voiceCues = voice }
    LaunchedEffect(state.cueSerial) {
        if (state.cueSerial > 0 && state.activeCue != null) {
            view.performHapticFeedback(HapticFeedbackConstants.CONTEXT_CLICK)
        }
    }
    LifecycleEventEffect(Lifecycle.Event.ON_STOP) { if (noticeSeen) vm.pause() }

    val askEnd = {
        resumeOnCancel = state.status != SessionStatus.PAUSED
        vm.pause()
        confirmEnd = true
    }
    BackHandler(onBack = askEnd)

    LiveSessionScreen(
        state = state,
        overlay = { overlay.value },
        guide = SkeletonGuideFigure,
        mirrored = recording == null && front,
        actions = SessionActions(
            onEnd = askEnd,
            onPause = vm::pause,
            onResume = vm::resume,
            onFinishRest = vm::finishRest,
            onSettings = { showSettings = true },
            onCountAnyway = vm::countAnyway,
            onSkip = vm::skipExercise,
        ),
        debugLine = debugLine,
        camera = if (recording != null) null else { m -> AndroidView(factory = { previewView }, modifier = m) },
    )

    if (!noticeSeen) {
        val accept = {
            settings.noticeSeen = true
            noticeSeen = true
        }
        AppDialog(
            stringResource(R.string.session_notice_title), stringResource(R.string.session_notice),
            stringResource(R.string.session_notice_ok), accept,
        )
    }
    if (confirmEnd) {
        val cancel = {
            confirmEnd = false
            if (resumeOnCancel) vm.resume()
        }
        AppDialog(
            stringResource(R.string.session_end_title), stringResource(R.string.session_end_text),
            stringResource(R.string.session_end), { confirmEnd = false; vm.end() },
            stringResource(R.string.session_keep_going), cancel,
        )
    }
    if (showSettings) {
        SettingsSheet(
            voice = voice,
            onVoice = { voice = it; settings.voiceCues = it },
            front = front.takeIf { recording == null },
            onFront = { front = it; settings.frontCamera = it },
            onDismiss = { showSettings = false },
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SettingsSheet(
    voice: Boolean,
    onVoice: (Boolean) -> Unit,
    front: Boolean?,
    onFront: (Boolean) -> Unit,
    onDismiss: () -> Unit,
) {
    ModalBottomSheet(onDismissRequest = onDismiss) {
        Column(Modifier.padding(start = 24.dp, end = 24.dp, bottom = 24.dp)) {
            Text(stringResource(R.string.settings), style = LiveType.cue, modifier = Modifier.padding(bottom = 8.dp))
            SettingRow(stringResource(R.string.session_voice), voice, onVoice)
            if (front != null) SettingRow(stringResource(R.string.front_camera), front, onFront)
        }
    }
}

@Composable
private fun SettingRow(label: String, checked: Boolean, onChange: (Boolean) -> Unit) {
    Row(
        Modifier
            .fillMaxWidth()
            .heightIn(min = 56.dp)
            .toggleable(checked, role = Role.Switch, onValueChange = onChange),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(label, style = LiveType.rowTitle, modifier = Modifier.weight(1f))
        Switch(checked = checked, onCheckedChange = null)
    }
}

@Composable
internal fun MessagePane(title: String, text: String, button: String, onClick: () -> Unit) {
    Column(
        Modifier.fillMaxSize().background(LiveColors.bg).safeDrawingPadding().padding(24.dp),
        verticalArrangement = Arrangement.Center,
    ) {
        Text(title, style = LiveType.screenTitle)
        Text(text, style = LiveType.rowTitle.copy(color = LiveColors.textSecondary), modifier = Modifier.padding(vertical = 16.dp))
        PrimaryButton(button, onClick)
    }
}

/** Stand-in for the Session Summary screen, which is a separate task. */
@Composable
internal fun SummaryPane(result: SessionResult, cueText: Map<String, String>, error: String?, onClose: () -> Unit) {
    Column(Modifier.fillMaxSize().background(LiveColors.bg).safeDrawingPadding().padding(24.dp)) {
        Column(Modifier.weight(1f).verticalScroll(rememberScrollState())) {
            Text(
                stringResource(if (result.completed) R.string.session_summary else R.string.session_summary_early),
                style = LiveType.screenTitle,
            )
            error?.let { Text(it, style = LiveType.rowTitle, modifier = Modifier.padding(top = 12.dp)) }
            if (result.sets.isEmpty()) {
                Text(stringResource(R.string.session_summary_empty), style = LiveType.rowTitle, modifier = Modifier.padding(top = 24.dp))
            }
            for (set in result.sets) {
                val side = stringResource(if (set.side == "left") R.string.session_left else R.string.session_right)
                val place = set.targetReps?.let { stringResource(R.string.session_summary_set, set.setIndex + 1) }
                Text(
                    listOfNotNull(place, "${set.exerciseName}, $side").joinToString(" · "),
                    style = LiveType.cue, modifier = Modifier.padding(top = 24.dp),
                )
                val lines = listOfNotNull(
                    set.targetReps.let { target ->
                        if (target == null) {
                            stringResource(R.string.session_summary_count, set.reps.size, set.counterStatus)
                        } else {
                            stringResource(R.string.session_summary_count_of, set.reps.size, target, set.counterStatus)
                        }
                    },
                    set.incompleteReps.takeIf { it > 0 }?.let {
                        pluralStringResource(R.plurals.session_summary_incomplete, it, it)
                    },
                    set.reps.takeIf { it.isNotEmpty() }?.let { reps ->
                        stringResource(
                            R.string.session_summary_time,
                            reps.joinToString(", ") { String.format(Locale.US, "%.1f", it.durationS) },
                        )
                    },
                    set.reps.mapNotNull { it.rangeDeg }.takeIf { it.isNotEmpty() }?.let { r ->
                        stringResource(R.string.session_summary_range, r.joinToString(", ") { "${it.roundToInt()}°" })
                    },
                ) + set.cues.map { (id, n) -> stringResource(R.string.session_summary_flag, cueText[id] ?: id, n) }
                for (line in lines) Text(line, style = LiveType.secondary)
            }
        }
        PrimaryButton(stringResource(R.string.close), onClose)
    }
}
