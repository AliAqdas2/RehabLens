package com.rehablens.app.design

import android.app.Application
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.luminance
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.test.assertHeightIsAtLeast
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsNotSelected
import androidx.compose.ui.test.assertIsSelected
import androidx.compose.ui.test.isDialog
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.performClick
import androidx.compose.ui.unit.dp
import androidx.test.core.app.ApplicationProvider
import com.github.takahirom.roborazzi.captureRoboImage
import com.rehablens.app.R
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.ParameterizedRobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import java.time.DayOfWeek

/** The text here is made up to show the components. None of it is in the app. */
@RunWith(ParameterizedRobolectricTestRunner::class)
@Config(sdk = [35], application = Application::class)
class DesignSystemTest(private val size: String, private val fontScale: Float) {
    @get:Rule
    val compose = createComposeRule()

    private fun content(live: Boolean = false, screen: @Composable () -> Unit) {
        RuntimeEnvironment.setQualifiers("$size-port-mdpi")
        RuntimeEnvironment.setFontScale(fontScale)
        compose.setContent { RehabTheme(live, screen) }
    }

    private fun path(name: String) = "src/test/snapshots/design_${name}_$size.png"

    @Composable
    private fun Page(content: @Composable () -> Unit) = Column(
        Modifier.fillMaxSize().background(RehabTheme.colors.background).padding(horizontal = 24.dp, vertical = 16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp),
    ) { content() }

    @Test
    fun rowsStatsAndWeek() {
        content {
            Page {
                Column {
                    Text("Secondary text", style = RehabTheme.type.secondary)
                    Text("Screen title", style = RehabTheme.type.screenTitle)
                }
                Column {
                    ListRow("Row with a subtitle", subtitle = "3 sets × 12 reps") {
                        Text("Seated", style = RehabTheme.type.secondary)
                    }
                    ListRow("A row with a long name that needs two lines", onClick = {}) {
                        Text("81%", style = RehabTheme.type.label.copy(color = RehabTheme.colors.attention))
                    }
                    Divider()
                }
                Row {
                    Stat("84", "Reps counted", Modifier.weight(1f), suffix = "of 86")
                    Stat("6", "Sets done", Modifier.weight(1f), suffix = "of 6")
                }
                WeekDots(
                    DayOfWeek.entries.zip(
                        listOf(DayMark.DONE, DayMark.TODAY, DayMark.PLANNED, DayMark.PLANNED, DayMark.PLANNED, DayMark.REST, DayMark.REST),
                    ),
                )
                Text("Body text that is long enough to wrap onto a second line on every phone.", style = RehabTheme.type.body)
            }
        }
        compose.onNodeWithContentDescription("Monday, done").assertIsDisplayed()
        compose.onNodeWithContentDescription("Sunday, rest day").assertIsDisplayed()
        compose.onRoot().captureRoboImage(path("rows"))
    }

    @Test
    fun buttonsAndTabs() {
        var answer = -1
        var tab = Tab.TODAY
        content {
            Column(Modifier.fillMaxSize().background(RehabTheme.colors.background)) {
                Column(Modifier.weight(1f).padding(24.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
                    PrimaryButton("Primary", {})
                    PrimaryButton("Not available", {}, enabled = false)
                    SecondaryButton("Secondary", {})
                    Segmented(listOf("None", "Mild", "Moderate", "Severe"), 1, { answer = it })
                    Spacer(Modifier)
                }
                BottomTabs(tab, { tab = it })
            }
        }
        for (label in listOf("Primary", "Secondary")) compose.onNodeWithText(label).assertHeightIsAtLeast(52.dp)
        compose.onNodeWithText("Mild").assertIsSelected().assertHeightIsAtLeast(48.dp)
        compose.onNodeWithText("Severe").assertIsNotSelected().performClick()
        compose.onNodeWithText("Today").assertIsSelected()
        compose.onNodeWithText("Care team").assertHeightIsAtLeast(48.dp).performClick()
        assertEquals(3 to Tab.CARE_TEAM, answer to tab)
        compose.onRoot().captureRoboImage(path("buttons"))
    }

    @Test
    fun lightDialog() = dialog(live = false)

    @Test
    fun liveDialog() = dialog(live = true)

    private fun dialog(live: Boolean) {
        var confirmed = 0
        var dismissed = 0
        content(live) {
            AppDialog("A question?", "One sentence that explains what happens next.", "Yes", { confirmed++ }, "No", { dismissed++ })
        }
        compose.onNode(isDialog()).captureRoboImage(path(if (live) "dialog_live" else "dialog_light"))
        compose.onNodeWithText("Yes").performClick()
        compose.onNodeWithText("No").performClick()
        assertEquals(1 to 1, confirmed to dismissed)
    }

    @Test
    fun textIsReadableOnItsBackground() {
        for (p in listOf(LightPalette, LivePalette)) {
            val pairs = mapOf(
                "text" to (p.text to p.background), "secondary" to (p.textSecondary to p.background),
                "accent" to (p.accentText to p.background), "attention" to (p.attention to p.background),
                "button" to (p.onAccent to p.accent),
            )
            for ((name, pair) in pairs) {
                val ratio = contrast(pair.first, pair.second)
                assertTrue("$name, live=${p.live}: $ratio", ratio >= 4.5f)
            }
        }
        assertTrue(contrast(LivePalette.textSecondary, LiveColors.panel) >= 4.5f)
    }

    /** The window is drawn from resources before Compose starts. A difference would flash. */
    @Test
    fun windowColoursMatchTheTheme() {
        val app = ApplicationProvider.getApplicationContext<Application>()
        assertEquals(LightPalette.background.toArgb(), app.getColor(R.color.background))
        assertEquals(LivePalette.background.toArgb(), app.getColor(R.color.live_background))
    }

    private fun contrast(a: Color, b: Color): Float {
        val (dark, light) = listOf(a.luminance(), b.luminance()).sorted()
        return (light + 0.05f) / (dark + 0.05f)
    }

    companion object {
        @JvmStatic
        @ParameterizedRobolectricTestRunner.Parameters(name = "{0} {1}x")
        fun sizes() = listOf(arrayOf<Any>("w390dp-h844dp", 1f), arrayOf<Any>("w360dp-h640dp", 1.3f))
    }
}
