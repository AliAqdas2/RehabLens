package com.rehablens.app.today

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.rehablens.app.R
import com.rehablens.app.design.DayMark
import com.rehablens.app.design.Divider
import com.rehablens.app.design.ListRow
import com.rehablens.app.design.PrimaryButton
import com.rehablens.app.design.RehabTheme
import com.rehablens.app.design.SecondaryButton
import com.rehablens.app.design.WeekDots
import com.rehablens.core.program.DayStatus
import com.rehablens.core.program.TodayItem
import com.rehablens.core.program.TodayOverview
import com.rehablens.core.program.TodayStatus
import com.rehablens.core.program.WeekStatus
import java.time.format.DateTimeFormatter
import java.time.format.TextStyle
import java.util.Locale

@Composable
fun TodayScreen(state: TodayState, onStart: () -> Unit, modifier: Modifier = Modifier) {
    when (state) {
        TodayState.Loading -> {}
        TodayState.Failed -> Column(modifier.fillMaxSize().padding(horizontal = 24.dp, vertical = 16.dp)) {
            Title(stringResource(R.string.today_error))
            Text(stringResource(R.string.today_error_text), style = RehabTheme.type.body)
        }
        is TodayState.Ready -> Today(state.today, onStart, modifier)
    }
}

@Composable
private fun Today(today: TodayOverview, onStart: () -> Unit, modifier: Modifier) {
    val type = RehabTheme.type
    Column(modifier.fillMaxSize()) {
        Column(
            Modifier.weight(1f).verticalScroll(rememberScrollState()).padding(horizontal = 24.dp, vertical = 16.dp),
        ) {
            Header(today)
            for (item in today.items) ExerciseRow(item)
            if (today.items.isNotEmpty()) Divider()

            val minutes = today.minutes?.let { pluralStringResource(R.plurals.today_minutes, it, it) }
            if (today.status != TodayStatus.DONE && today.status != TodayStatus.REST_DAY) {
                Text(
                    listOfNotNull(minutes, stringResource(R.string.today_placement)).joinToString(" "),
                    style = type.secondary, modifier = Modifier.padding(top = 14.dp),
                )
            }
            today.week?.let { Week(it) }
            today.note?.let { note ->
                Section(
                    today.therapist?.let { stringResource(R.string.today_note, it) }
                        ?: stringResource(R.string.today_note_unnamed),
                ) { Text(note, style = type.body) }
            }
        }
        // Fixed, so that a long plan never hides it.
        Divider()
        val button = Modifier.padding(horizontal = 24.dp, vertical = 12.dp)
        when (today.status) {
            TodayStatus.NO_PLAN, TodayStatus.PLANNED ->
                PrimaryButton(stringResource(R.string.today_start), onStart, button)
            TodayStatus.STARTED -> PrimaryButton(stringResource(R.string.today_continue), onStart, button)
            TodayStatus.DONE -> SecondaryButton(stringResource(R.string.today_again), onStart, button)
            TodayStatus.REST_DAY -> SecondaryButton(stringResource(R.string.today_anyway), onStart, button)
        }
    }
}

@Composable
private fun Header(today: TodayOverview) {
    val locale = Locale.getDefault()
    val date = today.date.format(DateTimeFormatter.ofPattern("EEEE d MMM", locale))
    val week = today.programWeek?.let { (n, all) -> stringResource(R.string.today_program_week, n, all) }
    Text(listOfNotNull(date, week).joinToString(" · "), style = RehabTheme.type.secondary)
    Title(
        stringResource(
            when (today.status) {
                TodayStatus.NO_PLAN -> R.string.today_title_none
                TodayStatus.PLANNED, TodayStatus.STARTED -> R.string.today_title
                TodayStatus.DONE -> R.string.today_title_done
                TodayStatus.REST_DAY -> R.string.today_title_rest
            },
        ),
    )
    val person = listOfNotNull(today.condition, today.therapist).joinToString(" · ")
    val next = today.next?.let { (day, count) ->
        val name = day.dayOfWeek.getDisplayName(TextStyle.FULL, locale)
        stringResource(R.string.today_next, name, pluralStringResource(R.plurals.today_exercises, count, count))
    }
    val starter = if (today.starterPlan) stringResource(R.string.today_starter) else null
    val lines = listOfNotNull(person.ifEmpty { null }, starter) + when (today.status) {
        TodayStatus.NO_PLAN -> listOf(stringResource(R.string.today_none_text))
        TodayStatus.REST_DAY -> listOfNotNull(stringResource(R.string.today_rest_text), next)
        TodayStatus.DONE ->
            listOfNotNull(pluralStringResource(R.plurals.today_reps_done, today.repsToday, today.repsToday), next)
        TodayStatus.PLANNED, TodayStatus.STARTED -> emptyList()
    }
    Column(Modifier.padding(bottom = 24.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        for (line in lines) Text(line, style = RehabTheme.type.secondary)
    }
}

@Composable
internal fun Title(text: String) =
    Text(text, style = RehabTheme.type.screenTitle, modifier = Modifier.padding(vertical = 4.dp).semantics { heading() })

@Composable
private fun ExerciseRow(item: TodayItem) {
    val plan = item.plan
    val side = when (plan.side) {
        "left" -> stringResource(R.string.session_left)
        "right" -> stringResource(R.string.session_right)
        else -> null
    }
    val sets = pluralStringResource(R.plurals.sets, plan.sets, plan.sets)
    ListRow(
        title = listOfNotNull(plan.exerciseName, side).joinToString(", "),
        subtitle = stringResource(
            R.string.today_sets_reps, sets, pluralStringResource(R.plurals.reps, plan.reps, plan.reps),
        ),
        modifier = Modifier.semantics(mergeDescendants = true) {},
    ) {
        val progress = RehabTheme.type.label.copy(color = RehabTheme.colors.accentText)
        when {
            item.done -> Text(stringResource(R.string.today_item_done), style = progress)
            item.setsDone > 0 -> Text(stringResource(R.string.today_sets_progress, item.setsDone, sets), style = progress)
            else -> Text(posture(item.posture), style = RehabTheme.type.secondary)
        }
    }
}

/** The catalog's posture in the patient's words. */
@Composable
private fun posture(id: String) = when (id) {
    "seated" -> stringResource(R.string.posture_seated)
    "supine" -> stringResource(R.string.posture_supine)
    "standing" -> stringResource(R.string.posture_standing)
    else -> id
}

@Composable
private fun Week(week: WeekStatus) = Section(
    stringResource(R.string.today_week),
    pluralStringResource(R.plurals.today_week_count, week.planned, week.done, week.planned),
) {
    WeekDots(
        week.days.map { (day, status) ->
            day to when (status) {
                DayStatus.DONE -> DayMark.DONE
                DayStatus.TODAY -> DayMark.TODAY
                DayStatus.PLANNED -> DayMark.PLANNED
                DayStatus.REST -> DayMark.REST
            }
        },
    )
}

@Composable
private fun Section(title: String, aside: String? = null, content: @Composable ColumnScope.() -> Unit) {
    Column(Modifier.padding(top = 28.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(title, style = RehabTheme.type.label)
            aside?.let { Text(it, style = RehabTheme.type.secondary) }
        }
        content()
    }
}
