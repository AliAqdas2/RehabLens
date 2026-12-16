package com.rehablens.app.exercises

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.assertContentDescriptionEquals
import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.SemanticsMatcher
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import androidx.compose.ui.unit.dp
import com.github.takahirom.roborazzi.captureRoboImage
import com.rehablens.app.design.BottomTabs
import com.rehablens.app.design.RehabTheme
import com.rehablens.app.design.Tab
import com.rehablens.core.bundle.loadMvpBundle
import com.rehablens.core.program.LastResult
import com.rehablens.core.program.PlanItem
import com.rehablens.core.program.StarterPlan
import com.rehablens.core.program.exerciseInfos
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.ParameterizedRobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import java.io.File
import java.time.DayOfWeek
import java.time.LocalDate

/** Everything shown comes from the real bundle and starter plan. Snapshots: see LiveSessionScreenTest. */
@RunWith(ParameterizedRobolectricTestRunner::class)
@Config(sdk = [35], application = android.app.Application::class)
class ExercisesScreenTest(private val size: String, private val fontScale: Float) {
    @get:Rule
    val compose = createComposeRule()

    private val bundle = loadMvpBundle(File("../core/src/test/resources/final_mp_v1"))
    private val starter = StarterPlan.parse(File("src/main/assets/starter_plan.json").readText(), bundle.catalog)
    private val ready = ExercisesState.Ready(exerciseInfos(bundle), starter)

    private var name by mutableStateOf<String?>(null)
    private val started = mutableListOf<String>()
    private var state by mutableStateOf<ExercisesState>(ready)

    private fun show() {
        RuntimeEnvironment.setQualifiers("$size-port-mdpi")
        RuntimeEnvironment.setFontScale(fontScale)
        compose.setContent {
            RehabTheme {
                Column(Modifier.fillMaxSize().background(RehabTheme.colors.background).padding(top = 24.dp)) {
                    val open = name
                    if (open != null) {
                        ExerciseScreen(state, open, onBack = { name = null }, onStart = { started += open })
                    } else {
                        ExercisesScreen(state, { name = it }, Modifier.weight(1f))
                        BottomTabs(Tab.EXERCISES, {})
                    }
                }
            }
        }
    }

    private fun snap(what: String) = compose.onRoot().captureRoboImage("src/test/snapshots/exercises_${what}_$size.png")

    private fun texts(): List<String> = compose
        .onAllNodes(SemanticsMatcher.keyIsDefined(SemanticsProperties.Text)).fetchSemanticsNodes()
        .flatMap { node -> node.config[SemanticsProperties.Text].map { it.text } }

    @Test
    fun listAndDetailsOfEveryExercise() {
        show()
        snap("list")
        for (e in ready.exercises) {
            compose.onNodeWithText(e.name).performScrollTo().performClick()
            val shown = texts()
            assertEquals(e.name, shown.first())
            assertEquals("${e.name}: $shown", e.angle != null, shown.any { "°" in it })
            assertTrue(shown.any { "1 set × 4 reps · Every day" in it })
            assertFalse("Last time" in shown)

            // Nothing can be changed here: Start and Back are the only things to press.
            compose.onAllNodes(hasClickAction()).assertCountEquals(2)
            compose.onNodeWithText("Start this exercise").assertIsDisplayed().performClick() // without scrolling
            assertEquals(e.name, started.last())
            compose.onNodeWithContentDescription("Back").performClick()
            compose.onNode(SemanticsMatcher.keyIsDefined(SemanticsActions.SetText)).assertDoesNotExist()
            compose.onNodeWithText("RehabLens is trained on these exercises", substring = true).assertExists()
        }
    }

    @Test
    fun withAnAngle() {
        name = "Knee bend no support"
        show()
        snap("angle")
        compose.onNodeWithText("Left: 49–81° of movement, 3.5 s per rep").performScrollTo().assertIsDisplayed()
        compose.onNodeWithText("Right: 40–73° of movement, 3.3 s per rep").assertExists()
    }

    @Test
    fun pendulum() {
        name = "Circular pendulum"
        show()
        snap("pendulum")
        compose.onAllNodesWithText("Typical in our recordings").fetchSemanticsNodes().let { assertTrue(it.isEmpty()) }
    }

    @Test
    fun withALastResultAndADifferentPlan() {
        name = "Shoulder flexion"
        state = ready.copy(
            plan = listOf(
                PlanItem("a", "Shoulder flexion", "left", 3, 12, 45, setOf(DayOfWeek.FRIDAY, DayOfWeek.MONDAY)),
                PlanItem("b", "Shoulder flexion", "right", 1, 1, 45, setOf(DayOfWeek.MONDAY)),
                PlanItem("c", "Circular pendulum", null, 1, 1, 45, setOf(DayOfWeek.MONDAY)),
            ),
            last = mapOf("Shoulder flexion" to LastResult(LocalDate.of(2026, 12, 14), 3, 34)),
        )
        show()
        snap("last_result")
        compose.onNodeWithText("Left · 3 sets × 12 reps · Mon, Fri").assertExists()
        compose.onNodeWithText("Right · 1 set × 1 rep · Mon").assertExists()
        compose.onNodeWithText("Monday 14 Dec 2026 · 34 reps in 3 sets").assertExists()
        compose.onNodeWithText("Starter plan", substring = true).assertDoesNotExist()
        compose.runOnIdle { state = ready.copy(plan = emptyList()) }
        compose.onNodeWithText("Not in your plan.").assertExists()
    }

    @Test
    fun failed() {
        state = ExercisesState.Failed
        show()
        compose.onNodeWithText("The app’s files can’t be read").assertIsDisplayed()
        compose.runOnIdle { name = "Shoulder flexion" }
        compose.onNodeWithText("The app’s files can’t be read").assertIsDisplayed()
        compose.onNode(hasClickAction()).assertContentDescriptionEquals("Back")
    }

    companion object {
        @JvmStatic
        @ParameterizedRobolectricTestRunner.Parameters(name = "{0}")
        fun sizes() = listOf(arrayOf<Any>("w390dp-h844dp", 1f), arrayOf<Any>("w360dp-h640dp", 1.3f))
    }
}
