package com.rehablens.core.live

import com.rehablens.core.Contract
import com.rehablens.core.bundle.CounterParamValues
import com.rehablens.core.counter.RepEvent
import kotlin.math.abs
import kotlin.math.max

/**
 * How much movement makes a rep when the patient has chosen the exercise. The policy's own limits were set
 * for a counter that also has to be careful about the wrong exercise. Start values, to be tuned with people.
 */
internal object Tolerance {
    /** Share of the policy's minimum movement, which itself is about 45% of a typical rep. */
    const val MOVEMENT_SHARE = 0.6
    const val MIN_MOVEMENT_DEG = 12.0

    /** The way back that finishes a rep, as a share of the way out. */
    const val RETURN_SHARE = 0.5
    const val MIN_REP_S = 0.6

    fun movement(policyMinimum: Double) = max(MOVEMENT_SHARE * policyMinimum, MIN_MOVEMENT_DEG)
}

/**
 * Counts reps of a known exercise: out by at least [aMin], then half-way back. The next rep has to move out
 * by [aMin] again from where the last one came back to. `RepCounter` can't be used with limits this wide:
 * half-way back would still be far enough out to begin a second rep.
 */
internal class SelectedRepCounter(params: CounterParamValues) {
    val aMin = Tolerance.movement(params.aMin)
    private val turn = aMin / 2
    private val alpha = params.emaAlpha
    private val maxGapS = params.maxGapS

    private var direction = 0
    private var value: Double? = null
    private var out = false
    private var gap = 0.0

    /** Where the rep begins: at rest, then the nearest point of the way back. */
    private var from = 0.0
    private var peak = 0.0
    private var peakBand = 0.0 to 0.0
    private var trough = 0.0
    private var troughBand = 0.0 to 0.0
    private var tStart = 0.0
    private var tPeak = 0.0
    private var tTrough = 0.0

    /** True once a first value was taken. */
    val started: Boolean get() = value != null

    /** Why the last movement wasn't a rep. For debugging. */
    var rejected: String? = null
        private set

    fun reset() {
        direction = 0
        value = null
        out = false
        gap = 0.0
    }

    /** [signal] is null when it can't be measured. [band] is the model's low and high estimate. */
    fun update(t: Double, signal: Double?, band: Pair<Double, Double>? = null): RepEvent? {
        if (signal == null || !signal.isFinite()) {
            gap += Contract.STEP_S
            if (gap > maxGapS) reset()
            return null
        }
        gap = 0.0
        val old = value
        val v = if (old == null) signal else old + alpha * (signal - old)
        value = v
        val low = v - (signal - (band?.first ?: signal))
        val high = v + ((band?.second ?: signal) - signal)
        if (old == null) {
            from = v
            return null
        }
        if (!out) {
            if (direction == 0 && abs(v - from) >= aMin) direction = if (v > from) 1 else -1
            if (direction != 0 && (v - from) * direction >= aMin) {
                out = true
                tStart = t
                newPeak(t, v, low to high)
            } else if (direction != 0 && (v - from) * direction < 0) {
                from = v
            }
            return null
        }
        if ((v - peak) * direction > 0) {
            newPeak(t, v, low to high)
            return null
        }
        if ((v - trough) * direction < 0) {
            trough = v
            tTrough = t
            troughBand = low to high
        }
        if ((peak - v) * direction >= max(turn, Tolerance.RETURN_SHARE * (peak - from) * direction)) {
            val event = event(t, v, low to high, complete = true)
            out = false
            from = v
            if (event.duration >= Tolerance.MIN_REP_S) return event
            rejected = "too quick"
            return null
        }
        if ((peak - trough) * direction >= turn && (v - trough) * direction >= turn) {
            // Going out again without having come back.
            val event = event(tTrough, trough, troughBand, complete = false)
            tStart = tTrough
            newPeak(t, v, low to high)
            rejected = "didn't come back"
            return event.takeIf { it.duration >= Tolerance.MIN_REP_S }
        }
        return null
    }

    private fun newPeak(t: Double, v: Double, band: Pair<Double, Double>) {
        peak = v
        tPeak = t
        peakBand = band
        trough = v
        tTrough = t
        troughBand = band
    }

    private fun event(tEnd: Double, end: Double, endBand: Pair<Double, Double>, complete: Boolean) = RepEvent(
        tStart, tPeak, tEnd, from, peak, end, direction, complete,
        peakBand.first, peakBand.second, endBand.first, endBand.second,
    )
}
