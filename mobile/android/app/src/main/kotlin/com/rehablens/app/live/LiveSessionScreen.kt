package com.rehablens.app.live

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.coerceAtLeast
import androidx.compose.ui.unit.dp
import com.rehablens.app.R
import com.rehablens.core.live.OverlayFrame
import com.rehablens.core.live.SessionState
import com.rehablens.core.live.SessionStatus
import kotlin.math.roundToInt

class SessionActions(
    /** Close, End session and system back: all ask first. */
    val onEnd: () -> Unit = {},
    val onPause: () -> Unit = {},
    val onResume: () -> Unit = {},
    val onFinishRest: () -> Unit = {},
    val onSettings: () -> Unit = {},
)

/**
 * The live session screen. Holds no state of its own.
 *
 * [camera] fills the whole screen under the overlay. Pass null for "skeleton only": the overlay is
 * then drawn on the plain background.
 */
@Composable
fun LiveSessionScreen(
    state: SessionState,
    overlay: () -> OverlayFrame,
    guide: GuideFigure,
    mirrored: Boolean,
    actions: SessionActions,
    camera: (@Composable (Modifier) -> Unit)?,
    safeArea: PaddingValues = WindowInsets.safeDrawing.asPaddingValues(),
) {
    val (cue, subCue) = messages(state)
    val top = safeArea.calculateTopPadding()
    Box(Modifier.fillMaxSize().background(SessionColors.bg)) {
        camera?.invoke(Modifier.fillMaxSize())
        val reps = stringResource(R.string.session_view_reps, state.repCount, state.plan.repsPerSet)
        val description = stringResource(R.string.session_view_description, "$reps $cue")
        SessionOverlay(
            overlay, guide, mirrored,
            Modifier.fillMaxSize().semantics { contentDescription = description },
        )

        Column(Modifier.fillMaxSize()) {
            Box(Modifier.weight(1f).fillMaxWidth()) {
                TopBar(state, actions, Modifier.padding(top = top + 8.dp, start = 16.dp, end = 16.dp))
                // During the rest the timer needs the room, and the panel repeats the count.
                if (!resting(state)) RepCounter(state, Modifier.padding(top = top + 72.dp, start = 24.dp))
                Legend(Modifier.align(Alignment.TopEnd).padding(top = top + 84.dp, end = 24.dp))
                BigTimer(state, Modifier.align(Alignment.Center))
                if (state.needsLight) {
                    Text(
                        stringResource(R.string.session_light),
                        style = SessionType.label,
                        modifier = Modifier
                            .align(Alignment.BottomCenter)
                            .padding(12.dp)
                            .background(SessionColors.buttonFill, RoundedCornerShape(50))
                            .padding(horizontal = 12.dp, vertical = 6.dp),
                    )
                }
            }
            BottomPanel(
                state, cue, subCue, actions,
                bottomPadding = (safeArea.calculateBottomPadding() + 12.dp).coerceAtLeast(28.dp),
            )
        }
    }
}

private fun resting(state: SessionState) =
    state.status == SessionStatus.SET_COMPLETE && state.setIndex + 1 < state.plan.sets

@Composable
private fun sideLabel(side: String) =
    stringResource(if (side == "left") R.string.session_left else R.string.session_right)

@Composable
private fun messages(state: SessionState): Pair<String, String> = when (state.status) {
    SessionStatus.COUNTDOWN ->
        stringResource(R.string.session_get_ready) to stringResource(R.string.session_get_ready_sub)
    SessionStatus.TRACKING -> {
        val cue = state.activeCue
        when {
            state.tilted -> stringResource(R.string.level_phone) to stringResource(R.string.session_tilted_sub)
            cue != null -> cue.text to cue.detail
            state.exercise == null ->
                stringResource(R.string.session_detecting) to stringResource(R.string.session_detecting_sub)
            else -> stringResource(R.string.session_tracking) to ""
        }
    }
    SessionStatus.LOST_BODY ->
        stringResource(R.string.session_lost) to stringResource(R.string.session_lost_sub)
    SessionStatus.PAUSED ->
        stringResource(R.string.session_paused) to stringResource(R.string.session_paused_sub)
    SessionStatus.SET_COMPLETE, SessionStatus.DONE ->
        stringResource(R.string.session_set_done, state.setIndex + 1) to 
            stringResource(R.string.session_set_result, state.repCount, state.exercise?.name.orEmpty())
}

@Composable
private fun TopBar(state: SessionState, actions: SessionActions, modifier: Modifier) {
    Row(modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        CircleButton(stringResource(R.string.close), actions.onEnd) {
            val (a, b) = 4.dp.toPx() to 14.dp.toPx()
            drawLine(Color.White, Offset(a, a), Offset(b, b), 2.dp.toPx(), StrokeCap.Round)
            drawLine(Color.White, Offset(b, a), Offset(a, b), 2.dp.toPx(), StrokeCap.Round)
        }
        Column(Modifier.weight(1f).padding(horizontal = 8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text(
                state.exercise?.name ?: stringResource(R.string.session_detecting_title),
                style = SessionType.title.overCamera(), maxLines = 1, overflow = TextOverflow.Ellipsis,
            )
            val set = stringResource(R.string.session_set, state.setIndex + 1, state.plan.sets)
            Text(
                state.exercise?.let { "${sideLabel(it.side)} · $set" } ?: set,
                style = SessionType.label.overCamera(),
            )
        }
        if (state.status == SessionStatus.PAUSED) {
            CircleButton(stringResource(R.string.session_resume), actions.onResume) {
                val play = Path().apply {
                    moveTo(5.dp.toPx(), 3.dp.toPx())
                    lineTo(15.dp.toPx(), 9.dp.toPx())
                    lineTo(5.dp.toPx(), 15.dp.toPx())
                    close()
                }
                drawPath(play, Color.White)
            }
        } else {
            CircleButton(stringResource(R.string.session_pause), actions.onPause) {
                for (x in listOf(4.dp, 10.5.dp)) {
                    drawRoundRect(
                        Color.White, Offset(x.toPx(), 3.dp.toPx()), Size(3.5.dp.toPx(), 12.dp.toPx()),
                        CornerRadius(1.dp.toPx()),
                    )
                }
            }
        }
    }
}

@Composable
private fun CircleButton(label: String, onClick: () -> Unit, icon: DrawScope.() -> Unit) {
    Box(
        Modifier
            .size(44.dp)
            .clip(CircleShape)
            .background(SessionColors.buttonFill)
            .border(1.dp, SessionColors.outline, CircleShape)
            .clickable(role = Role.Button, onClick = onClick)
            .semantics { contentDescription = label },
        contentAlignment = Alignment.Center,
    ) { Canvas(Modifier.size(18.dp), icon) }
}

@Composable
private fun RepCounter(state: SessionState, modifier: Modifier) {
    val description = stringResource(R.string.session_view_reps, state.repCount, state.plan.repsPerSet)
    Column(modifier.clearAndSetSemantics { contentDescription = description }) {
        Text("${state.repCount}", style = SessionType.reps.overCamera())
        Text(
            stringResource(R.string.session_of_reps, state.plan.repsPerSet),
            style = SessionType.label.overCamera(),
            modifier = Modifier.padding(top = 4.dp),
        )
        state.exercise?.let { Text(it.counterStatus, style = SessionType.label.overCamera()) }
    }
}

@Composable
private fun Legend(modifier: Modifier) {
    Column(modifier, horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(4.dp)) {
        LegendRow(stringResource(R.string.session_you)) { drawCircle(SessionColors.skeleton) }
        LegendRow(stringResource(R.string.session_guide)) {
            drawCircle(Color.White.copy(alpha = 0.6f), size.minDimension / 2 - 0.5.dp.toPx(), style = Stroke(1.dp.toPx()))
        }
    }
}

@Composable
private fun LegendRow(label: String, dot: DrawScope.() -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Canvas(Modifier.size(6.dp), dot)
        Spacer(Modifier.width(5.dp))
        Text(label, style = SessionType.label.overCamera())
    }
}

@Composable
private fun BigTimer(state: SessionState, modifier: Modifier) {
    when (state.status) {
        SessionStatus.COUNTDOWN ->
            Text("${state.secondsLeft}", style = SessionType.countdown.overCamera(), modifier = modifier)
        SessionStatus.SET_COMPLETE -> if (resting(state)) Column(modifier, horizontalAlignment = Alignment.CenterHorizontally) {
            Text(stringResource(R.string.session_rest), style = SessionType.cue.overCamera())
            Text(
                "%d:%02d".format(state.secondsLeft / 60, state.secondsLeft % 60),
                style = SessionType.reps.overCamera(),
            )
        }
        else -> Unit
    }
}

@Composable
private fun BottomPanel(
    state: SessionState,
    cue: String,
    subCue: String,
    actions: SessionActions,
    bottomPadding: androidx.compose.ui.unit.Dp,
) {
    Column(Modifier.fillMaxWidth().background(SessionColors.panel)) {
        Box(Modifier.fillMaxWidth().height(1.dp).background(SessionColors.panelBorder))
        Column(Modifier.padding(start = 24.dp, end = 24.dp, top = 20.dp, bottom = bottomPadding)) {
            // Room for a two-line cue, so the panel doesn't jump when one appears.
            Column(Modifier.heightIn(min = 70.dp).semantics { liveRegion = LiveRegionMode.Polite }) {
                Text(cue, style = SessionType.cue)
                if (subCue.isNotEmpty()) {
                    Text(subCue, style = SessionType.label, modifier = Modifier.padding(top = 4.dp))
                }
            }
            when (state.status) {
                SessionStatus.PAUSED -> {
                    FilledButton(stringResource(R.string.session_resume), actions.onResume)
                    EndButton(actions.onEnd, 10)
                    TextButton(onClick = actions.onSettings, modifier = Modifier.fillMaxWidth().height(48.dp)) {
                        Text(stringResource(R.string.settings), style = SessionType.button)
                    }
                }
                SessionStatus.SET_COMPLETE -> {
                    val last = !resting(state)
                    FilledButton(
                        stringResource(if (last) R.string.session_finish else R.string.session_next_set),
                        actions.onFinishRest,
                    )
                    if (!last) EndButton(actions.onEnd, 10)
                }
                else -> {
                    AngleRow(state)
                    EndButton(actions.onEnd, 18)
                }
            }
        }
    }
}

/** Display label and bar scale in degrees of each angle the models measure. */
private fun angleScale(target: String): Triple<Int, Double, Double> = when (target) {
    "knee_angle" -> Triple(R.string.session_knee, 0.0, 150.0)
    "thigh_elevation_vs_vertical" -> Triple(R.string.session_leg_raise, -20.0, 100.0)
    else -> Triple(R.string.session_shoulder, 0.0, 180.0)
}

/** Only for exercises whose angle may be shown. The zone is where typical reps end; it is not a goal. */
@Composable
private fun AngleRow(state: SessionState) {
    val exercise = state.exercise ?: return
    if (!exercise.angleShown) return
    val (label, start, end) = angleScale(exercise.target)
    val value = state.angle
    val typical = state.typicalRange
    val angle = value?.let { "${it.roundToInt()}°" } ?: "–"
    Row(
        Modifier.fillMaxWidth().padding(top = 18.dp).semantics(mergeDescendants = true) {},
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Text(stringResource(label), style = SessionType.label)
        Text(
            if (typical == null) angle
            else stringResource(R.string.session_angle, angle, typical.low.roundToInt(), typical.high.roundToInt()),
            style = SessionType.readout,
            textAlign = TextAlign.End,
        )
    }
    Canvas(Modifier.padding(top = 10.dp).fillMaxWidth().height(6.dp)) {
        fun x(v: Double) = ((v - start) / (end - start)).coerceIn(0.0, 1.0).toFloat() * size.width
        drawRoundRect(SessionColors.track, cornerRadius = CornerRadius(3.dp.toPx()))
        if (typical != null) {
            drawRect(
                SessionColors.zone, Offset(x(typical.low), 0f),
                Size(x(typical.high) - x(typical.low), size.height),
            )
        }
        if (value != null) {
            val w = 3.dp.toPx()
            drawRect(
                Color.White, Offset((x(value) - w / 2).coerceIn(0f, size.width - w), -4.dp.toPx()),
                Size(w, 14.dp.toPx()),
            )
        }
    }
}

@Composable
internal fun FilledButton(label: String, onClick: () -> Unit, modifier: Modifier = Modifier) {
    TextButton(
        onClick = onClick,
        shape = RoundedCornerShape(10.dp),
        modifier = modifier
            .fillMaxWidth()
            .heightIn(min = 48.dp)
            .clip(RoundedCornerShape(10.dp))
            .background(SessionColors.zone),
    ) { Text(label, style = SessionType.button) }
}

@Composable
private fun EndButton(onClick: () -> Unit, topSpace: Int) {
    TextButton(
        onClick = onClick,
        shape = RoundedCornerShape(10.dp),
        modifier = Modifier
            .padding(top = topSpace.dp)
            .fillMaxWidth()
            .heightIn(min = 48.dp)
            .border(1.dp, SessionColors.outline, RoundedCornerShape(10.dp)),
    ) { Text(stringResource(R.string.session_end), style = SessionType.button) }
}
