package com.rehablens.app.exercises

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.rehablens.app.R
import com.rehablens.app.design.BackButton
import com.rehablens.app.design.Divider
import com.rehablens.app.design.FilesError
import com.rehablens.app.design.ListRow
import com.rehablens.app.design.PrimaryButton
import com.rehablens.app.design.RehabTheme
import com.rehablens.app.design.ScreenTitle
import com.rehablens.app.design.Section
import com.rehablens.core.program.ExerciseInfo
import com.rehablens.core.program.LastResult
import com.rehablens.core.program.PlanItem
import com.rehablens.core.program.SideInfo
import com.rehablens.core.program.StarterPlan
import java.time.DayOfWeek
import java.time.format.DateTimeFormatter
import java.time.format.TextStyle
import java.util.Locale
import kotlin.math.roundToInt

/** Every exercise the model knows, by posture. Nothing here can be changed. */
@Composable
fun ExercisesScreen(state: ExercisesState, onOpen: (name: String) -> Unit, modifier: Modifier = Modifier) {
    when (state) {
        ExercisesState.Loading -> {}
        ExercisesState.Failed -> FilesError(modifier)
        is ExercisesState.Ready -> Column(
            modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 24.dp, vertical = 16.dp),
        ) {
            ScreenTitle(stringResource(R.string.tab_exercises))
            Text(stringResource(R.string.exercises_intro), style = RehabTheme.type.secondary)
            for ((posture, exercises) in state.exercises.groupBy { it.posture }) {
                Section(postureName(posture)) {
                    Column {
                        for (e in exercises) ListRow(e.name, subtitle = measures(e), onClick = { onOpen(e.name) })
                        Divider()
                    }
                }
            }
        }
    }
}

@Composable
fun ExerciseScreen(
    state: ExercisesState,
    name: String,
    onBack: () -> Unit,
    onStart: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(modifier.fillMaxSize()) {
        BackButton(onBack, Modifier.padding(start = 12.dp, top = 4.dp))
        when (state) {
            ExercisesState.Loading -> {}
            ExercisesState.Failed -> FilesError()
            is ExercisesState.Ready -> state.exercises.find { it.name == name }?.let { exercise ->
                Details(
                    exercise, state.plan.filter { it.exerciseName == name }, state.last[name], Modifier.weight(1f),
                )
                Divider()
                PrimaryButton(
                    stringResource(R.string.exercise_start), onStart,
                    Modifier.padding(horizontal = 24.dp, vertical = 12.dp),
                )
            }
        }
    }
}

@Composable
private fun Details(exercise: ExerciseInfo, plan: List<PlanItem>, last: LastResult?, modifier: Modifier) {
    val type = RehabTheme.type
    Column(modifier.verticalScroll(rememberScrollState()).padding(start = 24.dp, end = 24.dp, bottom = 24.dp)) {
        ScreenTitle(exercise.name)
        Text(postureName(exercise.posture), style = type.secondary)

        Section(stringResource(R.string.exercise_plan)) {
            if (plan.isEmpty()) Text(stringResource(R.string.exercise_plan_none), style = type.body)
            for (item in plan) {
                val side = item.side?.let { sideName(it) }
                Text(listOfNotNull(side, dose(item), days(item)).joinToString(" · "), style = type.body)
            }
            if (plan.any(StarterPlan::owns)) Text(stringResource(R.string.today_starter), style = type.secondary)
        }
        if (last != null) Section(stringResource(R.string.exercise_last)) {
            val date = last.date.format(DateTimeFormatter.ofPattern("EEEE d MMM yyyy", Locale.getDefault()))
            val result = stringResource(
                R.string.exercise_last_result,
                pluralStringResource(R.plurals.reps, last.reps, last.reps),
                pluralStringResource(R.plurals.sets, last.sets, last.sets),
            )
            Text("$date · $result", style = type.body)
        }
        Section(stringResource(R.string.exercise_how)) {
            Text(stringResource(R.string.exercise_how_text), style = type.body)
        }
        Section(stringResource(R.string.exercise_measures)) {
            Text(measures(exercise) + ".", style = type.body)
            if (exercise.angle == null) Text(stringResource(R.string.exercise_no_angle), style = type.secondary)
            if (exercise.counterStatus == "Experimental") {
                Text(stringResource(R.string.exercise_experimental), style = type.secondary)
            }
        }
        Section(stringResource(R.string.exercise_phone)) {
            Text(
                stringResource(if (exercise.usesLeg) R.string.exercise_phone_leg else R.string.exercise_phone_arm),
                style = type.body,
            )
        }
        val typical = exercise.sides.map { it to typical(it) }.filter { (_, text) -> text.isNotEmpty() }
        if (typical.isNotEmpty()) Section(stringResource(R.string.exercise_typical)) {
            for ((side, text) in typical) Text("${sideName(side.side)}: $text", style = type.body)
            Text(stringResource(R.string.exercise_typical_note), style = type.secondary)
        }
    }
}

@Composable
private fun measures(exercise: ExerciseInfo): String = stringResource(
    when (exercise.angle) {
        null -> R.string.exercise_counts
        "knee_angle" -> R.string.exercise_counts_knee
        "thigh_elevation_vs_vertical" -> R.string.exercise_counts_leg
        else -> R.string.exercise_counts_shoulder
    },
)

/** "49–81° of movement, 3.5 s per rep", or as much of it as is known. */
@Composable
private fun typical(side: SideInfo): String = listOfNotNull(
    side.movement?.let { stringResource(R.string.exercise_movement, it.low.roundToInt(), it.high.roundToInt()) },
    side.secondsPerRep?.let {
        stringResource(R.string.exercise_seconds, String.format(Locale.getDefault(), "%.1f", it))
    },
).joinToString(", ")

@Composable
private fun days(item: PlanItem): String =
    if (item.weekdays.size == DayOfWeek.entries.size) {
        stringResource(R.string.exercise_every_day)
    } else {
        item.weekdays.sorted().joinToString(", ") { it.getDisplayName(TextStyle.SHORT, Locale.getDefault()) }
    }
