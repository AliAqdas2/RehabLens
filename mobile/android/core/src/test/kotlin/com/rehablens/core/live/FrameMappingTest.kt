package com.rehablens.core.live

import kotlin.math.abs
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

private fun assertPoint(x: Double, y: Double, p: Point) {
    assertEquals(x, p.x, 1e-6)
    assertEquals(y, p.y, 1e-6)
}

class FrameMappingTest {
    private val upright = FrameSize(480, 640)

    @Test
    fun portraitSameAspectMapsDirectly() =
        assertPoint(75.0, 300.0, frameToView(Point(0.25, 0.75), upright, 300.0, 400.0, mirrored = false))

    @Test
    fun frontCameraIsMirroredHorizontallyOnly() =
        assertPoint(225.0, 300.0, frameToView(Point(0.25, 0.75), upright, 300.0, 400.0, mirrored = true))

    @Test
    fun sensorRotationsOfTheSamePointAgree() {
        // The same upright point (0.2, 0.7), as each sensor orientation reports it.
        val landscape = { r: Int -> FrameSize(640, 480, r) }
        assertPoint(60.0, 280.0, frameToView(Point(0.7, 0.8), landscape(90), 300.0, 400.0, false)) // back camera
        assertPoint(60.0, 280.0, frameToView(Point(0.3, 0.2), landscape(270), 300.0, 400.0, false)) // front camera
        assertPoint(240.0, 280.0, frameToView(Point(0.3, 0.2), landscape(270), 300.0, 400.0, true))
        assertPoint(60.0, 280.0, frameToView(Point(0.8, 0.3), FrameSize(480, 640, 180), 300.0, 400.0, false))
    }

    @Test
    fun tallViewCropsTheSidesEqually() {
        // 3:4 frame in 390x844: shown 633 wide, so 121.5 px are cut from each side.
        assertPoint(195.0, 422.0, frameToView(Point(0.5, 0.5), upright, 390.0, 844.0, false))
        assertPoint(-121.5, 0.0, frameToView(Point(0.0, 0.0), upright, 390.0, 844.0, false))
        assertPoint(511.5, 844.0, frameToView(Point(0.0, 1.0), upright, 390.0, 844.0, true))
    }

    @Test
    fun wideViewCropsTopAndBottomEqually() {
        assertPoint(0.0, -100.0, frameToView(Point(0.0, 0.0), upright, 300.0, 200.0, false))
        assertPoint(300.0, 300.0, frameToView(Point(1.0, 1.0), upright, 300.0, 200.0, false))
    }
}

class SmoothingTest {
    @Test
    fun reducesJitterButFollowsMovement() {
        val still = OneEuroFilter()
        val out = (0 until 100).map { still.filter(0.5 + if (it % 2 == 0) 0.002 else -0.002, 1 / 30.0) }.drop(20)
        assertTrue(out.max() - out.min() < 0.002, "jitter ${out.max() - out.min()}")
        val moving = OneEuroFilter()
        val last = (0..30).map { moving.filter(it / 30.0, 1 / 30.0) }.last()
        assertTrue(abs(last - 1.0) < 0.06, "lag ${1 - last}")
    }

    @Test
    fun landmarksOutsideTheFrameOrUnclearAreNotUsable() {
        assertTrue(usable(Landmark(0.5, 0.5, visibility = 0.5)))
        assertFalse(usable(Landmark(0.5, 0.5, visibility = 0.49)))
        assertFalse(usable(Landmark(0.5, 1.02, visibility = 0.9)))
    }
}

class VoiceGateTest {
    @Test
    fun repeatsOnlyAfterEightSeconds() {
        val gate = VoiceGate()
        assertTrue(gate.shouldSpeak("a", 0))
        assertFalse(gate.shouldSpeak("a", 7999))
        assertTrue(gate.shouldSpeak("b", 100))
        assertTrue(gate.shouldSpeak("a", 8000))
    }
}
