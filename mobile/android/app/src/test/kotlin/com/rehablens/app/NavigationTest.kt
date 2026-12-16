package com.rehablens.app

import android.Manifest
import android.app.Application
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsSelected
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithContentDescription
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.performScrollTo
import com.rehablens.app.live.LiveSessionActivity
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

/** The real app: real bundle, database and starter plan. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], qualifiers = "w390dp-h844dp")
class NavigationTest {
    @get:Rule
    val compose = createAndroidComposeRule<MainActivity>()

    /** Screens load their data in the background, which Compose doesn't wait for. */
    private fun waitFor(text: String) = compose.waitUntil(20_000) {
        compose.onAllNodesWithText(text).fetchSemanticsNodes().isNotEmpty()
    }

    private fun topOf(text: String) = compose.onNodeWithText(text).fetchSemanticsNode().positionInRoot.y

    private fun waitForToday() = waitFor("Start session")

    @Test
    fun theAppOpensOnTodayWithoutAskingForTheCamera() {
        waitForToday()
        compose.onNodeWithText("Today").assertIsSelected()
        compose.onNodeWithText("Today’s session").assertIsDisplayed()
        compose.onNodeWithText("Knee bend no support").assertIsDisplayed()
        compose.onNodeWithText("This week").assertDoesNotExist() // until step 8 saves sessions
        val app = shadowOf(compose.activity.application as Application)
        assertNull(app.nextStartedActivity)
        assertNull(shadowOf(compose.activity).lastRequestedPermission)
        compose.onNodeWithText("Start session").performClick()
        assertEquals(LiveSessionActivity::class.java.name, app.nextStartedActivity.component?.className)
    }

    @Test
    fun tabsSwitchAndBackLeadsToToday() {
        waitForToday()
        for (tab in listOf("Progress", "Care team")) {
            compose.onAllNodesWithText(tab)[0].performClick()
            compose.onNodeWithText("This screen isn’t ready yet.", substring = true).assertIsDisplayed()
            compose.onNodeWithText("Start session").assertDoesNotExist()
        }
        compose.activityRule.scenario.onActivity { it.onBackPressedDispatcher.onBackPressed() }
        waitForToday()
        compose.onNodeWithText("Today").assertIsSelected()
        // From here Back is left to Android, which closes the app.
        assertFalse(compose.activity.onBackPressedDispatcher.hasEnabledCallbacks())
    }

    @Test
    fun anExerciseOpensFromTodayAndFromTheListAndBackReturns() {
        waitForToday()
        compose.onNodeWithText("Knee bend no support").performClick()
        waitFor("How to do it")
        compose.onNodeWithText("How to do it").assertIsDisplayed()
        compose.onNodeWithText("Progress").assertDoesNotExist() // no tabs here
        compose.onNodeWithContentDescription("Back").performClick()
        waitForToday()

        compose.onNodeWithText("Exercises").performClick()
        waitFor("Circular pendulum")
        compose.onNodeWithText("Circular pendulum").performScrollTo()
        val scrolledTo = topOf("Circular pendulum")
        compose.onNodeWithText("Circular pendulum").performClick()
        waitFor("How to do it")
        compose.onNodeWithText("How to do it").assertIsDisplayed()
        val app = shadowOf(compose.activity.application as Application)
        compose.onNodeWithText("Start this exercise").performClick()
        assertEquals("Circular pendulum", app.nextStartedActivity.getStringExtra(LiveSessionActivity.EXTRA_EXERCISE))
        compose.activityRule.scenario.onActivity { it.onBackPressedDispatcher.onBackPressed() }
        waitFor("Circular pendulum")
        assertEquals(scrolledTo, topOf("Circular pendulum")) // where the patient left it
        compose.onNodeWithText("Care team").assertIsDisplayed() // the list again, with its tabs
        compose.onNodeWithText("How to do it").assertDoesNotExist()
        compose.activityRule.scenario.onActivity { it.onBackPressedDispatcher.onBackPressed() }
        waitForToday()
    }

    @Test
    fun theSessionAsksForTheCameraAtOnce() {
        val session = Robolectric.buildActivity(LiveSessionActivity::class.java).setup().get()
        assertEquals(
            listOf(Manifest.permission.CAMERA), shadowOf(session).lastRequestedPermission.requestedPermissions.toList(),
        )
    }
}
