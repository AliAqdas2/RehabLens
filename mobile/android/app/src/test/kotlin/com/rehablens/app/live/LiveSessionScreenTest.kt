package com.rehablens.app.live

import com.rehablens.app.design.RehabTheme
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.assertHasClickAction
import androidx.compose.ui.test.assertHeightIsAtLeast
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertWidthIsAtLeast
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.compose.ui.unit.dp
import com.github.takahirom.roborazzi.captureRoboImage
import com.rehablens.core.bundle.loadMvpBundle
import com.rehablens.core.live.LiveSessionEngine
import com.rehablens.core.live.OverlayFrame
import com.rehablens.core.live.PlannedExercise
import com.rehablens.core.live.RepResult
import com.rehablens.core.live.ScriptedModels
import com.rehablens.core.live.SessionPlan
import com.rehablens.core.live.SessionResult
import com.rehablens.core.live.SessionState
import com.rehablens.core.live.SessionStatus
import com.rehablens.core.live.SetResult
import com.rehablens.core.live.exercisesFrom
import com.rehablens.core.live.parseRecording
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.ParameterizedRobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import java.io.File

/**
 * States come from the real engine playing synthetic recordings.
 * Snapshots live in src/test/snapshots. Update with `./gradlew :app:recordRoborazziDebug`.
 */
@RunWith(ParameterizedRobolectricTestRunner::class)
@Config(sdk = [35], application = android.app.Application::class)
class LiveSessionScreenTest(private val size: String) {
    @get:Rule
    val compose = createComposeRule()

    private val bundle = loadMvpBundle(File("../core/src/test/resources/final_mp_v1"))

    /** [guess] is what the recognizer says. By default it is right. */
    private fun engine(recording: String, plan: SessionPlan, guess: String? = null, until: (LiveSessionEngine) -> Boolean): LiveSessionEngine {
        val clip = parseRecording(File("../replay/$recording.json").readText())
        val engine = LiveSessionEngine(bundle, ScriptedModels(guess ?: clip.exerciseId), plan)
        engine.start()
        for (f in clip.frames) {
            engine.tick(f.t)
            engine.onFrame(f)
            if (until(engine)) return engine
        }
        error("$recording never reached the wanted moment")
    }

    private fun planned(id: String, reps: Int = 4, sets: Int = 2, setsDone: Int = 0) = bundle.catalog.getValue(id).let {
        PlannedExercise("plan-$id", it.name, it.side, sets, reps, restSec = 45, setsDone)
    }

    private fun picked(id: String) =
        SessionPlan(listOf(PlannedExercise(null, bundle.catalog.getValue(id).name, null, sets = 1, reps = null, restSec = 0)))

    private fun content(screen: @Composable () -> Unit) {
        RuntimeEnvironment.setQualifiers("$size-port-mdpi")
        compose.setContent { RehabTheme(live = true) { screen() } }
    }

    private fun show(state: SessionState, overlay: OverlayFrame, actions: SessionActions = SessionActions()) = content {
        LiveSessionScreen(
            state, { overlay }, SkeletonGuideFigure, mirrored = false, actions = actions,
            camera = { m -> Box(m.background(Color(0xFF2B3437))) },
            safeArea = PaddingValues(top = 44.dp, bottom = 16.dp),
        )
    }

    private fun show(e: LiveSessionEngine, actions: SessionActions = SessionActions()) = show(e.state, e.overlay, actions)
    private fun snap(name: String) = compose.onRoot().captureRoboImage("src/test/snapshots/${name}_$size.png")

    /** Third rep under way, with the guide showing. */
    private fun tracking(id: String) {
        var reachedRep = 0L
        val plan = SessionPlan(listOf(planned(id, reps = 12, sets = 3)))
        val e = engine("exercise-$id", plan) {
            if (it.state.repCount >= 2) reachedRep++
            it.overlay.guide != null && reachedRep > 15
        }
        val exercise = exercisesFrom(bundle).first { it.id == id }
        show(e)
        compose.onAllNodesWithText(exercise.name)[0].assertIsDisplayed() // title
        compose.onNodeWithText((if (exercise.side == "left") "Left" else "Right") + " · Set 1 of 3").assertIsDisplayed()
        compose.onAllNodesWithText("typical", substring = true).assertCountEquals(if (exercise.angleShown) 1 else 0)
        snap("exercise_$id")
    }

    @Test fun exercise01() = tracking("01")
    @Test fun exercise06() = tracking("06")
    @Test fun exercise03() = tracking("03")
    @Test fun exercise08() = tracking("08")
    @Test fun exercise09() = tracking("09")
    @Test fun exercise14() = tracking("14")
    @Test fun exercise11() = tracking("11")
    @Test fun exercise16() = tracking("16")

    private val plan = SessionPlan(listOf(planned("01"), planned("04")))
    private val lastSet = SessionPlan(listOf(planned("01", sets = 1)))

    @Test
    fun getReady() {
        show(engine("exercise-01", plan) { it.overlay.pose == null })
        compose.onNodeWithText("Get ready").assertIsDisplayed()
        compose.onNodeWithText("Knee bend no support").assertIsDisplayed() // what to do is known from the start
        compose.onNodeWithText("Guide").assertDoesNotExist()
        snap("get_ready")
    }

    @Test
    fun countingBeforeTheFirstRep() {
        show(engine("exercise-01", plan) { it.state.status == SessionStatus.COUNTING })
        compose.onNodeWithText("Start your exercise").assertIsDisplayed()
        compose.onNodeWithText("Complete one full rep to turn on the guide.").assertIsDisplayed()
        compose.onNodeWithText("Guide").assertDoesNotExist()
        compose.onNodeWithText("Left · Set 1 of 2").assertIsDisplayed()
        snap("counting")
    }

    @Test
    fun withoutATarget() {
        show(engine("exercise-01", picked("01")) { it.state.repCount == 2 })
        compose.onNodeWithText("Left").assertIsDisplayed()
        compose.onNodeWithContentDescription("2 reps.").assertIsDisplayed()
        snap("picked")
    }

    @Test
    fun anotherExercise() {
        var anyway = 0
        show(
            engine("exercise-01", picked("01"), guess = "09") { it.state.different != null },
            SessionActions(onCountAnyway = { anyway++ }),
        )
        compose.onNodeWithText("This looks like Shoulder flexion.").assertIsDisplayed()
        compose.onNodeWithText("You selected Knee bend no support. Counting is on hold.").assertIsDisplayed()
        compose.onNodeWithText("Count anyway").performClick()
        assertEquals(1, anyway)
        snap("another_exercise")
    }

    @Test
    fun otherSide() {
        show(engine("exercise-01", SessionPlan(listOf(planned("05")))) { it.state.different != null })
        compose.onNodeWithText("This looks like the other side.").assertIsDisplayed()
        compose.onNodeWithText("You selected Knee bend no support, right. Counting is on hold.").assertIsDisplayed()
    }

    @Test
    fun debugNumbers() {
        val e = engine("exercise-01", picked("01")) { it.state.repCount == 2 }
        val line = e.debugLine()
        assertTrue(line, Regex("model 01 left 0\\.90 \\| L \\d+°/19 R \\d+°/16 \\| counted left \\d+° in \\d\\.\\d s").matches(line))
        content {
            LiveSessionScreen(
                e.state, { e.overlay }, SkeletonGuideFigure, mirrored = false, actions = SessionActions(), camera = null,
                safeArea = PaddingValues(top = 44.dp, bottom = 16.dp), debugLine = line,
            )
        }
        compose.onNodeWithText(line).assertIsDisplayed()
    }

    @Test
    fun startNotKnown() {
        val e = engine("exercise-01", plan) { it.state.repCount == 2 }
        show(e.state.copy(needsStart = true, typicalRange = null), OverlayFrame(e.overlay.pose))
        compose.onNodeWithText("Hold still in your starting position to see the guide.").assertIsDisplayed()
        snap("start_not_known")
    }

    @Test
    fun cue() {
        show(engine("small-range-01", plan) { it.state.activeCue != null })
        compose.onNodeWithText("Smaller range than typical in our reference recordings.").assertIsDisplayed()
        snap("cue")
    }

    @Test
    fun lostBodyInLowLight() {
        val e = engine("out-of-frame-01", plan) { it.state.status == SessionStatus.LOST_BODY }
        show(e.state.copy(needsLight = true), e.overlay)
        compose.onNodeWithText("Step back so your whole body is in frame.").assertIsDisplayed()
        compose.onNodeWithText("Add more light so we can see you.").assertIsDisplayed()
        snap("lost_body")
    }

    @Test
    fun tilted() {
        val e = engine("exercise-09", picked("09")) { it.state.repCount == 1 }
        show(e.state.copy(tilted = true, angle = null), OverlayFrame(e.overlay.pose))
        compose.onNodeWithText("Stand your phone upright").assertIsDisplayed()
        snap("tilted")
    }

    @Test
    fun paused() {
        val e = engine("exercise-01", plan) { it.state.repCount == 2 }
        e.pause()
        var resumed = 0
        var settings = 0
        var skipped = 0
        show(e, SessionActions(onResume = { resumed++ }, onSettings = { settings++ }, onSkip = { skipped++ }))
        compose.onNodeWithText("Skip this exercise").performClick()
        assertEquals(1, skipped)
        compose.onNodeWithText("Resume").performClick()
        compose.onNodeWithText("Settings").performClick()
        assertEquals(1 to 1, resumed to settings)
        snap("paused")
    }

    @Test
    fun setComplete() {
        var next = 0
        show(
            engine("exercise-01", plan) { it.state.status == SessionStatus.SET_COMPLETE },
            SessionActions(onFinishRest = { next++ }),
        )
        compose.onNodeWithText("0:45").assertIsDisplayed()
        compose.onNodeWithText("Next: Knee bend no support, left\nSet 2 of 2").assertIsDisplayed()
        compose.onNodeWithText("Start next set").performClick()
        assertEquals(1, next)
        snap("set_complete")
    }

    @Test
    fun lastSetCompleteThenDone() {
        val e = engine("exercise-01", lastSet) { it.state.status == SessionStatus.SET_COMPLETE }
        show(e)
        compose.onNodeWithText("See results").assertIsDisplayed()
        snap("last_set_complete")
    }

    @Test
    fun done() {
        val e = engine("exercise-01", lastSet) { it.state.status == SessionStatus.SET_COMPLETE }
        e.finishRest()
        assertEquals(SessionStatus.DONE, e.state.status)
        content { SummaryPane(e.result(), bundle.cueText, null) {} }
        compose.onNodeWithText("Session finished").assertIsDisplayed()
        snap("done")
    }

    @Test
    fun resultsShowTargetsAndIncompleteReps() {
        fun set(id: String, reps: Int, planItem: String?, incomplete: Int) = bundle.catalog.getValue(id).let { e ->
            SetResult(
                0, id, e.name, e.side, "Experimental", List(reps) { RepResult(3.2) }, emptyMap(),
                planItem, planItem?.let { 4 }, incomplete,
            )
        }
        val result = SessionResult(false, listOf(set("10", 3, "plan-10", 1), set("16", 5, null, 0), set("11", 0, "plan-11", 2)))
        content { SummaryPane(result, bundle.cueText, null) {} }
        compose.onNodeWithText("Set 1 · Horizontal weighted openings, Left").assertIsDisplayed()
        compose.onNodeWithText("3 of 4 reps (Experimental count)").assertIsDisplayed()
        compose.onNodeWithText("1 incomplete rep, not counted").assertIsDisplayed()
        compose.onNodeWithText("Circular pendulum, Right").assertIsDisplayed()
        compose.onNodeWithText("5 reps (Experimental count)").assertIsDisplayed()
        compose.onNodeWithText("2 incomplete reps, not counted").assertIsDisplayed()
        snap("done_mixed")
    }

    @Test
    fun iconButtonsAreLabelledAndLargeEnough() {
        var ended = 0
        var paused = 0
        show(
            engine("exercise-01", plan) { it.state.repCount == 1 },
            SessionActions(onEnd = { ended++ }, onPause = { paused++ }),
        )
        for (label in listOf("Close", "Pause")) {
            compose.onNodeWithContentDescription(label)
                .assertHasClickAction().assertWidthIsAtLeast(44.dp).assertHeightIsAtLeast(44.dp).performClick()
        }
        compose.onNodeWithText("End session").assertHeightIsAtLeast(48.dp).performClick()
        assertEquals(2 to 1, ended to paused)
        compose.onNodeWithContentDescription(
            "Live camera view with your skeleton and the guide. 1 of 4 reps. Tracking you clearly. Keep going.",
        ).assertIsDisplayed()
    }

    companion object {
        @JvmStatic
        @ParameterizedRobolectricTestRunner.Parameters(name = "{0}")
        fun sizes() = listOf("w390dp-h844dp", "w360dp-h640dp")
    }
}
