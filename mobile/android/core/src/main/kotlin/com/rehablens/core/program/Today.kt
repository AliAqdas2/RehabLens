package com.rehablens.core.program

import com.rehablens.core.bundle.CatalogEntry
import com.rehablens.core.bundle.TypicalBand
import com.rehablens.core.live.PlannedExercise
import com.rehablens.core.live.SessionPlan
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.temporal.ChronoUnit
import java.time.temporal.TemporalAdjusters
import kotlin.math.ceil

// What the plan and the saved sessions mean for a given date. No clock in here: the caller passes the date.

/** True if doing this exercise counts towards the planned item. */
fun PlanItem.accepts(exercise: CatalogEntry): Boolean =
    exercise.name == exerciseName && (side == null || side == exercise.side)

fun List<PlanItem>.dueOn(date: LocalDate): List<PlanItem> = filter { date.dayOfWeek in it.weekdays }

/** The first planned day after [date]. Null without a plan. */
fun List<PlanItem>.nextPlannedDay(date: LocalDate): LocalDate? =
    (1L..7L).map(date::plusDays).firstOrNull { dueOn(it).isNotEmpty() }

/** Sets that reached their target and count towards this item, on either side if the item allows it. */
fun PlanItem.setsDone(sets: List<SetRecord>, catalog: Map<String, CatalogEntry>): Int = sets.count { set ->
    val mine = if (set.planItemId != null) set.planItemId == id else catalog[set.exerciseId]?.let(::accepts) == true
    mine && set.reps.size >= (set.targetReps ?: reps)
}

/**
 * What a session started on [date] works through: that day's exercises with the sets already done, or all of
 * them again once everything is done. With [selected], only that exercise: its open sets of that day, or
 * without a target if there are none.
 */
fun sessionPlan(
    date: LocalDate,
    plan: List<PlanItem>,
    sessions: List<SessionRecord>,
    catalog: Map<String, CatalogEntry>,
    selected: String? = null,
): SessionPlan {
    val sets = sessions.filter { it.date == date }.flatMap { it.sets }
    val today = plan.dueOn(date).map { item ->
        PlannedExercise(
            item.id, item.exerciseName, item.side, item.sets, item.reps, item.restSec,
            setsDone = item.setsDone(sets, catalog),
        )
    }
    if (selected == null) {
        val all = SessionPlan(today)
        return if (all.hasWork) all else SessionPlan(today.map { it.copy(setsDone = 0) })
    }
    require(catalog.values.any { it.name == selected }) { "Unknown exercise $selected" }
    val open = SessionPlan(today.filter { it.exerciseName == selected })
    return if (open.hasWork) open
    else SessionPlan(listOf(PlannedExercise(null, selected, side = null, sets = 1, reps = null, restSec = 0)))
}

fun mondayOf(date: LocalDate): LocalDate = date.with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY))

enum class DayStatus { DONE, TODAY, PLANNED, REST }

/** Monday to Sunday. [done] counts the planned days with at least one set, [planned] all planned days. */
data class WeekStatus(val days: List<Pair<DayOfWeek, DayStatus>>, val done: Int, val planned: Int)

fun weekStatus(date: LocalDate, plan: List<PlanItem>, sessions: List<SessionRecord>): WeekStatus {
    val active = sessions.filter { it.sets.isNotEmpty() }.map { it.date }.toSet()
    val week = (0L..6L).map(mondayOf(date)::plusDays)
    val planned = week.filter { plan.dueOn(it).isNotEmpty() }
    return WeekStatus(
        week.map { day ->
            day.dayOfWeek to when {
                day in active -> DayStatus.DONE
                day !in planned -> DayStatus.REST
                day == date -> DayStatus.TODAY
                else -> DayStatus.PLANNED
            }
        },
        done = planned.count { it in active },
        planned = planned.size,
    )
}

/** Used for the pendulum, which has no typical duration in the policy. */
private const val CIRCLE_S = 3.0

/** Typical time for the sets that are left, with the rests between them. At least one minute. */
fun estimatedMinutes(
    setsLeft: List<Pair<PlanItem, Int>>,
    catalog: Map<String, CatalogEntry>,
    typical: Map<String, TypicalBand>,
): Int {
    val open = setsLeft.filter { (_, sets) -> sets > 0 }
    if (open.isEmpty()) return 0
    val seconds = open.sumOf { (item, sets) ->
        val perRep = catalog.filterValues(item::accepts).keys.map { typical[it]?.durationP50 ?: CIRCLE_S }.average()
        sets * (item.reps * perRep + item.restSec)
    } - open.last().first.restSec // nothing to rest for after the last set
    return ceil(seconds / 60).toInt().coerceAtLeast(1)
}

enum class TodayStatus { NO_PLAN, PLANNED, STARTED, DONE, REST_DAY }

data class TodayItem(val plan: PlanItem, val posture: String, val setsDone: Int) {
    val done: Boolean get() = setsDone >= plan.sets
}

/** Everything the Today screen shows. Null means there is nothing to show for it. */
data class TodayOverview(
    val date: LocalDate,
    val status: TodayStatus,
    val items: List<TodayItem> = emptyList(),
    /** Time for what is left today. */
    val minutes: Int? = null,
    val repsToday: Int = 0,
    val starterPlan: Boolean = false,
    val week: WeekStatus? = null,
    /** The next planned day and its number of exercises. */
    val next: Pair<LocalDate, Int>? = null,
    /** "Week 6 of 12" as 6 to 12, while the program runs. */
    val programWeek: Pair<Int, Int>? = null,
    val condition: String? = null,
    val therapist: String? = null,
    val note: String? = null,
)

/** [sessions] must cover the week of [date]. */
fun todayOverview(
    date: LocalDate,
    plan: List<PlanItem>,
    sessions: List<SessionRecord>,
    profile: Profile?,
    catalog: Map<String, CatalogEntry>,
    typical: Map<String, TypicalBand>,
): TodayOverview {
    val sets = sessions.filter { it.date == date }.flatMap { it.sets }
    val items = plan.dueOn(date).map { item ->
        TodayItem(item, catalog.values.first(item::accepts).posture, item.setsDone(sets, catalog))
    }
    val status = when {
        plan.isEmpty() -> TodayStatus.NO_PLAN
        items.isEmpty() -> TodayStatus.REST_DAY
        items.all { it.done } -> TodayStatus.DONE
        items.any { it.setsDone > 0 } -> TodayStatus.STARTED
        else -> TodayStatus.PLANNED
    }
    return TodayOverview(
        date = date,
        status = status,
        items = items,
        minutes = estimatedMinutes(items.map { it.plan to it.plan.sets - it.setsDone }, catalog, typical)
            .takeIf { it > 0 },
        repsToday = sets.sumOf { it.reps.size },
        starterPlan = plan.any(StarterPlan::owns),
        week = if (plan.isEmpty()) null else weekStatus(date, plan, sessions),
        next = plan.nextPlannedDay(date)?.let { it to plan.dueOn(it).size },
        programWeek = profile?.let { programWeek(date, it) },
        condition = profile?.condition?.ifBlank { null },
        therapist = profile?.therapistName?.ifBlank { null },
        note = profile?.therapistNote?.ifBlank { null },
    )
}

private fun programWeek(date: LocalDate, profile: Profile): Pair<Int, Int>? {
    val start = profile.programStart ?: return null
    val weeks = profile.programWeeks ?: return null
    if (date < start) return null
    val week = (ChronoUnit.DAYS.between(start, date) / 7 + 1).toInt()
    return (week to weeks).takeIf { week <= weeks }
}
