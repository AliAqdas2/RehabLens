package com.rehablens.core.live

import com.rehablens.core.Contract
import com.rehablens.core.counter.CircleCounter
import com.rehablens.core.counter.CounterParams
import com.rehablens.core.counter.RepCounter
import com.rehablens.core.counter.RepEvent
import com.rehablens.core.display.toDisplay
import com.rehablens.core.features.AngRingBuffer
import com.rehablens.core.features.chainVisibility
import com.rehablens.core.features.pythonMod
import com.rehablens.core.features.routeFeatures
import com.rehablens.core.features.secondarySignal
import kotlin.math.abs

/** One 15 Hz step of raw pose, as the models were trained on. */
internal class Sample(
    val tS: Double,
    val world: Array<DoubleArray>,
    val vis: DoubleArray,
    val detected: Boolean,
    /** False while the phone is tilted: directions relative to "up" can't be trusted then. */
    val upright: Boolean,
    /** False before the patient is ready. That part only shows whether they were at rest. */
    val counts: Boolean = true,
)

/** Measures and counts one exercise within one set, with the bundle's method and parameters. */
internal class ExerciseTracker(
    val exercise: Exercise,
    private val models: SessionModels,
    private val minChainVisibility: Double,
) {
    private val method = exercise.counter.method
    private val angles = AngRingBuffer().also { it.clear(exercise.route) }
    private val repCounter = exercise.counter.params?.let {
        RepCounter(CounterParams(it.aMin, it.h, it.rRet, it.minRepS, it.refractoryS, it.maxGapS, it.emaAlpha))
    }
    private val circleCounter =
        exercise.counter.circle?.let { CircleCounter(it.minRadius, it.minRepS, it.maxGapS) }
    private val arm = Contract.CHAIN_IDX.getValue("upper" to exercise.side)
    private var lastAzimuth: Double? = null
    private var unwrapped = 0.0

    // Was the patient at rest when the counter took its start value?
    private var stillFrom: Double? = null
    private var smoothed: Double? = null
    private var stillSteps = 0
    private var moved = false
    private var wasStarted = false

    /**
     * Where the patient rests, and which way they move from there. The counter's own start value isn't
     * used for this, because it drifts by a few degrees with every rep.
     */
    private var rest: Double? = null
    private var direction = 0
    private var heldSteps = 0

    val events = mutableListOf<RepEvent>()
    private val ranges = mutableListOf<Double?>()
    val cues = mutableMapOf<String, Int>()

    /** Out and all the way back. Only these count for the patient. */
    val completeReps: Int get() = events.count { it.completeReturn }
    var lastT = Double.NEGATIVE_INFINITY
        private set

    /** Current counter signal: package angle, or unwrapped azimuth. Null when not measurable. */
    var signal: Double? = null
        private set

    /**
     * Where a typical rep ends is only known if measuring began at rest. Someone already moving
     * would get it backwards or too small, so ranges, cues and the guide stay off.
     * Counting is not affected.
     */
    val startKnown: Boolean get() = stillSteps >= STILL_STEPS

    /** The patient has to hold still in the starting position before a guide is possible. */
    val needsStart: Boolean get() = !isCircle && rest == null
    val isCircle: Boolean get() = circleCounter != null

    val displayAngle: Double?
        get() = if (exercise.angleShown) signal?.let(::display) else null

    val typicalRange: AngleRange?
        get() {
            val band = exercise.typical
            val base = rest
            if (!exercise.angleShown || band == null || base == null || direction == 0) return null
            val a = display((base + direction * band.excursionP10).coerceIn(0.0, 180.0))
            val b = display((base + direction * band.excursionP90).coerceIn(0.0, 180.0))
            return AngleRange(minOf(a, b), maxOf(a, b))
        }

    /** Signal value at the end of a typical rep, for the guide figure. */
    val guideSignal: Double?
        get() {
            val band = exercise.typical ?: return null
            val base = rest ?: return null
            if (direction == 0) return null
            val end = base + direction * band.excursionP50
            return if (method == "angle") end.coerceIn(0.0, 180.0) else end
        }

    /** Feed the next step. Returns the rep it completes, if any. Not [measurable] means: skip this step. */
    fun feed(s: Sample, measurable: Boolean = true): RepEvent? {
        lastT = s.tS
        val ok = measurable && s.detected && s.upright
        val event = if (method == "angle") {
            angles.push(routeFeatures(s.world, s.vis, s.detected, exercise.route))
            val valid = ok && chainVisibility(s.vis, exercise.route) >= minChainVisibility
            val q = if (valid) models.angle(angles.asFlat()) else null
            signal = q?.get(1)
            if (s.counts) {
                repCounter!!.update(s.tS, q?.get(1) ?: Double.NaN, q != null, q?.let { it[0] to it[2] })
            } else {
                null
            }
        } else {
            val (azimuth, radius) =
                secondarySignal(method, s.world[arm.first], s.world[arm.second], s.world[arm.third])
            val known = ok && azimuth.isFinite()
            if (circleCounter != null) {
                signal = azimuth.takeIf { known }
                if (s.counts) circleCounter.update(s.tS, azimuth, radius, known) else null
            } else {
                // Same as the Python reference: unwrap, and ignore directions close to vertical.
                if (known) unwrap(azimuth)
                val valid = known && radius >= MIN_HORIZONTAL
                signal = if (valid) unwrapped else null
                if (s.counts) repCounter!!.update(s.tS, unwrapped, valid) else null
            }
        }
        checkStart()
        if (event != null) {
            events += event
            ranges += event.excursion.takeIf { exercise.angleShown && startKnown }
        }
        return event
    }

    /** Follow the signal from just before the counter takes its start value to just after. */
    private fun checkStart() {
        val params = exercise.counter.params ?: return
        val started = repCounter!!.baseline != null
        if (wasStarted && !started) forgetStart() // the counter began anew after a gap
        wasStarted = started
        val raw = signal ?: return
        val value = smoothed.let { if (it == null) raw else it + params.emaAlpha * (raw - it) }
        smoothed = value
        learnRest(value, started, params.aMin)
        if (startKnown && started) return
        val from = stillFrom
        if (from != null && abs(value - from) <= STILL_DEG) {
            if (!moved) stillSteps++
            heldSteps++
        } else {
            if (started && from != null) moved = true
            stillFrom = value
            stillSteps = 0
            heldSteps = 0
        }
    }

    /** Measuring began at rest, or the patient held still later. The next movement gives the direction. */
    private fun learnRest(value: Double, started: Boolean, aMin: Double) {
        val known = rest
        if (known == null) {
            if ((startKnown && started) || heldSteps >= HOLD_STEPS) rest = value
        } else if (direction == 0 && abs(value - known) >= aMin) {
            direction = if (value > known) 1 else -1
        }
    }

    private fun forgetStart() {
        stillFrom = null
        smoothed = null
        stillSteps = 0
        moved = false
        wasStarted = false
        heldSteps = 0
        rest = null
        direction = 0
    }

    private fun unwrap(azimuth: Double) {
        val last = lastAzimuth
        unwrapped = if (last == null) azimuth else unwrapped + pythonMod(azimuth - last + 180.0, 360.0) - 180.0
        lastAzimuth = azimuth
    }

    /** Pause or leave: drop the rep in progress but keep the finished ones. */
    fun breakOff() {
        repCounter?.reset()
        repCounter?.direction = 0 // learned again from the next start, in case this one was wrong
        forgetStart()
        circleCounter?.reset()
        angles.clear(exercise.route)
        lastAzimuth = null
        signal = null
    }

    fun result(target: SetTarget?) = SetResult(
        setIndex = target?.let { it.set - 1 } ?: 0,
        exerciseId = exercise.id,
        exerciseName = exercise.name,
        side = exercise.side,
        counterStatus = exercise.counterStatus,
        reps = events.zip(ranges).filter { (event, _) -> event.completeReturn }
            .map { (event, range) -> RepResult(event.duration, range) },
        cues = cues.toMap(),
        planItemId = target?.planned?.id,
        targetReps = target?.reps,
        incompleteReps = events.size - completeReps,
    )

    private fun display(packageDeg: Double) = toDisplay(exercise.target, packageDeg, packageDeg, packageDeg).q50

    private companion object {
        const val MIN_HORIZONTAL = 0.25

        /** At rest: 1.5 s within 5 degrees. A typical rep of any exercise moves much further in that time. */
        const val STILL_STEPS = 22
        const val STILL_DEG = 5.0

        /** 3 s. Longer than at rest above, because people also pause at the far end of a rep. */
        const val HOLD_STEPS = 45
    }
}
