package com.rehablens.app

import android.Manifest
import android.app.Application
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsSelected
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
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

    private fun waitForToday() = compose.waitUntil(20_000) {
        compose.onAllNodesWithText("Start session").fetchSemanticsNodes().isNotEmpty()
    }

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
        for (tab in listOf("Exercises", "Progress", "Care team")) {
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
    fun theSessionAsksForTheCameraAtOnce() {
        val session = Robolectric.buildActivity(LiveSessionActivity::class.java).setup().get()
        assertEquals(
            listOf(Manifest.permission.CAMERA), shadowOf(session).lastRequestedPermission.requestedPermissions.toList(),
        )
    }
}
