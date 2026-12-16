package com.rehablens.core.program

import com.rehablens.core.bundle.loadMvpBundle
import com.rehablens.core.live.PlannedExercise
import java.io.File
import java.time.DayOfWeek
import java.time.DayOfWeek.FRIDAY
import java.time.DayOfWeek.MONDAY
import java.time.DayOfWeek.WEDNESDAY
import java.time.LocalDate
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class TodayTest {
    private val bundle = loadMvpBundle(File("src/test/resources/final_mp_v1"))
    private val catalog = bundle.catalog
    private val wednesday = LocalDate.of(2026, 12, 16)

    private fun item(
        name: String = "Shoulder flexion", side: String? = null, sets: Int = 2, reps: Int = 4, rest: Int = 30,
        days: Set<DayOfWeek> = DayOfWeek.entries.toSet(),
    ) = PlanItem("$name/$side", name, side, sets, reps, rest, days)

    private fun set(exerciseId: String, reps: Int = 4, planItemId: String? = null, target: Int? = 4) = SetRecord(
        "s", planItemId, exerciseId, 0, target, 0, 0, 1, List(reps) { RepRecord(2.0) }, emptyMap(),
    )

    private fun session(date: LocalDate, vararg sets: SetRecord) = SessionRecord(
        "x", 0, 1, date, SessionOutcome.COMPLETED, null, "b", emptyList(), sets.toList(),
    )

    private fun today(
        plan: List<PlanItem>, sessions: List<SessionRecord> = emptyList(), date: LocalDate = wednesday,
        profile: Profile? = null,
    ) = todayOverview(date, plan, sessions, profile, catalog, bundle.policy.typical)

    @Test
    fun eitherSideCountsUnlessThePlanNamesOne() {
        val sets = listOf(set("09"), set("13"), set("01"))
        assertEquals(2, item().setsDone(sets, catalog))
        assertEquals(1, item(side = "right").setsDone(sets, catalog))
        assertEquals(0, item("Circular pendulum").setsDone(sets, catalog))
    }

    @Test
    fun onlyFullSetsCountAndAStoredPlanItemDecides() {
        val item = item()
        assertEquals(0, item.setsDone(listOf(set("09", reps = 3)), catalog))
        assertEquals(1, item.setsDone(listOf(set("09", reps = 5)), catalog))
        assertEquals(0, item.setsDone(listOf(set("09", reps = 3, target = null)), catalog))
        assertEquals(0, item.setsDone(listOf(set("09", planItemId = "other")), catalog))
        assertEquals(1, item.setsDone(listOf(set("09", planItemId = item.id)), catalog))
    }

    @Test
    fun theDayGoesFromPlannedToStartedToDone() {
        val plan = listOf(item(), item("Circular pendulum", sets = 1))
        assertEquals(TodayStatus.PLANNED, today(plan).status)

        val yesterday = session(wednesday.minusDays(1), set("09"), set("09"), set("12"))
        assertEquals(TodayStatus.PLANNED, today(plan, listOf(yesterday)).status)

        val started = today(plan, listOf(yesterday, session(wednesday, set("09"))))
        assertEquals(TodayStatus.STARTED, started.status)
        assertEquals(listOf(1, 0), started.items.map { it.setsDone })
        assertEquals(4, started.repsToday)

        val done = today(plan, listOf(session(wednesday, set("09")), session(wednesday, set("13"), set("16"))))
        assertEquals(TodayStatus.DONE, done.status)
        assertNull(done.minutes)
        assertEquals(12, done.repsToday)
    }

    /** The session gets the same exercises and the same progress as the Today screen shows. */
    @Test
    fun aSessionStartsWithWhatIsLeftToday() {
        val plan = listOf(
            item(side = "left", reps = 12, rest = 60), item("Circular pendulum", sets = 1), item("Lift extended leg", days = setOf(MONDAY)),
        )
        val sessions = listOf(
            session(wednesday, set("09", reps = 12, target = 12), set("13", reps = 12, target = 12), set("16")),
            session(wednesday.minusDays(1), set("09", reps = 12, target = 12)),
        )
        val session = sessionPlan(wednesday, plan, sessions, catalog)
        assertEquals(
            listOf(
                PlannedExercise(plan[0].id, "Shoulder flexion", "left", sets = 2, reps = 12, restSec = 60, setsDone = 1),
                PlannedExercise(plan[1].id, "Circular pendulum", null, sets = 1, reps = 4, restSec = 30, setsDone = 1),
            ),
            session.exercises,
        )
        assertEquals(today(plan, sessions).items.map { it.setsDone }, session.exercises.map { it.setsDone })
        assertFalse(sessionPlan(wednesday, emptyList(), sessions, catalog).hasWork)

        // Everything done: do it all again.
        val all = listOf(session(wednesday, set("16")))
        assertEquals(listOf(0), sessionPlan(wednesday, plan.subList(1, 2), all, catalog).exercises.map { it.setsDone })
    }

    @Test
    fun onePickedExerciseUsesItsOpenSetsOrHasNoTarget() {
        val plan = listOf(item(sets = 2), item("Circular pendulum", sets = 1))
        val sessions = listOf(session(wednesday, set("09"), set("16")))
        fun pick(name: String) = sessionPlan(wednesday, plan, sessions, catalog, name).exercises.single()
        assertEquals(Triple(plan[0].id, 1, 4), pick("Shoulder flexion").let { Triple(it.id, it.setsDone, it.reps) })
        for (name in listOf("Circular pendulum", "Lift extended leg")) { // done, and not planned
            assertEquals(PlannedExercise(null, name, null, sets = 1, reps = null, restSec = 0), pick(name))
        }
        assertFailsWith<IllegalArgumentException> { pick("Squat") }
    }

    @Test
    fun withoutAPlanThereIsNothingToShow() {
        val t = today(emptyList())
        assertEquals(TodayStatus.NO_PLAN, t.status)
        assertNull(t.week)
        assertNull(t.next)
        assertNull(t.minutes)
        assertFalse(t.starterPlan)
    }

    @Test
    fun aRestDayNamesTheNextPlannedDay() {
        val plan = listOf(item(days = setOf(MONDAY, FRIDAY)), item("Circular pendulum", days = setOf(MONDAY)))
        val t = today(plan)
        assertEquals(TodayStatus.REST_DAY, t.status)
        assertEquals(wednesday.plusDays(2) to 1, t.next)
        // Over the weekend and into the next week.
        assertEquals(LocalDate.of(2026, 12, 21) to 2, today(plan, date = LocalDate.of(2026, 12, 18)).next)
        // Only one day a week: the same weekday again.
        assertEquals(wednesday.plusDays(7), listOf(item(days = setOf(WEDNESDAY))).nextPlannedDay(wednesday))
    }

    @Test
    fun theWeekRunsFromMondayToSundayAlsoOverNewYear() {
        for (day in 28L..34L) { // Monday 28 December 2026 to Sunday 3 January 2027
            assertEquals(LocalDate.of(2026, 12, 28), mondayOf(LocalDate.of(2026, 12, 1).plusDays(day - 1)))
        }
        val plan = listOf(item(days = setOf(MONDAY, WEDNESDAY, FRIDAY)))
        val newYear = LocalDate.of(2027, 1, 1) // a Friday
        val week = weekStatus(
            newYear, plan,
            listOf(
                session(LocalDate.of(2026, 12, 28), set("09")),
                session(LocalDate.of(2026, 12, 29), set("09")), // not planned
                session(LocalDate.of(2026, 12, 30)), // nothing was counted
                session(LocalDate.of(2026, 12, 25), set("09")), // last week
            ),
        )
        assertEquals(MONDAY, week.days.first().first)
        assertEquals(
            listOf(
                DayStatus.DONE, DayStatus.DONE, DayStatus.PLANNED, DayStatus.REST, DayStatus.TODAY, DayStatus.REST,
                DayStatus.REST,
            ),
            week.days.map { it.second },
        )
        assertEquals(1, week.done)
        assertEquals(3, week.planned)
    }

    @Test
    fun minutesComeFromTypicalDurationsAndRests() {
        fun minutes(vararg left: Pair<PlanItem, Int>) =
            estimatedMinutes(left.toList(), catalog, bundle.policy.typical)
        // 3 sets of 10 circles at 3 s, with 2 rests of 45 s: exactly 180 s.
        assertEquals(3, minutes(item("Circular pendulum", sets = 3, reps = 10, rest = 45) to 3))
        // (4.0 + 3.87) / 2 s per rep: 10 reps and a rest, then 10 circles. 39.3 + 30 + 30 = 99.3 s.
        assertEquals(2, minutes(item(reps = 10) to 1, item("Circular pendulum", reps = 10) to 1))
        assertEquals(1, minutes(item(reps = 1) to 1))
        assertEquals(0, minutes(item() to 0))
    }

    @Test
    fun theProgramWeekOnlyShowsWhileTheProgramRuns() {
        fun week(start: LocalDate?, weeks: Int? = 12) =
            today(listOf(item()), profile = Profile(programStart = start, programWeeks = weeks)).programWeek
        assertEquals(1 to 12, week(wednesday))
        assertEquals(1 to 12, week(wednesday.minusDays(6)))
        assertEquals(2 to 12, week(wednesday.minusDays(7)))
        assertEquals(12 to 12, week(wednesday.minusDays(83)))
        assertNull(week(wednesday.minusDays(84)))
        assertNull(week(wednesday.plusDays(1)))
        assertNull(week(null))
        assertNull(week(wednesday, null))
    }

    // Starter plan

    @Test
    fun theShippedStarterPlanHasExactlyTheModelsExercises() {
        val plan = StarterPlan.parse(File("../app/src/main/assets/starter_plan.json").readText(), catalog)
        assertEquals(catalog.values.map { it.name }.toSet(), plan.map { it.exerciseName }.toSet())
        assertEquals(8, plan.size)
        for (item in plan) {
            assertTrue(StarterPlan.owns(item))
            assertEquals(listOf(1, 4, 30), listOf(item.sets, item.reps, item.restSec))
            assertNull(item.side)
            assertEquals(7, item.weekdays.size)
        }
        assertTrue(today(plan).starterPlan)
    }

    @Test
    fun weekdaysAndSidesAreRead() {
        val plan = StarterPlan.parse(
            """{"items":[{"exercise":"Shoulder flexion","side":"left","sets":2,"reps":5,"restSec":0,
               "weekdays":["MONDAY","FRIDAY"]}]}""", catalog,
        )
        assertEquals(setOf(MONDAY, FRIDAY), plan.single().weekdays)
        assertEquals("left", plan.single().side)
        assertEquals(emptyList(), StarterPlan.parse("""{"items":[]}""", catalog))
    }

    @Test
    fun badStarterPlansAreRefused() {
        fun item(name: String, sets: Int = 1) = """{"exercise":"$name","sets":$sets,"reps":4,"restSec":30}"""
        val bad = listOf(
            "", "{", "{}", """{"items":[${item("Squat")}]}""", """{"items":[${item("Shoulder flexion", 0)}]}""",
            """{"items":[${item("Shoulder flexion")},${item("Shoulder flexion")}]}""",
        )
        for (text in bad) assertFailsWith<IllegalArgumentException>(text) { StarterPlan.parse(text, catalog) }
    }
}
