package com.rehablens.core.live

import com.rehablens.core.Contract
import kotlin.math.acos
import kotlin.math.sqrt

/**
 * Has the patient arrived and settled? The exercise isn't known yet, so this looks at the whole body:
 * the direction of the trunk and of every visible limb segment must hold still.
 */
internal class ReadyCheck {
    private val from = HashMap<Pair<Int, Int>, DoubleArray>()
    private val smoothed = HashMap<Pair<Int, Int>, DoubleArray>()
    private var stillSteps = 0
    private var seenSteps = 0
    private var unseenSteps = 0

    fun reset() {
        from.clear()
        smoothed.clear()
        stillSteps = 0
        seenSteps = 0
        unseenSteps = 0
    }

    /** Feed the next 15 Hz step. [seen] means a working limb is visible. Returns true once ready. */
    fun feed(s: Sample, seen: Boolean): Boolean {
        if (!seen || !s.detected) {
            if (++unseenSteps >= GONE_STEPS) reset()
            return false
        }
        unseenSteps = 0
        seenSteps++
        stillSteps++
        for (segment in SEGMENTS) {
            val raw = direction(s, segment) ?: continue
            val value = smoothed[segment]?.let { old -> DoubleArray(3) { old[it] + SMOOTH * (raw[it] - old[it]) } } ?: raw
            smoothed[segment] = value
            val start = from.getOrPut(segment) { value }
            if (angleBetween(start, value) > STILL_DEG) {
                // Moved: everything has to hold still from here.
                from.clear()
                from += smoothed
                stillSteps = 0
                break
            }
        }
        return stillSteps >= STILL_STEPS || seenSteps >= WAIT_STEPS
    }

    private fun direction(s: Sample, segment: Pair<Int, Int>): DoubleArray? {
        val (a, b) = segment
        if (s.vis[a] < MIN_VISIBILITY || s.vis[b] < MIN_VISIBILITY) return null
        val v = DoubleArray(3) { s.world[b][it] - s.world[a][it] }
        val length = sqrt(v.sumOf { it * it })
        return if (length < 1e-6) null else DoubleArray(3) { v[it] / length }
    }

    private fun angleBetween(a: DoubleArray, b: DoubleArray): Double {
        val lengths = sqrt(a.sumOf { it * it } * b.sumOf { it * it })
        if (lengths < 1e-9) return 0.0
        return Math.toDegrees(acos(((0..2).sumOf { a[it] * b[it] } / lengths).coerceIn(-1.0, 1.0)))
    }

    private companion object {
        // Start values. To be tuned with real people on the phone.
        const val STILL_STEPS = Contract.TIME_BASE_HZ.toInt() // 1 s
        const val STILL_DEG = 5.0

        /** Someone who never holds still can begin anyway after 10 s. */
        const val WAIT_STEPS = 10 * Contract.TIME_BASE_HZ.toInt()

        /** Out of view this long means starting over. */
        const val GONE_STEPS = 8
        const val SMOOTH = 0.4

        /** Both sides of the trunk, then upper arm, forearm, thigh and shank of each side. */
        val SEGMENTS = listOf(11 to 23, 12 to 24, 11 to 13, 12 to 14, 13 to 15, 14 to 16, 23 to 25, 24 to 26, 25 to 27, 26 to 28)
    }
}
