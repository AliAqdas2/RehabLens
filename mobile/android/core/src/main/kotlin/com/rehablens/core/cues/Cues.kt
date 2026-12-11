package com.rehablens.core.cues

import com.rehablens.core.Contract
import com.rehablens.core.bundle.Policy
import com.rehablens.core.counter.RepEvent
import kotlin.math.max

val CUE_PRIORITY = listOf(
    "poor_tracking",
    "wrong_side",
    "wrong_exercise",
    "below_goal",
    "goal_reached",
    "incomplete_return",
    "below_typical",
    "too_fast",
    "tip_torso_lean",
    "tip_shoulder_shrug",
)

val EXPERIMENTAL_CUES = setOf("tip_torso_lean", "tip_shoulder_shrug")

fun excursionInterval(ev: RepEvent): Pair<Double, Double> {
    if (!ev.peakLo.isFinite() || !ev.peakHi.isFinite()) {
        val x = ev.excursion
        return x to x
    }
    val a = (ev.peakLo - ev.baseline) * ev.direction
    val b = (ev.peakHi - ev.baseline) * ev.direction
    return minOf(a, b) to maxOf(a, b)
}

fun returnResidualInterval(ev: RepEvent): Pair<Double, Double> {
    if (!ev.endLo.isFinite() || !ev.endHi.isFinite()) {
        val x = (ev.endValue - ev.baseline) * ev.direction
        return x to x
    }
    val a = (ev.endLo - ev.baseline) * ev.direction
    val b = (ev.endHi - ev.baseline) * ev.direction
    return minOf(a, b) to maxOf(a, b)
}

fun repCues(
    ev: RepEvent,
    exercise: String,
    policy: Policy,
    goalExcursion: Double? = null,
): List<String> {
    val cues = mutableListOf<String>()
    val bands = policy.typical[exercise]
    if (exercise in Contract.ANGLE_SHOWN && bands != null) {
        val (lo, hi) = excursionInterval(ev)
        if (goalExcursion != null) {
            if (hi < goalExcursion) cues.add("below_goal")
            else if (lo >= goalExcursion) cues.add("goal_reached")
        } else if (hi < bands.excursionP10) {
            cues.add("below_typical")
        }
        val (rLo, _) = returnResidualInterval(ev)
        if (rLo > policy.incompleteReturnFrac * max(ev.excursion, 1e-6)) {
            cues.add("incomplete_return")
        }
    }
    if (bands != null && ev.duration < bands.durationP5) {
        cues.add("too_fast")
    }
    return cues
}

fun mismatchCue(stableEx: Int?, assignedEx: String?): String? {
    if (stableEx == null || assignedEx.isNullOrEmpty()) return null
    val pred = Contract.EXERCISES[stableEx]
    if (pred == assignedEx) return null
    return if (Contract.SIDE_TWIN[assignedEx] == pred) "wrong_side" else "wrong_exercise"
}

fun poorTracking(
    detectedRecent: BooleanArray,
    chainVisRecent: DoubleArray,
    policy: Policy,
): Boolean {
    val n = policy.poorTrackingWindowSteps
    val dStart = (detectedRecent.size - n).coerceAtLeast(0)
    val vStart = (chainVisRecent.size - n).coerceAtLeast(0)
    val det = detectedRecent.sliceArray(dStart until detectedRecent.size)
    val vis = chainVisRecent.sliceArray(vStart until chainVisRecent.size)
    if (det.isNotEmpty() && det.all { !it }) return true
    val good = vis.filterIndexed { i, _ -> if (i < det.size) det[i] else true }
    if (good.isEmpty()) return false
    val sorted = good.sorted()
    val median = if (sorted.size % 2 == 1) {
        sorted[sorted.size / 2]
    } else {
        0.5 * (sorted[sorted.size / 2 - 1] + sorted[sorted.size / 2])
    }
    return median < policy.minChainVisibility
}

class CueArbiter(private val cooldownS: Double = 10.0) {
    private val last = mutableMapOf<String, Double>()

    fun pick(t: Double, candidates: List<String>, experimentalEnabled: Boolean = false): String? {
        for (cue in CUE_PRIORITY) {
            if (cue !in candidates) continue
            if (cue in EXPERIMENTAL_CUES && !experimentalEnabled) continue
            if (t - (last[cue] ?: -1e9) < cooldownS) continue
            last[cue] = t
            return cue
        }
        return null
    }
}

fun formatCue(
    cueId: String,
    templates: Map<String, String>,
    values: Map<String, String> = emptyMap(),
): String {
    var text = templates[cueId] ?: cueId
    for ((k, v) in values) {
        text = text.replace("{$k}", v)
    }
    return text
}
