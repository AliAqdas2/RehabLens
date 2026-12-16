package com.rehablens.core.counter

import com.rehablens.core.Contract
import com.rehablens.core.features.pythonMod
import kotlin.math.abs
import kotlin.math.sign

data class CounterParams(
    val aMin: Double,
    val h: Double,
    val rRet: Double = 0.35,
    val minRepS: Double = 0.8,
    val refractoryS: Double = 0.3,
    val maxGapS: Double = 1.0,
    val emaAlpha: Double = 0.4,
    val baselineDrift: Double = 0.005,
)

data class RepEvent(
    val tStart: Double,
    val tPeak: Double,
    val tEnd: Double,
    val baseline: Double,
    val peak: Double,
    val endValue: Double,
    val direction: Int,
    val completeReturn: Boolean,
    val peakLo: Double = Double.NaN,
    val peakHi: Double = Double.NaN,
    val endLo: Double = Double.NaN,
    val endHi: Double = Double.NaN,
) {
    val duration: Double get() = tEnd - tStart
    val excursion: Double get() = (peak - baseline) * direction
}

class RepCounter(private val p: CounterParams) {
    var direction: Int = 0
    private var state = "READY"
    private var s: Double? = null
    /** Rest value the current cycle is measured from; null until the first valid sample. */
    var baseline: Double? = null
        private set
    private var peak = 0.0
    private var trough = 0.0
    private var tStart = 0.0
    private var tPeak = 0.0
    private var tTrough = 0.0
    private var peakBand = Double.NaN to Double.NaN
    private var troughBand = Double.NaN to Double.NaN
    private var gap = 0.0
    private var lastCountT = -1e9

    fun reset() {
        state = "READY"
        s = null
        baseline = null
        peak = 0.0
        trough = 0.0
        tStart = 0.0
        tPeak = 0.0
        tTrough = 0.0
        peakBand = Double.NaN to Double.NaN
        troughBand = Double.NaN to Double.NaN
        gap = 0.0
        lastCountT = -1e9
    }

    private fun emit(tEnd: Double, endValue: Double, endBand: Pair<Double, Double>, complete: Boolean): RepEvent? {
        val ok = (tEnd - tStart) >= p.minRepS && (tEnd - lastCountT) >= p.refractoryS
        if (!ok) return null
        lastCountT = tEnd
        return RepEvent(
            tStart, tPeak, tEnd, baseline!!, peak, endValue, direction, complete,
            peakBand.first, peakBand.second, endBand.first, endBand.second,
        )
    }

    fun update(
        t: Double,
        value: Double,
        valid: Boolean = true,
        band: Pair<Double, Double>? = null,
    ): RepEvent? {
        if (!valid || !value.isFinite()) {
            gap += Contract.STEP_S
            if (gap > p.maxGapS) {
                val d = direction
                reset()
                direction = d
            }
            return null
        }
        gap = 0.0
        val rawBand = band ?: (value to value)
        val a = p.emaAlpha
        s = if (s == null) value else a * value + (1 - a) * s!!
        val sv = s!!
        val b = (sv - (value - rawBand.first)) to (sv + (rawBand.second - value))
        if (baseline == null) {
            baseline = sv
            return null
        }
        if (state == "READY") {
            val dev = sv - baseline!!
            if (direction == 0 && abs(dev) >= p.aMin) {
                direction = if (dev > 0) 1 else -1
            }
            if (direction != 0 && dev * direction >= p.aMin) {
                state = "OUTBOUND"
                peak = sv
                tPeak = t
                peakBand = b
                tStart = t
            } else if (abs(dev) < p.aMin) {
                val k = p.baselineDrift
                baseline = (1 - k) * baseline!! + k * sv
            }
            return null
        }
        val d = direction
        if (state == "OUTBOUND") {
            if ((sv - peak) * d > 0) {
                peak = sv
                tPeak = t
                peakBand = b
            } else if ((peak - sv) * d >= p.h) {
                state = "RETURN"
                trough = sv
                tTrough = t
                troughBand = b
            }
            return null
        }
        if ((sv - peak) * d > 0) {
            state = "OUTBOUND"
            peak = sv
            tPeak = t
            peakBand = b
            return null
        }
        if ((trough - sv) * d > 0) {
            trough = sv
            tTrough = t
            troughBand = b
        }
        val excursion = (peak - baseline!!) * d
        if ((sv - baseline!!) * d <= p.rRet * excursion) {
            val ev = emit(t, sv, b, true)
            state = "READY"
            return ev
        }
        if ((sv - trough) * d >= p.h) {
            val ev = emit(tTrough, trough, troughBand, false)
            state = "OUTBOUND"
            peak = sv
            tPeak = t
            peakBand = b
            tStart = tTrough
            return ev
        }
        return null
    }
}

class CircleCounter(
    private val minRadius: Double = 0.25,
    private val minRepS: Double = 0.8,
    private val maxGapS: Double = 1.0,
) {
    private var prev: Double? = null
    private var cum = 0.0
    private var cumLast = 0.0
    private var tLast = 0.0
    private var gap = 0.0

    fun reset() {
        prev = null
        cum = 0.0
        cumLast = 0.0
        tLast = 0.0
        gap = 0.0
    }

    fun update(t: Double, az: Double, radius: Double, valid: Boolean = true): RepEvent? {
        if (!valid || !az.isFinite() || radius < minRadius) {
            gap += Contract.STEP_S
            if (gap > maxGapS) {
                reset()
                tLast = t
            }
            return null
        }
        gap = 0.0
        if (prev == null) {
            prev = az
            tLast = t
            return null
        }
        val delta = pythonMod(az - prev!! + 180.0, 360.0) - 180.0
        prev = az
        cum += delta
        if (abs(cum - cumLast) >= 360.0) {
            var ev: RepEvent? = null
            if (t - tLast >= minRepS) {
                ev = RepEvent(tLast, t, t, 0.0, 360.0, 0.0, 1, true)
            }
            cumLast += 360.0 * sign(cum - cumLast)
            tLast = t
            return ev
        }
        return null
    }
}
