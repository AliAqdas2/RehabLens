package com.rehablens.core.session

import com.rehablens.core.Contract
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.counter.CircleCounter
import com.rehablens.core.counter.CounterParams
import com.rehablens.core.counter.RepCounter
import com.rehablens.core.counter.RepEvent
import com.rehablens.core.cues.CueArbiter
import com.rehablens.core.cues.formatCue
import com.rehablens.core.cues.mismatchCue
import com.rehablens.core.cues.poorTracking
import com.rehablens.core.cues.repCues
import com.rehablens.core.decision.StableDecider
import com.rehablens.core.display.toDisplay
import com.rehablens.core.features.AngRingBuffer
import com.rehablens.core.features.RecRingBuffer
import com.rehablens.core.features.chainVisibility
import com.rehablens.core.features.recFeatures
import com.rehablens.core.features.routeFeatures
import com.rehablens.core.features.secondarySignal

data class PoseSample(
    val world: Array<DoubleArray>,
    val vis: DoubleArray,
    val detected: Boolean,
)

data class ModelOutputs(
    val classProbs: DoubleArray,
    val sideProbs: DoubleArray,
    val postureProbs: DoubleArray,
    val quantiles: DoubleArray?,
)

data class UiSnapshot(
    val exerciseId: String?,
    val exerciseName: String?,
    val side: String?,
    val posture: String?,
    val detecting: Boolean,
    val notSure: Boolean,
    val angleLabel: String?,
    val angleQ50: Double?,
    val angleQ05: Double?,
    val angleQ95: Double?,
    val reps: Int,
    val counterStatus: String?,
    val cue: String?,
    val tiltWarning: Boolean,
    val debugFps: Double,
    val debugPoseMs: Double,
    val debugTopProb: Double,
    val debugTiltDeg: Double,
)

fun interface ModelRunner {
    fun run(recWindow: FloatArray, angWindow: FloatArray, routeActive: Boolean): ModelOutputs
}

class SessionLogic(
    private val bundle: MvpBundle,
    private val models: ModelRunner,
    private val experimentalTips: Boolean = false,
) {
    private val recBuf = RecRingBuffer()
    private val angBuf = AngRingBuffer()
    private val decider = StableDecider(bundle.policy.decision.pMin, bundle.policy.decision.dwellSteps)
    private val arbiter = CueArbiter(bundle.policy.cueCooldownS)
    private var activeRoute: Int? = null
    private var repCounter: RepCounter? = null
    private var circleCounter: CircleCounter? = null
    private var reps = 0
    private val detectedHist = ArrayDeque<Boolean>()
    val visHist = ArrayDeque<Double>()
    var assignedExercise: String? = null
    var tiltOverThreshold: Boolean = false
    var tiltDeg: Double = 0.0
    var lastFps: Double = 0.0
    var lastPoseMs: Double = 0.0
    private var lastCue: String? = null

    fun step(t: Double, pose: PoseSample): UiSnapshot {
        recBuf.push(recFeatures(pose.world, pose.vis, pose.detected))
        val recFlat = recBuf.asFlat()
        val currentRoute = activeRoute ?: 0
        angBuf.push(routeFeatures(pose.world, pose.vis, pose.detected, currentRoute))
        val out = models.run(recFlat, angBuf.asFlat(), activeRoute != null)

        val stable = decider.update(out.classProbs)
        if (stable != null) {
            val ex = Contract.EXERCISES[stable]
            val route = bundle.catalog.getValue(ex).route
            if (activeRoute != route) {
                activeRoute = route
                angBuf.clear(route)
                angBuf.push(routeFeatures(pose.world, pose.vis, pose.detected, route))
                resetCounters(ex)
                reps = 0
            }
        } else if (decider.stable == null && activeRoute != null) {
            activeRoute = null
            resetCounters(null)
            reps = 0
        }

        val routeIdx = activeRoute
        val exId = stable?.let { Contract.EXERCISES[it] }
        val catalog = exId?.let { bundle.catalog[it] }
        val q = out.quantiles
        var event: RepEvent? = null
        if (exId != null && catalog != null && routeIdx != null) {
            val cfg = bundle.policy.counter.getValue(exId)
            when (cfg.method) {
                "angle" -> {
                    if (q != null && !tiltOverThreshold) {
                        val valid = pose.detected &&
                            chainVisibility(pose.vis, routeIdx) >= bundle.policy.minChainVisibility
                        event = repCounter?.update(t, q[1], valid, q[0] to q[2])
                    }
                }
                "upper_arm_azimuth", "forearm_azimuth" -> {
                    val (i0, i1, i2) = Contract.CHAIN_IDX.getValue("upper" to catalog.side)
                    val (az, _) = secondarySignal(cfg.method, pose.world[i0], pose.world[i1], pose.world[i2])
                    event = repCounter?.update(t, az, pose.detected && az.isFinite())
                }
                "wrist_circle" -> {
                    val (i0, i1, i2) = Contract.CHAIN_IDX.getValue("upper" to catalog.side)
                    val (az, r) = secondarySignal("wrist_circle", pose.world[i0], pose.world[i1], pose.world[i2])
                    event = circleCounter?.update(t, az, r, pose.detected && az.isFinite())
                }
            }
        }
        if (event != null) {
            reps += 1
            val fromRep = if (exId != null) repCues(event, exId, bundle.policy) else emptyList()
            lastCue = arbiter.pick(t, fromRep, experimentalTips)?.let { formatCue(it, bundle.cueText) }
        }

        detectedHist.addLast(pose.detected)
        visHist.addLast(if (routeIdx != null) chainVisibility(pose.vis, routeIdx) else 0.0)
        while (detectedHist.size > bundle.policy.poorTrackingWindowSteps) detectedHist.removeFirst()
        while (visHist.size > bundle.policy.poorTrackingWindowSteps) visHist.removeFirst()

        val candidates = mutableListOf<String>()
        if (poorTracking(
                detectedHist.toBooleanArray(),
                visHist.toDoubleArray(),
                bundle.policy,
            )
        ) {
            candidates += "poor_tracking"
        }
        mismatchCue(stable, assignedExercise)?.let { candidates += it }
        if (candidates.isNotEmpty()) {
            lastCue = arbiter.pick(t, candidates, experimentalTips)?.let { formatCue(it, bundle.cueText) } ?: lastCue
        }

        val showAngle = exId != null &&
            exId in Contract.ANGLE_SHOWN &&
            !tiltOverThreshold &&
            q != null &&
            pose.detected
        val display = if (showAngle && catalog != null && q != null) {
            toDisplay(catalog.target, q[0], q[1], q[2])
        } else {
            null
        }
        val topProb = out.classProbs.maxOrNull() ?: 0.0
        val notSure = stable == null && topProb < bundle.policy.decision.pMin
        return UiSnapshot(
            exerciseId = exId,
            exerciseName = catalog?.name,
            side = catalog?.side,
            posture = catalog?.posture,
            detecting = stable == null && !notSure,
            notSure = notSure,
            angleLabel = display?.label,
            angleQ50 = display?.q50,
            angleQ05 = display?.q05,
            angleQ95 = display?.q95,
            reps = reps,
            counterStatus = exId?.let { bundle.policy.status[it]?.counter },
            cue = lastCue,
            tiltWarning = tiltOverThreshold,
            debugFps = lastFps,
            debugPoseMs = lastPoseMs,
            debugTopProb = topProb,
            debugTiltDeg = tiltDeg,
        )
    }

    private fun resetCounters(exercise: String?) {
        repCounter = null
        circleCounter = null
        if (exercise == null) return
        val cfg = bundle.policy.counter.getValue(exercise)
        if (cfg.method == "wrist_circle") {
            val c = cfg.circle
            circleCounter = CircleCounter(c?.minRadius ?: 0.25, c?.minRepS ?: 0.8, c?.maxGapS ?: 1.0)
        } else {
            val p = cfg.params ?: return
            val rc = RepCounter(
                CounterParams(
                    aMin = p.aMin,
                    h = p.h,
                    rRet = p.rRet,
                    minRepS = p.minRepS,
                    refractoryS = p.refractoryS,
                    maxGapS = p.maxGapS,
                    emaAlpha = p.emaAlpha,
                ),
            )
            repCounter = rc
        }
    }
}

private fun ArrayDeque<Boolean>.toBooleanArray(): BooleanArray {
    val out = BooleanArray(size)
    forEachIndexed { i, v -> out[i] = v }
    return out
}

private fun ArrayDeque<Double>.toDoubleArray(): DoubleArray {
    val out = DoubleArray(size)
    forEachIndexed { i, v -> out[i] = v }
    return out
}
