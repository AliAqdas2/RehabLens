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

/** Names whatever exercise the test asks for; the angle is plain geometry. */
private class TestModels(var exerciseId: String?) : SessionModels {
    private val geometry = ScriptedModels("01")
    override fun recognize(recWindow: FloatArray) =
        DoubleArray(16) { if (Contract.EXERCISES[it] == exerciseId) 0.9 else 0.05 }
    override fun angle(angWindow: FloatArray) = geometry.angle(angWindow)
}

/** A plan item by model ID. [anySide] accepts the other side as well. */
private fun planned(id: String, reps: Int = 4, sets: Int = 1, setsDone: Int = 0, anySide: Boolean = false) =
    bundle.catalog.getValue(id).let {
        PlannedExercise("plan-$id", it.name, it.side.takeUnless { anySide }, sets, reps, restSec = 10, setsDone)
    }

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

    /** The main check: every dataset exercise is named, counted, and shows only what the policy allows. */
    @Test
    fun everyExerciseIsCountedIncludingRepsDoneWhileDetecting() {
        for (exercise in exercisesFrom(bundle)) {
            val id = exercise.id
            val run = Run(ScriptedModels(id), planned(id)).play(recording("exercise-$id").frames)
            assertEquals(SessionStatus.SET_COMPLETE, run.engine.state.status, "exercise $id: ${run.engine.state.repCount} reps")
            assertEquals(id, run.engine.state.exercise?.id)

            val set = run.engine.result().sets.single()
            assertEquals(4, set.reps.size, "exercise $id")
            val tracking = run.states.filter { it.status.following }
            assertEquals(
                listOf(
                    SessionStatus.GET_READY, SessionStatus.DETECTING, SessionStatus.COUNTING, SessionStatus.GUIDED,
                    SessionStatus.SET_COMPLETE,
                ),
                run.phases, "exercise $id",
            )
            assertEquals(0, set.incompleteReps, "exercise $id")
            assertTrue(run.states.none { it.status == SessionStatus.LOST_BODY }, "exercise $id")

            assertEquals(exercise.angleShown, tracking.any { it.angle != null }, "exercise $id angle")
            assertEquals(exercise.angleShown, tracking.any { it.typicalRange != null }, "exercise $id range")
            assertEquals(exercise.angleShown, set.reps.all { it.rangeDeg != null }, "exercise $id rep range")
            assertTrue(set.cues.isEmpty(), "exercise $id is typical, but got ${set.cues}")
            assertTrue(run.overlays.any { it.guide != null }, "exercise $id has no guide")
        }
    }

    /** When the patient reaches the end of a typical rep, the guide and the limb should meet. */
    @Test
    fun guideShowsWhereATypicalRepEnds() {
        for (exercise in exercisesFrom(bundle)) {
            val run = Run(ScriptedModels(exercise.id)).play(recording("exercise-${exercise.id}").frames)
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
            val right = Run(ScriptedModels(exercise.id)).play(frames).states.mapNotNull { it.typicalRange }.last()
            // The clip is at rest until 4.5 s. Later starts begin in the first rep.
            for (skip in 2000L..6000L step 200) {
                val run = Run(ScriptedModels(exercise.id)).play(frames.filter { it.t >= skip })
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
    fun nothingIsRecognizedWithoutABody() {
        val empty = recording("exercise-08").frames.map { it.copy(landmarks = emptyList(), world = null) }
        assertEquals(listOf(SessionStatus.GET_READY), Run(TestModels("08")).play(empty).phases)
        // Someone who leaves right after settling.
        val run = Run(TestModels("08")).play(recording("exercise-08").frames.filter { it.t < 1_300 })
        assertEquals(SessionStatus.DETECTING, run.engine.state.status)
        run.play(empty.filter { it.t >= 1_300 })
        assertTrue(run.states.all { it.exercise == null && it.repCount == 0 })
        assertEquals(SessionStatus.LOST_BODY, run.engine.state.status)
    }

    @Test
    fun lyingKneeBendGuideRaisesTheKneeAndKeepsTheFootOnTheBed() {
        for (id in listOf("04", "08")) {
            val chain = exercisesFrom(bundle).first { it.id == id }.chain
            val run = Run(ScriptedModels(id)).play(recording("exercise-$id").frames)
            for (o in run.overlays) {
                val points = (o.guide ?: continue).points
                val (hip, knee, foot) = chain.map(points::getValue)
                assertTrue(abs(foot.y - hip.y) < 0.03, "exercise $id: foot leaves the bed")
                assertTrue(knee.y < hip.y - 0.03, "exercise $id: knee does not rise") // image y points down
            }
        }
    }

    @Test
    fun repsDuringDetectionAreCaughtUpOnce() {
        // Recognition takes 15 s here, about two reps in.
        val run = Run(ScriptedModels("01", delaySteps = 225)).play(recording("exercise-01").frames)
        val counts = run.states.map { it.repCount }
        val jump = counts.zipWithNext().maxOf { (a, b) -> b - a }
        assertTrue(jump >= 2, "caught up $jump")
        assertEquals(4, counts.last())
    }

    @Test
    fun lowConfidenceKeepsTheExerciseAndItsCount() {
        val models = TestModels("01")
        val frames = recording("exercise-01").frames
        val run = Run(models).play(frames.filter { it.t < 14_000 })
        val before = run.engine.state.repCount
        assertTrue(before >= 1)
        models.exerciseId = null
        run.play(frames.filter { it.t >= 14_000 })
        assertEquals("01", run.engine.state.exercise?.id)
        assertEquals(4, run.engine.state.repCount)
    }

    @Test
    fun aBriefWrongGuessIsIgnoredButAHeldOneSwitches() {
        val models = TestModels("01")
        val frames = recording("exercise-01").frames
        val run = Run(models).play(frames.filter { it.t < 10_000 })
        models.exerciseId = "05"
        run.play(frames.filter { it.t in 10_000..12_500 }) // 1 s to become stable, then under 3 s
        assertEquals("01", run.engine.state.exercise?.id)
        models.exerciseId = "01"
        run.play(frames.filter { it.t > 12_500 })
        assertTrue(run.states.mapNotNull { it.exercise?.id }.toSet() == setOf("01"))
        assertEquals(4, run.engine.state.repCount)
    }

    @Test
    fun switchingExerciseKeepsSeparateCounts() {
        val models = TestModels("01")
        val first = recording("exercise-01").frames
        val run = Run(models, planned("01", reps = 10), planned("09", reps = 10)).play(first)
        models.exerciseId = "09"
        val second = recording("exercise-09").frames
        run.play(second, offset = first.last().t + 67)
        assertEquals("09", run.engine.state.exercise?.id)
        assertEquals(4, run.engine.state.repCount)
        run.engine.end()
        assertEquals(listOf("01" to 4, "09" to 4), run.engine.result().sets.map { it.exerciseId to it.reps.size })
        assertFalse(run.engine.result().completed)
    }

    @Test
    fun smallRangeGivesTheTypicalRangeCueOnTheRightJoint() {
        val run = Run(TestModels("01")).play(recording("small-range-01").frames)
        val cues = run.states.mapNotNull { it.activeCue }.distinct()
        assertEquals("below_typical", cues.first().id)
        assertEquals(LandmarkName.LEFT_KNEE, cues.first().joint)
        assertEquals("Smaller range than typical in our reference recordings.", cues.first().text)
        assertTrue(Regex("Moved \\d+°\\. Typical: 49–81°\\.").matches(cues.first().detail), cues.first().detail)
        assertTrue(run.overlays.any { it.problemJoint == LandmarkName.LEFT_KNEE })
    }

    /** Reps that turn around half-way back are incomplete; clean ones never are (see the main check). */
    @Test
    fun turningBackEarlyGivesTheIncompleteReturnCue() {
        val run = Run(TestModels("04")).play((0L..16_000L step 67).map { lyingKnee(it, turningEarly(it)) })
        assertTrue(run.states.any { it.activeCue?.id == "incomplete_return" }, "${run.engine.state.repCount} reps")
        // None of them came back: nothing counts and nothing unlocks.
        assertTrue(run.states.all { it.repCount == 0 && it.status != SessionStatus.GUIDED })
        assertTrue(run.overlays.all { it.pose == null && it.guide == null })
        run.engine.end()
        val set = run.engine.result().sets.single()
        assertEquals(0, set.reps.size)
        assertTrue(set.incompleteReps >= 3, "${set.incompleteReps}")
    }

    /** Out to the end, then only between the end and about half-way back. */
    private fun turningEarly(t: Long): Double {
        val s = (t - 4_500) / 1000.0
        return when {
            s < 0 -> 0.0
            s < 2 -> s / 2
            else -> 0.75 + 0.25 * kotlin.math.cos(Math.PI * (s - 2) / 1.5)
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
        val run = Run(TestModels("10")).play((0L..16_000L step 67).map(::between))
        assertTrue(run.states.any { it.activeCue?.id == "incomplete_return" })
        assertTrue(run.states.all { it.repCount == 0 })
    }

    /** The model's name for the movement is there from the first moment, and still nothing counts too early. */
    @Test
    fun walkingInAndSittingDownNeverCounts() {
        val run = Run(TestModels("01")).play(recording("walk-in-01").frames)
        val start = run.states.indexOfFirst { it.status != SessionStatus.GET_READY }
        val at = recording("walk-in-01").frames[start / 2].t
        assertTrue(at in 5_500..8_000, "ready at $at ms") // seated at 5.5 s, first rep at 10 s
        assertEquals(4, run.engine.state.repCount)
        assertEquals(1, run.states.map { it.repCount }.zipWithNext().maxOf { (a, b) -> b - a })
        assertEquals(0, run.engine.also { it.end() }.result().sets.single().incompleteReps)
    }

    @Test
    fun someoneWhoNeverHoldsStillCanBeginAfterTenSeconds() {
        val walking = recording("walk-in-01").frames.filter { it.t < 4_000 }
        val run = Run(TestModels(null))
        repeat(2) { run.play(walking, offset = it * 4_000L) }
        assertEquals(listOf(SessionStatus.GET_READY), run.phases)
        repeat(2) { run.play(walking, offset = (it + 2) * 4_000L) }
        assertEquals(listOf(SessionStatus.GET_READY, SessionStatus.DETECTING), run.phases)
    }

    @Test
    fun nothingStartsWithoutAVisibleLimb() {
        val hidden = recording("exercise-01").frames.map { f -> f.copy(landmarks = f.landmarks.map { it.copy(visibility = 0.2) }) }
        assertEquals(listOf(SessionStatus.GET_READY), Run(TestModels("01")).play(hidden).phases)
    }

    /** Before the first complete rep there is nothing to draw, in every clip and whatever the model says. */
    @Test
    fun theOverlayStaysEmptyUntilTheFirstCompleteRep() {
        for (exercise in exercisesFrom(bundle)) {
            for (models in listOf(ScriptedModels(exercise.id), TestModels(exercise.id))) {
                val engine = LiveSessionEngine(bundle, models, SessionPlan()).also { it.start() }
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

    /** The overlay is earned once per exercise, and kept through a lost body, a pause and the next set. */
    @Test
    fun theOverlayIsRememberedPerExercise() {
        val models = TestModels("01")
        val first = recording("exercise-01").frames
        val run = Run(models, planned("01", sets = 2), planned("09")).play(first)
        run.engine.finishRest()
        var offset = first.last().t + 1_000
        run.states.clear()
        run.play(first.filter { it.t < 9_000 }, offset)
        assertEquals(listOf(SessionStatus.GET_READY, SessionStatus.DETECTING, SessionStatus.GUIDED), run.phases)
        assertNotNull(run.engine.overlay.pose)
        assertEquals(0, run.engine.state.repCount)

        models.exerciseId = "09"
        offset += 10_000
        run.states.clear()
        run.play(recording("exercise-09").frames, offset)
        assertEquals(
            listOf(SessionStatus.GUIDED, SessionStatus.COUNTING, SessionStatus.GUIDED, SessionStatus.SET_COMPLETE),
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
        val run = Run(TestModels("04")).play((0L..end step 67).map { lyingKnee(it, depth(it)) })
        assertTrue(run.states.any { it.needsStart }, "never asked to hold still: ${run.phases}")
        val firstRange = run.states.indexOfFirst { it.typicalRange != null }
        assertTrue(firstRange >= 0, "never learned")
        assertTrue(run.states.take(firstRange).any { it.needsStart })
        assertFalse(run.engine.state.needsStart)
        val right = Run(TestModels("04")).play((0L..9_000L step 67).map { lyingKnee(it, if (it < 4_000) 0.0 else depth(it + 13_500)) })
            .states.mapNotNull { it.typicalRange }.last()
        val shown = run.states[firstRange].typicalRange!!
        assertTrue(abs(shown.low - right.low) < 8 && abs(shown.high - right.high) < 8, "$shown instead of $right")
        assertTrue(run.overlays.any { it.guide != null })
        assertTrue(run.states.none { it.activeCue != null }) // the counter's own start is still wrong
    }

    @Test
    fun fastRepsGiveTheTooFastCueAtMostEveryTenSeconds() {
        val run = Run(TestModels("09")).play(recording("too-fast-09").frames)
        assertEquals(setOf("too_fast"), run.states.mapNotNull { it.activeCue?.id }.toSet())
        assertEquals(1, run.engine.state.cueSerial)
    }

    @Test
    fun leavingTheFramePausesCountingAndSkipsTheUnseenRep() {
        val run = Run(TestModels("01")).play(recording("out-of-frame-01").frames)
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
        val run = Run(TestModels("09")).play(frames)
        assertTrue(run.states.none { it.status == SessionStatus.LOST_BODY })
        assertEquals(4, run.engine.state.repCount)
    }

    @Test
    fun tiltStopsAnglesAndCounting() {
        val run = Run(TestModels("09"))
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
        assertEquals(4, Run(TestModels("04")).play(doubled).engine.state.repCount)
    }

    @Test
    fun restThenNextSetMayBeAnotherExercise() {
        val models = TestModels("01")
        val first = recording("exercise-01").frames
        val run = Run(models, planned("01"), planned("16")).play(first)
        assertEquals(SessionStatus.SET_COMPLETE, run.engine.state.status)
        assertEquals("plan-16" to 1, run.engine.state.next?.let { it.planned.id to it.set })
        var now = first.last().t
        repeat(10) { now += 1000; run.engine.tick(now) }
        assertEquals(SessionStatus.GET_READY, run.engine.state.status)
        assertNull(run.engine.state.exercise)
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
        val run = Run(TestModels("01")).play(frames.filter { it.t < 18_500 })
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

    /** Three planned exercises, one extra, and one done on the wrong side. */
    @Test
    fun everyExerciseGetsItsOwnTarget() {
        val models = TestModels("01")
        val run = Run(models, planned("01", sets = 2, setsDone = 1), planned("09", reps = 3), planned("12", anySide = true))
        var offset = 0L
        fun perform(id: String): SessionState {
            models.exerciseId = id
            run.states.clear()
            val frames = recording("exercise-$id").frames
            run.play(frames, offset)
            offset += frames.last().t + 1_000
            return run.states.last { it.exercise?.id == id && it.status.following }
        }

        val knee = perform("01")
        assertEquals(Triple("plan-01", 2, 2), knee.target!!.let { Triple(it.planned.id, it.set, it.sets) })
        assertNull(knee.extra)
        assertEquals("plan-09", run.engine.state.next?.planned?.id)
        run.engine.finishRest()

        val extra = perform("03")
        assertNull(extra.target)
        assertEquals(ExtraReason.NOT_PLANNED, extra.extra)
        assertEquals(4, extra.repCount)

        val wrongSide = perform("13")
        assertNull(wrongSide.target)
        assertEquals(ExtraReason.OTHER_SIDE, wrongSide.extra)
        assertEquals(
            "This looks like the other side. Your plan says Shoulder flexion, left.", wrongSide.otherSideText,
        )
        assertEquals(4, wrongSide.repCount)

        assertNull(perform("09").otherSideText)
        assertEquals(SessionStatus.SET_COMPLETE, run.engine.state.status)
        assertEquals(3, run.engine.state.repCount)
        assertEquals("plan-12", run.engine.state.next?.planned?.id)
        run.engine.finishRest()

        assertEquals("plan-12", perform("16").target?.planned?.id) // either side counts
        assertEquals(SessionStatus.SET_COMPLETE, run.engine.state.status)
        assertNull(run.engine.state.next)
        run.engine.finishRest()
        assertEquals(SessionStatus.DONE, run.engine.state.status)
        val result = run.engine.result()
        assertTrue(result.completed)
        assertEquals(
            setOf(
                listOf("01", "plan-01", 1, 4, 4), listOf("09", "plan-09", 0, 3, 3), listOf("16", "plan-12", 0, 4, 4),
                listOf("03", null, 0, null, 4), listOf("13", null, 0, null, 4),
            ),
            result.sets.map { listOf(it.exerciseId, it.planItemId, it.setIndex, it.targetReps, it.reps.size) }.toSet(),
        )
        assertEquals(5, result.sets.size)
    }

    @Test
    fun anOpenSetGoesOnAfterAnotherExerciseWasFinished() {
        val models = TestModels("01")
        val knee = recording("exercise-01").frames
        val arm = recording("exercise-09").frames
        val run = Run(models, planned("01", reps = 6), planned("09")).play(knee)
        models.exerciseId = "09"
        run.play(arm, offset = 40_000)
        assertEquals(SessionStatus.SET_COMPLETE, run.engine.state.status)
        assertEquals("plan-01" to 1, run.engine.state.next?.let { it.planned.id to it.set })
        run.engine.finishRest()
        models.exerciseId = "01"
        run.play(knee, offset = 90_000)
        assertTrue(run.engine.result().completed)
        assertEquals(listOf("09" to 4, "01" to 6), run.engine.result().sets.map { it.exerciseId to it.reps.size })
    }

    @Test
    fun finishedAndMissingPlansCountWithoutATarget() {
        val frames = recording("exercise-01").frames
        val done = Run(TestModels("01"), planned("01", sets = 2, setsDone = 2)).play(frames)
        assertEquals(ExtraReason.SETS_DONE, done.engine.state.extra)
        val none = Run(TestModels("01")).play(frames)
        assertEquals(ExtraReason.NO_PLAN, none.engine.state.extra)
        for (run in listOf(done, none)) {
            assertEquals(4, run.engine.state.repCount)
            assertEquals(SessionStatus.GUIDED, run.engine.state.status) // runs until the patient ends it
            run.engine.end()
            assertTrue(run.engine.result().completed)
        }
    }

    @Test
    fun cameraStallCountsAsLostBody() {
        val run = Run(TestModels("01")).play(recording("exercise-01").frames.filter { it.t < 6_000 })
        run.engine.tick(6_500)
        run.engine.tick(7_600)
        assertEquals(SessionStatus.LOST_BODY, run.engine.state.status)
    }

    @Test
    fun darkPictureAsksForLightAfterASecond() {
        val dark = recording("exercise-01").frames.take(30).map { it.copy(luma = 20.0) }
        val run = Run(TestModels("01")).play(dark.take(10))
        assertFalse(run.engine.state.needsLight)
        run.play(dark.drop(10))
        assertTrue(run.engine.state.needsLight)
    }

    @Test
    fun typicalRangeIsInTheAnglesPatientsSee() {
        val run = Run(TestModels("09")).play(recording("exercise-09").frames)
        val range = assertNotNull(run.engine.state.typicalRange)
        // The same from the first rep to the last: it must not wander while the patient moves.
        assertEquals(1, run.states.mapNotNull { it.typicalRange }.distinct().size)
        // Starts near 12° of flexion; typical reps add 105 to 145°.
        assertTrue(abs(range.low - 117) < 8 && abs(range.high - 157) < 8, "$range")
    }
}
