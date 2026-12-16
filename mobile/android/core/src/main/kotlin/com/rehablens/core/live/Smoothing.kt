package com.rehablens.core.live

import kotlin.math.PI
import kotlin.math.abs

/** One Euro filter: strong smoothing when still, little lag when moving. */
class OneEuroFilter(
    private val minCutoffHz: Double = 1.5,
    private val beta: Double = 5.0,
    private val derivativeCutoffHz: Double = 1.0,
) {
    private var value: Double? = null
    private var derivative = 0.0

    fun reset() {
        value = null
        derivative = 0.0
    }

    fun filter(x: Double, dtS: Double): Double {
        val prev = value
        if (prev == null || dtS <= 0) {
            value = x
            return x
        }
        val aD = alpha(derivativeCutoffHz, dtS)
        derivative += aD * ((x - prev) / dtS - derivative)
        val a = alpha(minCutoffHz + beta * abs(derivative), dtS)
        return (prev + a * (x - prev)).also { value = it }
    }

    private fun alpha(cutoffHz: Double, dtS: Double): Double {
        val r = 2 * PI * cutoffHz * dtS
        return r / (r + 1)
    }
}

/**
 * Smoothed upright pose.
 *
 * [points] are normalized by the upright frame *height* on both axes, so angles and lengths are
 * correct for non-square frames. An entry is null when the landmark is not usable.
 */
class SmoothedPose(
    val t: Long,
    val aspect: Double,
    private val points: List<Point?>,
    private val world: List<DoubleArray?>,
) {
    operator fun get(name: LandmarkName): Point? = points.getOrNull(name.index)
    fun world(name: LandmarkName): DoubleArray? = world.getOrNull(name.index)
}

class PoseSmoother {
    private val image = Array(33) { Array(2) { OneEuroFilter() } }
    private val world = Array(33) { Array(3) { OneEuroFilter() } }
    private var lastT: Long? = null

    fun reset() {
        lastT = null
        image.forEach { f -> f.forEach(OneEuroFilter::reset) }
        world.forEach { f -> f.forEach(OneEuroFilter::reset) }
    }

    fun smooth(frame: PoseFrame): SmoothedPose {
        val dt = lastT?.let { (frame.t - it) / 1000.0 } ?: 0.0
        if (dt > MAX_GAP_S) reset()
        lastT = frame.t
        val aspect = frame.frameSize.uprightW.toDouble() / frame.frameSize.uprightH
        val points = MutableList<Point?>(33) { null }
        val world3d = MutableList<DoubleArray?>(33) { null }
        for (i in 0 until 33) {
            val lm = frame.landmarks.getOrNull(i)
            if (lm == null || !usable(lm)) {
                // Start fresh when the landmark returns, so it doesn't glide in from its old place.
                image[i].forEach(OneEuroFilter::reset)
                world[i].forEach(OneEuroFilter::reset)
                continue
            }
            val up = toUpright(Point(lm.x, lm.y), frame.frameSize.rotation)
            points[i] = Point(image[i][0].filter(up.x * aspect, dt), image[i][1].filter(up.y, dt))
            val w = frame.world?.getOrNull(i)
            if (w != null && w.size == 3 && w.all { it.isFinite() }) {
                world3d[i] = DoubleArray(3) { world[i][it].filter(w[it], dt) }
            } else {
                world[i].forEach(OneEuroFilter::reset)
            }
        }
        return SmoothedPose(frame.t, aspect, points, world3d)
    }

    private companion object {
        const val MAX_GAP_S = 0.5
    }
}

/** MediaPipe also guesses landmarks outside the image; those are not "in frame". */
fun usable(lm: Landmark): Boolean =
    lm.visibility >= MIN_VISIBILITY && lm.x in 0.0..1.0 && lm.y in 0.0..1.0
