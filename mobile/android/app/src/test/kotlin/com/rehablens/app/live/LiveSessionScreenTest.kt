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
import com.rehablens.core.live.ScriptedModels
import com.rehablens.core.live.SessionPlan
import com.rehablens.core.live.SessionState
import com.rehablens.core.live.SessionStatus
import com.rehablens.core.live.exercisesFrom
import com.rehablens.core.live.parseRecording
import org.junit.Assert.assertEquals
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

    private fun engine(recording: String, plan: SessionPlan, until: (LiveSessionEngine) -> Boolean): LiveSessionEngine {
        val clip = parseRecording(File("../replay/$recording.json").readText())
        val engine = LiveSessionEngine(bundle, ScriptedModels(clip.exerciseId), plan)
        engine.start()
        for (f in clip.frames) {
            engine.tick(f.t)
            engine.onFrame(f)
            if (until(engine)) return engine
        }
        error("$recording never reached the wanted moment")
    }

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
        val plan = SessionPlan(repsPerSet = 12, sets = 3, restSec = 45)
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

    private val plan = SessionPlan(repsPerSet = 4, sets = 2, restSec = 45)

    @Test
    fun setup() {
        var started: SessionPlan? = null
        content {
            SetupPane(exercisesFrom(bundle).map { it.name }.distinct(), SessionPlan(4, 2, 30)) { started = it }
        }
        for (name in exercisesFrom(bundle).map { it.name }.distinct()) compose.onNodeWithText(name).assertExists()
        snap("setup")
        compose.onNodeWithContentDescription("More: Reps per set").performClick()
        compose.onNodeWithText("Start").performClick()
        assertEquals(SessionPlan(5, 2, 30), started)
    }

    @Test
    fun countdown() {
        show(engine("exercise-01", plan) { it.state.secondsLeft == 2 })
        compose.onNodeWithText("2").assertIsDisplayed()
        snap("countdown")
    }

    @Test
    fun detecting() {
        show(engine("exercise-01", plan) { it.state.status == SessionStatus.TRACKING })
        compose.onNodeWithText("Detecting exercise…").assertIsDisplayed()
        snap("detecting")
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
        val e = engine("exercise-09", plan) { it.state.repCount == 1 }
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
        show(e, SessionActions(onResume = { resumed++ }, onSettings = { settings++ }))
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
        compose.onNodeWithText("Start next set").performClick()
        assertEquals(1, next)
        snap("set_complete")
    }

    @Test
    fun lastSetCompleteThenDone() {
        val e = engine("exercise-01", plan.copy(sets = 1)) { it.state.status == SessionStatus.SET_COMPLETE }
        show(e)
        compose.onNodeWithText("See results").assertIsDisplayed()
        snap("last_set_complete")
    }

    @Test
    fun done() {
        val e = engine("exercise-01", plan.copy(sets = 1)) { it.state.status == SessionStatus.SET_COMPLETE }
        e.finishRest()
        assertEquals(SessionStatus.DONE, e.state.status)
        content { SummaryPane(e.result(), bundle.cueText, null) {} }
        compose.onNodeWithText("Session finished").assertIsDisplayed()
        snap("done")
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
