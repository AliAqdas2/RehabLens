package com.rehablens.app.today

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.ui.Modifier
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.compose.ui.unit.dp
import com.github.takahirom.roborazzi.captureRoboImage
import com.rehablens.app.design.BottomTabs
import com.rehablens.app.design.RehabTheme
import com.rehablens.app.design.Tab
import com.rehablens.core.bundle.loadMvpBundle
import com.rehablens.core.program.PlanItem
import com.rehablens.core.program.Profile
import com.rehablens.core.program.RepRecord
import com.rehablens.core.program.SessionOutcome
import com.rehablens.core.program.SessionRecord
import com.rehablens.core.program.SetRecord
import com.rehablens.core.program.StarterPlan
import com.rehablens.core.program.todayOverview
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.ParameterizedRobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import java.io.File
import java.time.DayOfWeek
import java.time.LocalDate

/** Every state is computed by the real rules. Snapshots: see LiveSessionScreenTest. */
@RunWith(ParameterizedRobolectricTestRunner::class)
@Config(sdk = [35], application = android.app.Application::class)
class TodayScreenTest(private val size: String, private val fontScale: Float) {
    @get:Rule
    val compose = createComposeRule()

    private val bundle = loadMvpBundle(File("../core/src/test/resources/final_mp_v1"))
    private val starter = StarterPlan.parse(File("src/main/assets/starter_plan.json").readText(), bundle.catalog)
    private val wednesday = LocalDate.of(2026, 12, 16)
    private val weekdays = setOf(DayOfWeek.MONDAY, DayOfWeek.WEDNESDAY, DayOfWeek.FRIDAY)
    private val plan = listOf(
        PlanItem("a", "Knee bend no support", "left", 3, 12, 45, weekdays),
        PlanItem("b", "Lift extended leg", "left", 2, 10, 45, weekdays),
        PlanItem("c", "Shoulder flexion", null, 1, 1, 0, weekdays),
    )
    private var starts = 0
    private var chosen = 0
    private val opened = mutableListOf<String>()

    private fun sets(item: PlanItem, exerciseId: String, n: Int) = List(n) { i ->
        SetRecord("${item.id}$i", item.id, exerciseId, i, item.reps, 0, 0, 1, List(item.reps) { RepRecord(2.0) }, emptyMap())
    }

    private fun session(date: LocalDate, sets: List<SetRecord>) =
        SessionRecord("$date", 0, 1, date, SessionOutcome.COMPLETED, null, "b", emptyList(), sets)

    private fun show(
        plan: List<PlanItem>, sessions: List<SessionRecord> = emptyList(), date: LocalDate = wednesday,
        profile: Profile? = null, week: Boolean = true,
    ) {
        val today = todayOverview(date, plan, sessions, profile, bundle.catalog, bundle.policy.typical)
        show(TodayState.Ready(if (week) today else today.copy(week = null)))
    }

    private fun show(state: TodayState) {
        RuntimeEnvironment.setQualifiers("$size-port-mdpi")
        RuntimeEnvironment.setFontScale(fontScale)
        compose.setContent {
            RehabTheme {
                Column(Modifier.fillMaxSize().background(RehabTheme.colors.background).padding(top = 24.dp)) {
                    TodayScreen(state, { starts++ }, { opened += it }, { chosen++ }, Modifier.weight(1f))
                    BottomTabs(Tab.TODAY, {})
                }
            }
        }
    }

    private fun check(name: String, title: String, button: String) {
        compose.onRoot().captureRoboImage("src/test/snapshots/today_${name}_$size.png")
        compose.onNodeWithText(title).assertIsDisplayed()
        compose.onNodeWithText(button).assertIsDisplayed().performClick() // without scrolling
        // Without anything planned, the patient picks an exercise first.
        assertEquals(if (button == "Choose an exercise") 0 to 1 else 1 to 0, starts to chosen)
    }

    /** What a new user sees. */
    @Test
    fun starterPlan() {
        show(starter, week = false)
        check("starter", "Today’s session", "Start session")
        for (item in starter) compose.onNodeWithText(item.exerciseName, substring = true).assertExists()
        compose.onNodeWithText("Starter plan. Not prescribed by a physiotherapist.").assertIsDisplayed()
        compose.onNodeWithText("This week").assertDoesNotExist()
        compose.onNodeWithText("Shoulder flexion").performClick()
        assertEquals(listOf("Shoulder flexion"), opened)
    }

    @Test
    fun planned() {
        val profile = Profile("ACL reconstruction", wednesday.minusDays(35), 12, "Dr. Test", null, "Stop if it hurts.")
        show(plan, listOf(session(wednesday.minusDays(2), sets(plan[0], "01", 1))), profile = profile)
        check("planned", "Today’s session", "Start session")
        compose.onNodeWithText("Wednesday 16 Dec · Week 6 of 12").assertExists()
        compose.onNodeWithText("ACL reconstruction · Dr. Test").assertExists()
        compose.onNodeWithText("1 of 3 sessions").assertExists()
        compose.onNodeWithText("Note from Dr. Test").assertExists()
        compose.onNodeWithText("Starter plan", substring = true).assertDoesNotExist()
    }

    @Test
    fun started() {
        show(plan, listOf(session(wednesday, sets(plan[0], "01", 1) + sets(plan[2], "13", 1))))
        check("started", "Today’s session", "Continue session")
        compose.onNodeWithText("1 of 3 sets").assertExists()
    }

    @Test
    fun done() {
        show(plan, listOf(session(wednesday, sets(plan[0], "01", 3) + sets(plan[1], "03", 2) + sets(plan[2], "09", 1))))
        check("done", "Done for today", "Start again")
        compose.onNodeWithText("57 reps counted today.").assertExists()
        compose.onNodeWithText("Next: Friday, 3 exercises").assertExists()
    }

    @Test
    fun restDay() {
        show(plan, date = wednesday.plusDays(1))
        check("rest_day", "Rest day", "Choose an exercise")
        compose.onNodeWithText("Next: Friday, 3 exercises").assertExists()
    }

    @Test
    fun noPlan() {
        show(emptyList())
        check("no_plan", "No plan for today", "Choose an exercise")
    }

    @Test
    fun failed() {
        show(TodayState.Failed)
        compose.onNodeWithText("The app’s files can’t be read").assertIsDisplayed()
        compose.onNodeWithText("Start session").assertDoesNotExist()
    }

    companion object {
        @JvmStatic
        @ParameterizedRobolectricTestRunner.Parameters(name = "{0}")
        fun sizes() = listOf(arrayOf<Any>("w390dp-h844dp", 1f), arrayOf<Any>("w360dp-h640dp", 1.3f))
    }
}
