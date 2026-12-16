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
import androidx.compose.ui.res.pluralStringResource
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
import com.rehablens.app.design.LiveColors
import com.rehablens.app.design.LiveType
import com.rehablens.app.design.PrimaryButton
import com.rehablens.app.design.SecondaryButton
import com.rehablens.app.design.overCamera
import com.rehablens.core.live.OverlayFrame
import com.rehablens.core.live.PlannedExercise
import com.rehablens.core.live.SessionState
import com.rehablens.core.live.SessionStatus
import com.rehablens.core.live.SetTarget
import kotlin.math.roundToInt

class SessionActions(
    /** Close, End session and system back: all ask first. */
    val onEnd: () -> Unit = {},
    val onPause: () -> Unit = {},
    val onResume: () -> Unit = {},
    val onFinishRest: () -> Unit = {},
    val onSettings: () -> Unit = {},
    /** "The app is wrong, I am doing the selected exercise." */
    val onCountAnyway: () -> Unit = {},
    val onSkip: () -> Unit = {},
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
    debugLine: String? = null,
) {
    val (cue, subCue) = messages(state)
    val top = safeArea.calculateTopPadding()
    Box(Modifier.fillMaxSize().background(LiveColors.bg)) {
        camera?.invoke(Modifier.fillMaxSize())
        val description = stringResource(
            if (state.status == SessionStatus.GUIDED) R.string.session_view_guided else R.string.session_view_description,
            if (state.status == SessionStatus.GET_READY) cue else "${repsText(state)} $cue",
        )
        SessionOverlay(
            overlay, guide, mirrored,
            Modifier.fillMaxSize().semantics { contentDescription = description },
        )

        Column(Modifier.fillMaxSize()) {
            Box(Modifier.weight(1f).fillMaxWidth()) {
                TopBar(state, actions, Modifier.padding(top = top + 8.dp, start = 16.dp, end = 16.dp))
                // During the rest the timer needs the room, and the panel repeats the count.
                if (state.status != SessionStatus.GET_READY && !resting(state)) {
                    RepCounter(state, Modifier.padding(top = top + 72.dp, start = 24.dp))
                }
                if (state.status == SessionStatus.GUIDED) {
                    Legend(Modifier.align(Alignment.TopEnd).padding(top = top + 84.dp, end = 24.dp))
                }
                BigTimer(state, Modifier.align(Alignment.Center))
                if (debugLine != null) {
                    Text(
                        debugLine, style = LiveType.secondary,
                        modifier = Modifier.align(Alignment.BottomStart).background(LiveColors.panel).padding(4.dp),
                    )
                }
                if (state.needsLight) {
                    Text(
                        stringResource(R.string.session_light),
                        style = LiveType.secondary,
                        modifier = Modifier
                            .align(Alignment.BottomCenter)
                            .padding(12.dp)
                            .background(LiveColors.buttonFill, RoundedCornerShape(50))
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
    state.status == SessionStatus.SET_COMPLETE && state.next != null

/** For screen readers: the count, with the target if there is one. */
@Composable
private fun repsText(state: SessionState): String =
    state.target.reps?.let { stringResource(R.string.session_view_reps, state.repCount, it) }
        ?: pluralStringResource(R.plurals.session_view_count, state.repCount, state.repCount)

@Composable
private fun setText(target: SetTarget) = stringResource(R.string.session_set, target.set, target.sets)

@Composable
private fun sideLabel(side: String) =
    stringResource(if (side == "left") R.string.session_left else R.string.session_right)

/** "Shoulder flexion, left", or only the name if either side counts. */
@Composable
private fun withSide(planned: PlannedExercise): String =
    planned.exerciseName + planned.side?.let { ", ${sideLabel(it).lowercase()}" }.orEmpty()

@Composable
private fun messages(state: SessionState): Pair<String, String> = when (state.status) {
    SessionStatus.GET_READY ->
        if (state.tilted) stringResource(R.string.level_phone) to stringResource(R.string.session_tilted_sub)
        else stringResource(R.string.session_get_ready) to stringResource(R.string.session_get_ready_sub)
    SessionStatus.COUNTING, SessionStatus.GUIDED -> {
        val cue = state.activeCue
        val different = state.different
        val detail = when {
            state.status == SessionStatus.COUNTING -> stringResource(R.string.session_first_rep)
            state.needsStart -> stringResource(R.string.session_hold_still)
            else -> ""
        }
        when {
            state.tilted -> stringResource(R.string.level_phone) to stringResource(R.string.session_tilted_sub)
            different != null -> {
                val selected = state.target.planned
                val sameName = different.name == selected.exerciseName
                val it = if (sameName) stringResource(R.string.session_other_side)
                else stringResource(R.string.session_different, different.name)
                it to stringResource(R.string.session_selected, withSide(selected))
            }
            cue != null -> cue.text to cue.detail
            state.status == SessionStatus.COUNTING -> stringResource(R.string.session_begin) to detail
            else -> stringResource(R.string.session_tracking) to detail
        }
    }
    SessionStatus.LOST_BODY ->
        stringResource(R.string.session_lost) to stringResource(R.string.session_lost_sub)
    SessionStatus.PAUSED ->
        stringResource(R.string.session_paused) to stringResource(R.string.session_paused_sub)
    SessionStatus.SET_COMPLETE, SessionStatus.DONE ->
        stringResource(R.string.session_set_done, state.target.set) to
            stringResource(R.string.session_set_result, state.repCount, state.target.planned.exerciseName)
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
                state.target.planned.exerciseName,
                style = LiveType.rowTitle.overCamera(), maxLines = 1, overflow = TextOverflow.Ellipsis,
            )
            val side = (state.exercise?.side ?: state.target.planned.side)?.let { sideLabel(it) }
            val set = if (state.target.reps != null) setText(state.target) else null
            val place = listOfNotNull(side, set).joinToString(" · ")
            if (place.isNotEmpty()) Text(place, style = LiveType.secondary.overCamera())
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
            .background(LiveColors.buttonFill)
            .border(1.dp, LiveColors.outline, CircleShape)
            .clickable(role = Role.Button, onClick = onClick)
            .semantics { contentDescription = label },
        contentAlignment = Alignment.Center,
    ) { Canvas(Modifier.size(18.dp), icon) }
}

@Composable
private fun RepCounter(state: SessionState, modifier: Modifier) {
    val description = repsText(state)
    Column(modifier.clearAndSetSemantics { contentDescription = description }) {
        Text("${state.repCount}", style = LiveType.reps.overCamera())
        Text(
            state.target.reps?.let { stringResource(R.string.session_of_reps, it) }
                ?: pluralStringResource(R.plurals.session_reps, state.repCount),
            style = LiveType.secondary.overCamera(),
            modifier = Modifier.padding(top = 4.dp),
        )
        state.exercise?.let { Text(it.counterStatus, style = LiveType.secondary.overCamera()) }
    }
}

@Composable
private fun Legend(modifier: Modifier) {
    Column(modifier, horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(4.dp)) {
        LegendRow(stringResource(R.string.session_you)) { drawCircle(LiveColors.skeleton) }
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
        Text(label, style = LiveType.secondary.overCamera())
    }
}

@Composable
private fun BigTimer(state: SessionState, modifier: Modifier) {
    when (state.status) {
        SessionStatus.SET_COMPLETE -> state.next?.let { next -> Column(modifier.padding(horizontal = 24.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text(stringResource(R.string.session_rest), style = LiveType.cue.overCamera())
            Text(
                "%d:%02d".format(state.secondsLeft / 60, state.secondsLeft % 60),
                style = LiveType.reps.overCamera(),
            )
            Text(
                stringResource(R.string.session_next, withSide(next.planned), setText(next)),
                style = LiveType.rowTitle.overCamera(), textAlign = TextAlign.Center,
                modifier = Modifier.padding(top = 12.dp),
            )
        } }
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
    Column(Modifier.fillMaxWidth().background(LiveColors.panel)) {
        Box(Modifier.fillMaxWidth().height(1.dp).background(LiveColors.panelBorder))
        Column(Modifier.padding(start = 24.dp, end = 24.dp, top = 20.dp, bottom = bottomPadding)) {
            // Room for a two-line cue, so the panel doesn't jump when one appears.
            Column(Modifier.heightIn(min = 70.dp).semantics { liveRegion = LiveRegionMode.Polite }) {
                Text(cue, style = LiveType.cue)
                if (subCue.isNotEmpty()) {
                    Text(subCue, style = LiveType.secondary, modifier = Modifier.padding(top = 4.dp))
                }
            }
            when (state.status) {
                SessionStatus.PAUSED -> {
                    PrimaryButton(stringResource(R.string.session_resume), actions.onResume)
                    EndButton(actions.onEnd, 10)
                    // During a rest the next exercise is already named, so there is nothing to skip.
                    if (state.next == null && state.target.reps != null) {
                        TextButton(onClick = actions.onSkip, modifier = Modifier.fillMaxWidth().height(48.dp)) {
                            Text(stringResource(R.string.session_skip), style = LiveType.button)
                        }
                    }
                    TextButton(onClick = actions.onSettings, modifier = Modifier.fillMaxWidth().height(48.dp)) {
                        Text(stringResource(R.string.settings), style = LiveType.button)
                    }
                }
                SessionStatus.SET_COMPLETE -> {
                    val last = !resting(state)
                    PrimaryButton(
                        stringResource(if (last) R.string.session_finish else R.string.session_next_set),
                        actions.onFinishRest,
                    )
                    if (!last) EndButton(actions.onEnd, 10)
                }
                else -> {
                    if (state.different != null && state.status.following) {
                        PrimaryButton(stringResource(R.string.session_count_anyway), actions.onCountAnyway)
                        EndButton(actions.onEnd, 10)
                    } else {
                        AngleRow(state)
                        EndButton(actions.onEnd, 18)
                    }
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
        Text(stringResource(label), style = LiveType.secondary)
        Text(
            if (typical == null) angle
            else stringResource(R.string.session_angle, angle, typical.low.roundToInt(), typical.high.roundToInt()),
            style = LiveType.label,
            textAlign = TextAlign.End,
        )
    }
    Canvas(Modifier.padding(top = 10.dp).fillMaxWidth().height(6.dp)) {
        fun x(v: Double) = ((v - start) / (end - start)).coerceIn(0.0, 1.0).toFloat() * size.width
        drawRoundRect(LiveColors.track, cornerRadius = CornerRadius(3.dp.toPx()))
        if (typical != null) {
            drawRect(
                LiveColors.zone, Offset(x(typical.low), 0f),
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
private fun EndButton(onClick: () -> Unit, topSpace: Int) =
    SecondaryButton(stringResource(R.string.session_end), onClick, Modifier.padding(top = topSpace.dp))
