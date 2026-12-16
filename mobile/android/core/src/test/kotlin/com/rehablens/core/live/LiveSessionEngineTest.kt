package com.rehablens.core.live

import com.rehablens.core.Contract
import com.rehablens.core.bundle.loadMvpBundle
import java.io.File
import kotlin.math.abs
import kotlin.math.hypot
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

private val bundle = loadMvpBundle(File("src/test/resources/final_mp_v1"))
private fun recording(id: String) = parseRecording(File("../replay/$id.json").readText())

/** Names whatever exercise the test asks for; the angle is plain geometry. Null: not sure of anything. */
private class TestModels(var exerciseId: String?) : SessionModels {
    private val geometry = ScriptedModels("01")
    override fun recognize(recWindow: FloatArray) =
        DoubleArray(16) { if (exerciseId == null) 1.0 / 16 else if (Contract.EXERCISES[it] == exerciseId) 0.9 else 0.1 / 15 }
    override fun angle(angWindow: FloatArray) = geometry.angle(angWindow)
}

/** A plan item by model ID. [anySide] accepts the other side as well. */
private fun planned(id: String, reps: Int = 4, sets: Int = 1, setsDone: Int = 0, anySide: Boolean = false) =
    bundle.catalog.getValue(id).let {
        PlannedExercise("plan-$id", it.name, it.side.takeUnless { anySide }, sets, reps, restSec = 10, setsDone)
    }

/** Exercise [id] picked from the list: no target, and the side is for the app to find. */
private fun picked(id: String) =
    PlannedExercise(null, bundle.catalog.getValue(id).name, side = null, sets = 1, reps = null, restSec = 0)

private class Run(models: SessionModels, plan: List<PlannedExercise>) {
    constructor(models: SessionModels, vararg plan: PlannedExercise) : this(models, plan.toList())

    val engine = LiveSessionEngine(bundle, models, SessionPlan(plan)).also { it.start() }
    val states = mutableListOf<SessionState>()
    val overlays = mutableListOf<OverlayFrame>()

    fun play(frames: List<PoseFrame>, offset: Long = 0): Run {
        for (f in frames) {
            engine.tick(f.t + offset)
            states += engine.state
            engine.onFrame(f.copy(t = f.t + offset))
            states += engine.state
            overlays += engine.overlay
        }
        return this
    }

    /** Each status once per stretch, in order. */
    val phases: List<SessionStatus>
        get() = states.map { it.status }.fold(emptyList()) { all, s -> if (all.lastOrNull() == s) all else all + s }
}

/** One thigh-and-shank pose of exercise 04, with the knee where [depth] says: 0 at rest, 1 at the far end. */
private fun lyingKnee(t: Long, depth: Double): PoseFrame {
    val lead = recording("exercise-04").frames.first { it.t >= 4_500 }
    val a = Math.toRadians(170 - 99 * depth)
    val w = lead.world!!.toMutableList()
    val hip = w[23]
    val knee = listOf(hip[0] - 0.42, hip[1], hip[2])
    w[25] = knee
    w[27] = listOf(knee[0] + 0.4 * kotlin.math.cos(a), knee[1] + 0.4 * kotlin.math.sin(a), knee[2])
    return lead.copy(t = t, world = w)
}

class LiveSessionEngineTest {
    @Test
    fun theAppKnowsExactlyTheSixteenCatalogExercises() {
        val exercises = exercisesFrom(bundle)
        assertEquals((1..16).map { "%02d".format(it) }, exercises.map { it.id })
        assertEquals(bundle.catalog.values.map { it.name }.toSet(), exercises.map { it.name }.toSet())
        assertEquals(8, exercises.map { it.name }.toSet().size)
        assertEquals(setOf("10", "11", "12", "14", "15", "16"), exercises.filter { !it.angleShown }.map { it.id }.toSet())
    }

    /** The main check: every dataset exercise is counted, and shows only what the policy allows. */
    @Test
    fun everyExerciseIsCountedOnTheSideThatMoves() {
        for (exercise in exercisesFrom(bundle)) {
            val id = exercise.id
            val run = Run(ScriptedModels(id), planned(id, anySide = true)).play(recording("exercise-$id").frames)
            assertEquals(SessionStatus.SET_COMPLETE, run.engine.state.status, "exercise $id: ${run.engine.state.repCount} reps")
            assertEquals(setOf(id), run.states.mapNotNull { it.exercise?.id }.toSet())

            val set = run.engine.result().sets.single()
            assertEquals(4, set.reps.size, "exercise $id")
            val tracking = run.states.filter { it.status.following }
            assertEquals(
                listOf(SessionStatus.GET_READY, SessionStatus.COUNTING, SessionStatus.GUIDED, SessionStatus.SET_COMPLETE),
                run.phases, "exercise $id",
            )
            assertEquals(0, set.incompleteReps, "exercise $id")
            assertEquals(exercise.angleShown, tracking.any { it.angle != null }, "exercise $id angle")
            assertEquals(exercise.angleShown, tracking.any { it.typicalRange != null }, "exercise $id range")
            assertEquals(exercise.angleShown, set.reps.all { it.rangeDeg != null }, "exercise $id rep range")
            assertTrue(set.cues.isEmpty(), "exercise $id is typical, but got ${set.cues}")
            assertTrue(run.overlays.any { it.guide != null }, "exercise $id has no guide")
        }
    }

    /** The recognizer mixes these up. It must never cost a rep or change the name. */
    @Test
    fun lookAlikesAndTheOtherSideNeverDisturbTheSelection() {
        for ((done, guessed) in listOf("01" to "02", "06" to "05", "01" to "05", "09" to "13", "16" to "12")) {
            val run = Run(TestModels(guessed), picked(done)).play(recording("exercise-$done").frames)
            assertEquals(4, run.engine.state.repCount, "$done taken for $guessed")
            assertEquals(done, run.engine.state.exercise?.id)
            assertTrue(run.states.none { it.different != null })
        }
    }

    @Test
    fun anUnsureModelChangesNothing() {
        assertEquals(4, Run(TestModels(null), picked("01")).play(recording("exercise-01").frames).engine.state.repCount)
    }

    @Test
    fun aBriefWrongGuessCostsNoRep() {
        // Wrong for 2.6 s at a time, with every rep ending inside one of those stretches somewhere.
        val frames = recording("exercise-01").frames
        for (shift in 0L..5_000L step 500) {
            val models = TestModels("01")
            val run = Run(models, picked("01"))
            for (f in frames) {
                models.exerciseId = if ((f.t + shift) % 5_000 < 2_600) "09" else "01"
                run.play(listOf(f))
            }
            assertEquals(4, run.engine.state.repCount, "shift $shift")
            assertTrue(run.states.none { it.different != null })
        }
    }

    @Test
    fun anotherMovementIsNotCountedUntilThePatientReturns() {
        val models = TestModels("09")
        // A knee bend, with shoulder flexion selected in the model's eyes and the knee selected by the patient.
        val knee = recording("exercise-01").frames
        val run = Run(models, picked("01")).play(knee)
        assertEquals("09", run.engine.state.different?.id)
        assertTrue(run.states.all { it.repCount == 0 })
        assertTrue(run.overlays.all { it.guide == null })
        models.exerciseId = "01"
        run.play(knee, offset = knee.last().t + 67)
        assertNull(run.engine.state.different)
        assertEquals(4, run.engine.state.repCount)
    }

    @Test
    fun countAnywayBelievesThePatient() {
        val frames = recording("exercise-01").frames
        val run = Run(TestModels("09"), planned("01", reps = 3, sets = 2), planned("04")).play(frames.filter { it.t < 8_000 })
        assertNotNull(run.engine.state.different)
        run.engine.countAnyway()
        run.play(frames.filter { it.t >= 8_000 })
        assertEquals(SessionStatus.SET_COMPLETE, run.engine.state.status)
        run.engine.finishRest()
        run.play(frames, offset = 40_000) // still believed in the next set of the same exercise
        assertEquals("plan-04", run.engine.state.next?.planned?.id)
        run.engine.finishRest()
        run.play(frames.filter { it.t < 8_000 }, offset = 80_000)
        assertNotNull(run.engine.state.different) // but not for another exercise
    }

    @Test
    fun aPlanForOneSideIgnoresTheOther() {
        val run = Run(TestModels("13"), planned("09")).play(recording("exercise-13").frames)
        assertEquals(0, run.engine.state.repCount)
        assertEquals("13", run.engine.state.different?.id)
    }

    /** Both legs doing the same thing at once is one rep, not two. */
    @Test
    fun bothSidesTogetherCountOnce() {
        val both = recording("exercise-01").frames.map { f ->
            val w = f.world!!.toMutableList()
            for (i in listOf(25, 27)) w[i + 1] = List(3) { w[24][it] + w[i][it] - w[23][it] }
            f.copy(world = w)
        }
        val run = Run(TestModels("01"), picked("01")).play(both)
        assertEquals(4, run.engine.state.repCount)
        assertEquals(1, run.states.mapNotNull { it.exercise }.toSet().size)
        run.engine.end()
        assertEquals(4, run.engine.result().sets.sumOf { it.reps.size })
    }

    @Test
    fun changingSidesInTheMiddleKeepsTwoCounts() {
        val run = Run(TestModels("01"), picked("01")).play(recording("exercise-01").frames)
        run.play(recording("exercise-05").frames, offset = 40_000)
        assertEquals("05", run.engine.state.exercise?.id)
        assertEquals(4, run.engine.state.repCount)
        run.engine.end()
        assertEquals(listOf("01" to 4, "05" to 4), run.engine.result().sets.map { it.exerciseId to it.reps.size })
    }

    /** What a stiff or careful patient does. The policy's own limits miss all of these. */
    @Test
    fun smallAndNotFullyReturnedRepsCount() {
        fun reps(pause: Double, depth: (Double) -> Double) =
            Run(TestModels("04"), picked("04")).play(
                (0L..22_000L step 67).map { t -> lyingKnee(t, ((t / 1000.0 - 3) / 4).let { if (it < pause) 0.0 else depth(it) }) },
            ).engine.state.repCount
        val bend = { u: Double -> 0.5 - 0.5 * kotlin.math.cos(2 * Math.PI * u) }
        assertEquals(4, reps(0.0) { if (it < 4) 0.35 * bend(it) else 0.0 }, "a third of the typical movement")
        // Comes back 60% of the way, then goes out again.
        val far = reps(0.0) { u -> if (u < 0.5) bend(u) else if (u < 4.0) 0.4 + 0.6 * bend(u) else 0.4 }
        assertEquals(4, far, "not fully returned")
        assertEquals(4, reps(0.0) { if (it < 4) bend(it) else 0.0 }, "slow and full: no rep counts twice")
    }

    @Test
    fun noiseAndFidgetingDoNotCount() {
        val random = java.util.Random(1)
        val frames = (0L..30_000L step 67).map {
            lyingKnee(it, 0.05 * random.nextGaussian() + 0.06 * kotlin.math.sin(it / 700.0)) // about 5 and 6 degrees
        }
        assertEquals(0, Run(TestModels("04"), picked("04")).play(frames).engine.state.repCount)
        for (exercise in exercisesFrom(bundle)) {
            val rest = recording("exercise-${exercise.id}").frames.filter { it.t < 4_500 }
            val run = Run(TestModels(exercise.id), picked(exercise.id))
            repeat(5) { run.play(rest, offset = it * 4_567L) }
            assertEquals(0, run.engine.state.repCount, "exercise ${exercise.id} at rest")
        }
    }

    @Test
    fun skippingGoesOnWithTheNextExercise() {
        val frames = recording("exercise-01").frames
        val run = Run(TestModels("01"), planned("01", sets = 2), planned("09")).play(frames.filter { it.t < 12_000 })
        assertTrue(run.engine.state.repCount in 1..3)
        run.engine.pause()
        run.engine.skipExercise()
        assertEquals(SessionStatus.GET_READY, run.engine.state.status)
        assertEquals("plan-09", run.engine.state.target.planned.id)
        assertEquals(0, run.engine.state.repCount)
        run.engine.skipExercise()
        assertEquals(SessionStatus.DONE, run.engine.state.status)
        assertFalse(run.engine.result().completed)
        assertEquals(listOf("01"), run.engine.result().sets.map { it.exerciseId })
    }

    /** When the patient reaches the end of a typical rep, the guide and the limb should meet. */
    @Test
    fun guideShowsWhereATypicalRepEnds() {
        for (exercise in exercisesFrom(bundle)) {
            val run = Run(ScriptedModels(exercise.id), picked(exercise.id)).play(recording("exercise-${exercise.id}").frames)
            val tip = exercise.chain.last()
            val distances = run.overlays.mapNotNull { o ->
                val g = o.guide ?: return@mapNotNull null
                val at = o.pose!![tip]!!
                val goals = g.path.ifEmpty { listOf(g.points.getValue(tip)) }
                goals.minOf { hypot(it.x - at.x, it.y - at.y) }
            }
            // Units are frame heights; the body is about 0.4 tall. The guide ignores perspective,
            // which matters most for a foot stretched toward the camera.
            assertTrue(distances.min() < 0.05, "exercise ${exercise.id}: nearest ${distances.min()}")
            if (exercise.id !in setOf("12", "16")) {
                assertTrue(distances.max() > 0.02, "exercise ${exercise.id}: the guide just copies the patient")
            }
        }
    }

    /** Beginning mid-rep must not produce a backwards range: hide it instead. Reps still count. */
    @Test
    fun startingMidRepHidesTheRangeInsteadOfShowingItBackwards() {
        var starts = 0
        var wrong = 0
        for (exercise in exercisesFrom(bundle).filter { it.angleShown }) {
            val frames = recording("exercise-${exercise.id}").frames
            val right = Run(ScriptedModels(exercise.id), picked(exercise.id)).play(frames).states.mapNotNull { it.typicalRange }.last()
            // The clip is at rest until 4.5 s. Later starts begin in the first rep.
            for (skip in 2000L..6000L step 200) {
                val run = Run(ScriptedModels(exercise.id), picked(exercise.id)).play(frames.filter { it.t >= skip })
                assertTrue(run.states.last().repCount >= 2,
                    "exercise ${exercise.id} from $skip: ${run.states.last().repCount} reps")
                starts++
                val flags = run.states.mapNotNull { it.activeCue?.id }.toSet()
                assertTrue(flags.isEmpty(), "exercise ${exercise.id} from $skip is typical, but got $flags")
                val shown = run.states.mapNotNull { it.typicalRange }.lastOrNull() ?: continue
                if (abs(shown.low - right.low) > 15 || abs(shown.high - right.high) > 15) {
                    wrong++
                    println("exercise ${exercise.id} from $skip: $shown instead of $right")
                }
            }
        }
        assertEquals(0, wrong, "wrong range after $wrong of $starts mid-rep starts")
    }

    /** The real recognizer is confident about an empty picture. The app must not believe it. */
    @Test
    fun nothingHappensWithoutABody() {
        val empty = recording("exercise-08").frames.map { it.copy(landmarks = emptyList(), world = null) }
        assertEquals(listOf(SessionStatus.GET_READY), Run(TestModels("09"), picked("08")).play(empty).phases)
        // Someone who leaves right after settling.
        val run = Run(TestModels("09"), picked("08")).play(recording("exercise-08").frames.filter { it.t < 1_300 })
        assertEquals(SessionStatus.COUNTING, run.engine.state.status)
        run.play(empty.filter { it.t >= 1_300 })
        assertTrue(run.states.all { it.different == null && it.repCount == 0 })
        assertEquals(SessionStatus.LOST_BODY, run.engine.state.status)
    }

    @Test
    fun lyingKneeBendGuideRaisesTheKneeAndKeepsTheFootOnTheBed() {
        for (id in listOf("04", "08")) {
            val chain = exercisesFrom(bundle).first { it.id == id }.chain
            val run = Run(ScriptedModels(id), picked(id)).play(recording("exercise-$id").frames)
            for (o in run.overlays) {
                val points = (o.guide ?: continue).points
                val (hip, knee, foot) = chain.map(points::getValue)
                assertTrue(abs(foot.y - hip.y) < 0.03, "exercise $id: foot leaves the bed")
                assertTrue(knee.y < hip.y - 0.03, "exercise $id: knee does not rise") // image y points down
            }
        }
    }

    @Test
    fun smallRangeGivesTheTypicalRangeCueOnTheRightJoint() {
        val run = Run(TestModels("01"), picked("01")).play(recording("small-range-01").frames)
        val cues = run.states.mapNotNull { it.activeCue }.distinct()
        assertEquals("below_typical", cues.first().id)
        assertEquals(LandmarkName.LEFT_KNEE, cues.first().joint)
        assertEquals("Smaller range than typical in our reference recordings.", cues.first().text)
        assertTrue(Regex("Moved \\d+°\\. Typical: 49–81°\\.").matches(cues.first().detail), cues.first().detail)
        assertTrue(run.overlays.any { it.problemJoint == LandmarkName.LEFT_KNEE })
    }

    /** Reps that turn around before half-way back are incomplete; clean ones never are (see the main check). */
    @Test
    fun turningBackEarlyGivesTheIncompleteReturnCue() {
        val run = Run(TestModels("04"), picked("04")).play((0L..16_000L step 67).map { lyingKnee(it, turningEarly(it)) })
        assertTrue(run.states.any { it.activeCue?.id == "incomplete_return" }, "${run.engine.state.repCount} reps")
        // None of them came back: nothing counts and nothing unlocks.
        assertTrue(run.states.all { it.repCount == 0 && it.status != SessionStatus.GUIDED })
        assertTrue(run.overlays.all { it.pose == null && it.guide == null })
        run.engine.end()
        val set = run.engine.result().sets.single()
        assertEquals(0, set.reps.size)
        assertTrue(set.incompleteReps >= 3, "${set.incompleteReps}")
    }

    /** Out to the end, then only between the end and a third of the way back. */
    private fun turningEarly(t: Long): Double {
        val s = (t - 4_500) / 1000.0
        return when {
            s < 0 -> 0.0
            s < 2 -> s / 2
            else -> 0.82 + 0.18 * kotlin.math.cos(Math.PI * (s - 2) / 1.5)
        }
    }

    /** The tip is needed for exercises without an angle too, because the rep doesn't count there either. */
    @Test
    fun incompleteRepsWithoutAnAngleAlsoGetTheTip() {
        val frames = recording("exercise-10").frames
        val far = frames.filter { it.t >= 4_500 }.maxBy { it.world!![15][0].let(::abs) }
        val rest = frames.first { it.t >= 4_000 }
        // The far third of the movement, again and again, without coming back.
        fun between(t: Long): PoseFrame {
            val d = turningEarly(t)
            return rest.copy(t = t, world = rest.world!!.zip(far.world!!) { a, b -> a.zip(b) { x, y -> x + d * (y - x) } })
        }
        val run = Run(TestModels("10"), picked("10")).play((0L..16_000L step 67).map(::between))
        assertTrue(run.states.any { it.activeCue?.id == "incomplete_return" })
        assertTrue(run.states.all { it.repCount == 0 })
    }

    /** The model's name for the movement is there from the first moment, and still nothing counts too early. */
    @Test
    fun walkingInAndSittingDownNeverCounts() {
        val run = Run(TestModels("01"), picked("01")).play(recording("walk-in-01").frames)
        val start = run.states.indexOfFirst { it.status != SessionStatus.GET_READY }
        val at = recording("walk-in-01").frames[start / 2].t
        assertTrue(at in 5_500..8_000, "ready at $at ms") // seated at 5.5 s, first rep at 10 s
        assertEquals(4, run.engine.state.repCount)
        assertEquals(1, run.states.map { it.repCount }.zipWithNext().maxOf { (a, b) -> b - a })
        assertEquals(0, run.engine.also { it.end() }.result().sets.single().incompleteReps)
    }

    @Test
    fun someoneWhoNeverHoldsStillCanBeginAfterEightSeconds() {
        val walking = recording("walk-in-01").frames.filter { it.t < 4_000 }
        val run = Run(TestModels(null), picked("01")).play(walking)
        assertEquals(listOf(SessionStatus.GET_READY), run.phases)
        run.play(walking, offset = 4_000L)
        run.play(walking, offset = 8_000L)
        assertEquals(listOf(SessionStatus.GET_READY, SessionStatus.COUNTING), run.phases)
    }

    /** Moving the arms while settling must not hold up a leg exercise. */
    @Test
    fun onlyTheSelectedLimbHasToHoldStill() {
        val rest = recording("exercise-01").frames.filter { it.t < 3_000 }
        val waving = rest.map { f ->
            val w = f.world!!.toMutableList()
            w[15] = List(3) { w[13][it] + if (it == 0) 0.25 * kotlin.math.sin(f.t / 200.0) else 0.1 }
            f.copy(world = w)
        }
        assertEquals(SessionStatus.COUNTING, Run(TestModels("01"), picked("01")).play(waving).engine.state.status)
        assertEquals(SessionStatus.GET_READY, Run(TestModels("09"), picked("09")).play(waving).engine.state.status)
    }

    @Test
    fun nothingStartsWithoutAVisibleLimb() {
        val hidden = recording("exercise-01").frames.map { f -> f.copy(landmarks = f.landmarks.map { it.copy(visibility = 0.2) }) }
        assertEquals(listOf(SessionStatus.GET_READY), Run(TestModels("01"), picked("01")).play(hidden).phases)
    }

    /** Before the first complete rep there is nothing to draw, in every clip and whatever the model says. */
    @Test
    fun theOverlayStaysEmptyUntilTheFirstCompleteRep() {
        for (exercise in exercisesFrom(bundle)) {
            for (models in listOf(ScriptedModels(exercise.id), TestModels(exercise.id))) {
                val engine = LiveSessionEngine(bundle, models, SessionPlan(listOf(picked(exercise.id)))).also { it.start() }
                var drawn = 0
                for (f in recording("exercise-${exercise.id}").frames) {
                    engine.tick(f.t)
                    engine.onFrame(f)
                    if (engine.state.repCount == 0) {
                        assertNull(engine.overlay.pose, "exercise ${exercise.id} at ${f.t}")
                        assertNull(engine.overlay.guide, "exercise ${exercise.id} at ${f.t}")
                        assertNull(engine.state.angle, "exercise ${exercise.id} at ${f.t}")
                    } else {
                        assertNotNull(engine.overlay.pose, "exercise ${exercise.id} at ${f.t}")
                        drawn++
                    }
                }
                assertTrue(drawn > 0, "exercise ${exercise.id}")
            }
        }
    }

    /** The overlay is earned once per exercise, and kept in its next set. */
    @Test
    fun theOverlayIsRememberedPerExercise() {
        val models = TestModels("01")
        val first = recording("exercise-01").frames
        val run = Run(models, planned("01", sets = 2), planned("09")).play(first)
        run.engine.finishRest()
        run.states.clear()
        run.play(first, offset = 40_000)
        assertEquals(listOf(SessionStatus.GET_READY, SessionStatus.GUIDED, SessionStatus.SET_COMPLETE), run.phases)
        run.engine.finishRest()
        models.exerciseId = "09"
        run.states.clear()
        run.play(recording("exercise-09").frames, offset = 80_000)
        assertEquals(
            listOf(SessionStatus.GET_READY, SessionStatus.COUNTING, SessionStatus.GUIDED, SessionStatus.SET_COMPLETE),
            run.phases,
        )
    }

    @Test
    fun aLateStartIsLearnedFromHoldingStill() {
        // Begins at the far end of the movement, so the counter runs backwards. Then a 4 s hold at rest.
        val end = 20_000L
        fun depth(t: Long): Double {
            val s = t / 1000.0
            return when {
                s < 12 -> 0.5 + 0.5 * kotlin.math.cos(Math.PI * s / 1.5) // never still for a second
                s < 13.5 -> 0.5 + 0.5 * kotlin.math.cos(Math.PI * s / 1.5)
                s < 17.5 -> 0.0
                else -> 0.5 - 0.5 * kotlin.math.cos(Math.PI * (s - 17.5) / 1.5)
            }
        }
        val run = Run(TestModels("04"), picked("04")).play((0L..end step 67).map { lyingKnee(it, depth(it)) })
        assertTrue(run.states.any { it.needsStart }, "never asked to hold still: ${run.phases}")
        val firstRange = run.states.indexOfFirst { it.typicalRange != null }
        assertTrue(firstRange >= 0, "never learned")
        assertTrue(run.states.take(firstRange).any { it.needsStart })
        assertFalse(run.engine.state.needsStart)
        val right = Run(TestModels("04"), picked("04")).play((0L..9_000L step 67).map { lyingKnee(it, if (it < 4_000) 0.0 else depth(it + 13_500)) })
            .states.mapNotNull { it.typicalRange }.last()
        val shown = run.states[firstRange].typicalRange!!
        assertTrue(abs(shown.low - right.low) < 8 && abs(shown.high - right.high) < 8, "$shown instead of $right")
        assertTrue(run.overlays.any { it.guide != null })
        assertTrue(run.states.none { it.activeCue != null }) // the counter's own start is still wrong
    }

    @Test
    fun fastRepsGiveTheTooFastCueAtMostEveryTenSeconds() {
        val run = Run(TestModels("09"), picked("09")).play(recording("too-fast-09").frames)
        assertEquals(setOf("too_fast"), run.states.mapNotNull { it.activeCue?.id }.toSet())
        assertEquals(1, run.engine.state.cueSerial)
    }

    @Test
    fun leavingTheFramePausesCountingAndSkipsTheUnseenRep() {
        val run = Run(TestModels("01"), picked("01")).play(recording("out-of-frame-01").frames)
        val lost = run.states.filter { it.status == SessionStatus.LOST_BODY }
        assertTrue(lost.isNotEmpty())
        assertTrue(lost.all { it.activeCue == null && it.angle == null })
        assertEquals(SessionStatus.GUIDED, run.engine.state.status)
        assertTrue(run.overlays.any { it.dimmed && it.pose != null && it.guide == null })
        assertEquals(3, run.engine.state.repCount) // the Python reference also counts 3
        assertEquals(1, run.states.map { it.repCount }.zipWithNext().maxOf { (a, b) -> b - a })
    }

    @Test
    fun onlyTheWorkingLimbMustBeVisible() {
        // Seated arm exercise with the legs out of view.
        val frames = recording("exercise-09").frames.map { f ->
            f.copy(landmarks = f.landmarks.mapIndexed { i, l -> if (i >= 25) l.copy(visibility = 0.1) else l })
        }
        val run = Run(TestModels("09"), picked("09")).play(frames)
        assertTrue(run.states.none { it.status == SessionStatus.LOST_BODY })
        assertEquals(4, run.engine.state.repCount)
    }

    @Test
    fun tiltStopsAnglesAndCounting() {
        val run = Run(TestModels("09"), picked("09"))
        run.engine.setTilted(true)
        run.play(recording("exercise-09").frames)
        assertTrue(run.engine.state.tilted)
        assertEquals(0, run.engine.state.repCount)
        assertTrue(run.states.none { it.angle != null })
        assertTrue(run.overlays.none { it.guide != null })
    }

    @Test
    fun thirtyFpsCameraGivesTheSameCountAsFifteen() {
        val frames = recording("exercise-04").frames
        val doubled = frames.zipWithNext().flatMap { (a, b) -> listOf(a, a.copy(t = (a.t + b.t) / 2)) } + frames.last()
        assertEquals(4, Run(TestModels("04"), picked("04")).play(doubled).engine.state.repCount)
    }

    @Test
    fun theRestLeadsToTheNextExercise() {
        val models = TestModels("01")
        val first = recording("exercise-01").frames
        val run = Run(models, planned("01"), planned("16")).play(first)
        assertEquals(SessionStatus.SET_COMPLETE, run.engine.state.status)
        assertEquals("plan-16" to 1, run.engine.state.next?.let { it.planned.id to it.set })
        var now = first.last().t
        repeat(10) { now += 1000; run.engine.tick(now) }
        assertEquals(SessionStatus.GET_READY, run.engine.state.status)
        assertEquals("plan-16", run.engine.state.target.planned.id)
        models.exerciseId = "16"
        run.play(recording("exercise-16").frames, offset = now + 10)
        run.engine.tick(now + 1_000_000)
        assertEquals(SessionStatus.DONE, run.engine.state.status)
        assertTrue(run.engine.result().completed)
        assertEquals(listOf("01", "16"), run.engine.result().sets.map { it.exerciseId })
    }

    @Test
    fun pauseStopsEverythingAndKeepsTheCount() {
        val frames = recording("exercise-01").frames
        val run = Run(TestModels("01"), picked("01")).play(frames.filter { it.t < 18_500 })
        val before = run.engine.state.repCount
        assertEquals(2, before)
        run.engine.pause()
        run.play(frames.filter { it.t >= 18_500 })
        assertEquals(SessionStatus.PAUSED, run.engine.state.status)
        assertEquals(before, run.engine.state.repCount)
        assertNull(run.engine.overlay.pose)
        run.engine.resume()
        assertEquals(SessionStatus.GET_READY, run.engine.state.status)
        assertEquals(before, run.engine.state.repCount)
        run.engine.end()
        run.engine.end()
        assertEquals(listOf(2), run.engine.result().sets.map { it.reps.size })
    }

    @Test
    fun pausingTheRestKeepsTheTimer() {
        val frames = recording("exercise-01").frames
        val run = Run(TestModels("01"), planned("01", sets = 2)).play(frames)
        val left = run.engine.state.secondsLeft
        run.engine.pause()
        run.engine.tick(frames.last().t + 60_000)
        run.engine.resume()
        assertEquals(SessionStatus.SET_COMPLETE, run.engine.state.status)
        assertEquals(left, run.engine.state.secondsLeft)
    }

    @Test
    fun thePlanIsWorkedThroughInOrder() {
        val models = TestModels("01")
        val run = Run(
            models, planned("04", setsDone = 1), planned("01", sets = 2, setsDone = 1), planned("09", reps = 3),
            planned("12", anySide = true),
        )
        var offset = 0L
        fun perform(id: String) {
            models.exerciseId = id
            val frames = recording("exercise-$id").frames
            run.play(frames, offset)
            offset += frames.last().t + 1_000
            assertEquals(SessionStatus.SET_COMPLETE, run.engine.state.status, id)
            run.engine.finishRest()
        }
        assertEquals("plan-01" to 2, run.engine.state.target.let { it.planned.id to it.set })
        perform("01")
        perform("09")
        perform("16") // either side counts
        assertEquals(SessionStatus.DONE, run.engine.state.status)
        assertTrue(run.engine.result().completed)
        assertEquals(
            listOf(listOf("01", "plan-01", 1, 4, 4), listOf("09", "plan-09", 0, 3, 3), listOf("16", "plan-12", 0, 4, 4)),
            run.engine.result().sets.map { listOf(it.exerciseId, it.planItemId, it.setIndex, it.targetReps, it.reps.size) },
        )
    }

    @Test
    fun aPickedExerciseRunsUntilThePatientEndsIt() {
        val run = Run(TestModels("01"), picked("01")).play(recording("exercise-01").frames)
        assertEquals(SessionStatus.GUIDED, run.engine.state.status)
        run.engine.end()
        assertTrue(run.engine.result().completed)
        assertNull(run.engine.result().sets.single().targetReps)
    }

    @Test
    fun cameraStallCountsAsLostBody() {
        val run = Run(TestModels("01"), picked("01")).play(recording("exercise-01").frames.filter { it.t < 6_000 })
        run.engine.tick(6_500)
        run.engine.tick(7_600)
        assertEquals(SessionStatus.LOST_BODY, run.engine.state.status)
    }

    @Test
    fun darkPictureAsksForLightAfterASecond() {
        val dark = recording("exercise-01").frames.take(30).map { it.copy(luma = 20.0) }
        val run = Run(TestModels("01"), picked("01")).play(dark.take(10))
        assertFalse(run.engine.state.needsLight)
        run.play(dark.drop(10))
        assertTrue(run.engine.state.needsLight)
    }

    @Test
    fun typicalRangeIsInTheAnglesPatientsSee() {
        val run = Run(TestModels("09"), picked("09")).play(recording("exercise-09").frames)
        val range = assertNotNull(run.engine.state.typicalRange)
        // The same from the first rep to the last: it must not wander while the patient moves.
        assertEquals(1, run.states.mapNotNull { it.typicalRange }.distinct().size)
        // Starts near 12° of flexion; typical reps add 105 to 145°.
        assertTrue(abs(range.low - 117) < 8 && abs(range.high - 157) < 8, "$range")
    }
}
