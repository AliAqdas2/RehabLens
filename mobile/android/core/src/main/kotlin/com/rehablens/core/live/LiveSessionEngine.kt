package com.rehablens.core.live

import com.rehablens.core.Contract
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.counter.RepEvent
import com.rehablens.core.cues.CueArbiter
import com.rehablens.core.cues.formatCue
import com.rehablens.core.cues.repCues
import com.rehablens.core.features.RecRingBuffer
import com.rehablens.core.features.recFeatures
import java.util.Locale
import kotlin.math.ceil
import kotlin.math.roundToInt

/** What to draw over the camera for one frame. Empty until the exercise has its first complete rep. */
class OverlayFrame(
    val pose: SmoothedPose?,
    val guide: GuidePose? = null,
    val problemJoint: LandmarkName? = null,
    /** Text beside the problem joint. */
    val angle: Double? = null,
    val dimmed: Boolean = false,
)

/**
 * The whole live session, without camera or UI. Feed it poses with [onFrame] and time with [tick].
 *
 * The plan says which exercise is next, and only that one is counted. Left and right are followed together
 * unless the plan names a side. The recognizer only notices when the patient clearly does something else.
 * The first complete rep turns on the skeleton and the guide.
 * Safe to call from several threads.
 */
class LiveSessionEngine(
    private val bundle: MvpBundle,
    private val models: SessionModels,
    plan: SessionPlan,
) {
    private val exercises = exercisesFrom(bundle)
    private val smoother = PoseSmoother()
    private var recWindow = RecRingBuffer()
    private val arbiter = CueArbiter(bundle.policy.cueCooldownS)

    private val planned = plan.exercises.also { require(plan.hasWork) { "There is nothing to do" } }

    /** Sets done of each planned exercise, in the same order. */
    private val done = planned.map { it.setsDone }.toIntArray()
    private val skipped = HashSet<PlannedExercise>()

    /** Names of exercises with a complete rep in this session. */
    private val unlocked = HashSet<String>()

    /** The side that was last used for each exercise. */
    private val lastSide = HashMap<String, String>()

    /** One side of the selected exercise. */
    private inner class Limb(val exercise: Exercise) {
        val tracker = ExerciseTracker(exercise, models, bundle.policy.minChainVisibility)
        val guide = GuideBuilder(exercise)
        var last: RepEvent? = null

        /** Reps since the other side had one. */
        var inARow = 0
    }

    /** A rep that ended while the recognizer disagreed. Decided once it is sure. */
    private class Held(val limb: Limb, val rep: Rep, val tS: Double)

    private var limbs = emptyList<Limb>()
    private var active: Limb? = null
    private var ready = ReadyCheck(emptyList())
    private var check = MovementCheck(emptyList(), exercises)
    private var checkOff = false
    private val held = mutableListOf<Held>()
    private var lastRep = "-"

    /** The last moments before the patient was ready. */
    private val lead = ArrayDeque<Sample>()
    private val bodyFound = ArrayDeque<Boolean>()
    private var nextSampleMs: Double? = null

    private var started = false
    private var closed = false
    private var lastTick: Long? = null
    private var lastFrameT: Long? = null
    private var framesSinceTick = false
    private var sinceFrameMs = 0L
    private var remainingMs = 0L
    private var unseenSince: Long? = null
    private var goodSince: Long? = null
    private var cueShownAt = 0L
    private var pausedFrom: SessionStatus? = null
    private var dimSince: Long? = null
    private var visibilityEma: Double? = null
    private val finished = mutableListOf<SetResult>()

    @Volatile
    var state = SessionState(SessionStatus.GET_READY, nextSet(planned.first { it.open }))
        private set

    @Volatile
    var overlay = OverlayFrame(null)
        private set

    init {
        select(state.target)
    }

    /** Begin waiting for the patient. Until then nothing happens. */
    @Synchronized
    fun start() {
        started = true
    }

    /** True while poses are needed. The source can rest otherwise. */
    val needsPoses: Boolean
        get() = when (state.status) {
            SessionStatus.GET_READY, SessionStatus.COUNTING, SessionStatus.GUIDED, SessionStatus.LOST_BODY -> true
            SessionStatus.PAUSED, SessionStatus.SET_COMPLETE, SessionStatus.DONE -> false
        }

    /** True while the phone leans too far from upright for angles and directions to be trusted. */
    @Synchronized
    fun setTilted(tilted: Boolean) {
        if (state.tilted != tilted) state = state.copy(tilted = tilted)
    }

    /** Advance timers. [nowMs] is any monotonic clock; it need not match the frame timestamps. */
    @Synchronized
    fun tick(nowMs: Long) {
        val dt = lastTick?.let { (nowMs - it).coerceAtLeast(0) } ?: 0
        lastTick = nowMs
        sinceFrameMs = if (framesSinceTick) 0 else sinceFrameMs + dt
        framesSinceTick = false
        if (!started) return
        when (state.status) {
            SessionStatus.SET_COMPLETE -> {
                remainingMs -= dt
                if (remainingMs <= 0) finishRest() else state = state.copy(secondsLeft = seconds(remainingMs))
            }
            else -> if (state.status.following && sinceFrameMs > STALL_MS) loseBody()
        }
    }

    @Synchronized
    fun onFrame(frame: PoseFrame) {
        val previous = lastFrameT
        if (closed || !needsPoses || (previous != null && frame.t <= previous)) return
        lastFrameT = frame.t
        framesSinceTick = true
        val pose = smoother.smooth(frame)
        val seen = limbSeen(pose)
        updateLightHint(frame)

        if (state.status == SessionStatus.GET_READY) {
            if (started) sample(frame, seen)
            return
        }
        updateStatus(frame.t, seen)
        sample(frame, seen)
        if (state.status == SessionStatus.SET_COMPLETE) return // this frame finished the set
        publish(frame.t, pose, seen)
    }

    /** Only the working limb has to be visible: seated and lying patients may not show everything. */
    private fun limbSeen(pose: SmoothedPose): Boolean {
        val known = active?.takeIf { it.tracker.completeReps > 0 }
        return if (known != null) known.seenIn(pose) else limbs.any { it.seenIn(pose) }
    }

    private fun Limb.seenIn(pose: SmoothedPose) = exercise.chain.all { pose[it] != null }

    private fun updateStatus(t: Long, seen: Boolean) {
        if (seen) {
            unseenSince = null
            val since = goodSince ?: t.also { goodSince = it }
            if (state.status == SessionStatus.LOST_BODY && t - since >= REGAIN_MS) {
                state = state.copy(status = following())
            }
        } else {
            goodSince = null
            val since = unseenSince ?: t.also { unseenSince = it }
            clearCue() // no cue without a clear view, not even for a moment
            if (t - since >= LOSE_MS) loseBody()
        }
    }

    /** What following the patient means right now. */
    private fun following(): SessionStatus =
        if (state.target.planned.exerciseName in unlocked) SessionStatus.GUIDED else SessionStatus.COUNTING

    /** Turn camera frames into the steady 15 Hz steps the models were trained on. */
    private fun sample(frame: PoseFrame, seen: Boolean) {
        val due = nextSampleMs
        // Half a millisecond of slack, because frame times are whole milliseconds.
        if (due != null && frame.t < due - 0.5) return
        val counts = state.status != SessionStatus.GET_READY
        if (due != null && frame.t - due > MAX_GAP_MS) {
            // Frames were missing. Tell the models so, instead of joining the two ends.
            val missed = ((frame.t - due) / STEP_MS).toInt().coerceAtMost(Contract.REC_WINDOW)
            for (i in missed downTo 1) {
                step(Sample((frame.t - i * STEP_MS) / 1000, NO_WORLD, NO_VISIBILITY, false, !state.tilted, counts), false)
            }
        }
        // Stay on the 15 Hz grid, unless we are just starting or the camera is slower than that.
        nextSampleMs = if (due == null || frame.t - due > STEP_MS) frame.t + STEP_MS else due + STEP_MS
        val world = frame.world
        val detected = frame.landmarks.size == 33 && world != null && world.size == 33
        step(
            Sample(
                frame.t / 1000.0,
                if (detected) Array(33) { world!![it].toDoubleArray() } else NO_WORLD,
                if (detected) DoubleArray(33) { frame.landmarks[it].visibility } else NO_VISIBILITY,
                detected,
                !state.tilted,
                counts,
            ),
            seen,
        )
    }

    private fun step(s: Sample, seen: Boolean) {
        bodyFound.addLast(s.detected)
        if (bodyFound.size > SEEN_STEPS) bodyFound.removeFirst()
        if (!s.counts) {
            lead.addLast(s)
            while (lead.first().tS < s.tS - LEAD_S) lead.removeFirst()
            // Walking in and sitting down end here: counting starts with the next sample.
            if (ready.feed(s, seen)) {
                for (limb in limbs) lead.forEach { limb.tracker.feed(it) }
                lead.clear()
                sinceFrameMs = 0
                state = state.copy(status = following())
            }
            return
        }
        recWindow.push(recFeatures(s.world, s.vis, s.detected))
        if (!checkOff) {
            check.feed(if (bodySeen()) models.recognize(recWindow.asFlat()) else null)
            if (check.different !== state.different) {
                if (check.different != null) clearCue()
                state = state.copy(different = check.different)
            }
            settleHeld()
            if (!state.status.following && state.status != SessionStatus.LOST_BODY) return
        }
        for (limb in limbs) {
            val rep = limb.tracker.feed(s, measurable = state.status.following) ?: continue
            onRep(limb, rep, s.tS)
            if (state.status == SessionStatus.SET_COMPLETE) return
        }
    }

    /** The recognizer names some exercise even for an empty picture, so only ask it about a visible body. */
    private fun bodySeen(): Boolean =
        state.status.following && bodyFound.size == SEEN_STEPS && bodyFound.count { it } >= SEEN_STEPS * SEEN_SHARE

    private fun settleHeld() {
        if (held.isEmpty() || check.doubting) return
        val reps = held.toList()
        held.clear()
        if (check.different != null) {
            lastRep = "not counted: other exercise"
            return
        }
        for (h in reps) {
            accept(h.limb, h.rep, h.tS)
            if (state.status == SessionStatus.SET_COMPLETE) return
        }
    }

    private fun onRep(limb: Limb, rep: Rep, tS: Double) {
        when {
            checkOff -> accept(limb, rep, tS)
            check.different != null -> lastRep = "not counted: other exercise"
            check.doubting -> held += Held(limb, rep, tS)
            else -> accept(limb, rep, tS)
        }
    }

    private fun accept(limb: Limb, rep: Rep, tS: Double) {
        val event = rep.event
        val other = limbs.firstOrNull { it !== limb }
        if (other?.last?.let { sameTime(it, event) } == true) {
            lastRep = "not counted: both sides at once"
            return
        }
        limb.tracker.add(rep)
        lastRep = String.format(
            Locale.US, "%s %s %.0f° in %.1f s", if (event.completeReturn) "counted" else "not counted: didn't come back",
            limb.exercise.side, event.excursion, event.duration,
        )
        val target = state.target
        if (event.completeReturn) {
            limb.last = event
            limb.inARow++
            other?.inARow = 0
            unlocked += limb.exercise.name
            // One stray rep of the other side doesn't replace the side that is being counted.
            val before = active
            if (before == null || before.tracker.completeReps == 0 || limb.inARow >= 2 ||
                limb.tracker.completeReps == target.reps
            ) {
                active = limb
                lastSide[limb.exercise.name] = limb.exercise.side
            }
        }
        showTip(limb, event, tS)
        val shown = active ?: return
        state = state.copy(
            exercise = shown.exercise,
            repCount = shown.tracker.completeReps,
            status = if (state.status.following) following() else state.status,
        )
        if (target.reps != null && shown.tracker.completeReps >= target.reps!!) completeSet()
    }

    /** True if two reps mostly happened together, as when both legs move. */
    private fun sameTime(a: RepEvent, b: RepEvent): Boolean =
        minOf(a.tEnd, b.tEnd) - maxOf(a.tStart, b.tStart) > 0.5 * minOf(a.duration, b.duration)

    private fun showTip(limb: Limb, event: RepEvent, tS: Double) {
        val exercise = limb.exercise
        // A rep ends while the limb is still coming back, so a completed return can look incomplete at that
        // moment. Use the tip exactly when the rep isn't counted.
        val candidates = repCues(event, exercise.id, bundle.policy) - "incomplete_return" +
            if (event.completeReturn) emptyList() else listOf("incomplete_return")
        // Return, range and timing are all measured from the start.
        if (!limb.tracker.startKnown || (active != null && active !== limb)) return
        val id = arbiter.pick(tS, candidates) ?: return
        limb.tracker.cues.merge(id, 1, Int::plus)
        cueShownAt = (tS * 1000).toLong()
        state = state.copy(
            activeCue = RepCue(id, formatCue(id, bundle.cueText), cueDetail(id, event, exercise), exercise.mainJoint),
            cueSerial = state.cueSerial + 1,
        )
    }

    private val PlannedExercise.open: Boolean get() = done[planned.indexOf(this)] < sets && this !in skipped
    private fun nextSet(p: PlannedExercise) = SetTarget(p, done[planned.indexOf(p)] + 1)

    /** The same exercise again if it has sets left, otherwise the next one in the plan. */
    private fun upcoming(): SetTarget? =
        (state.target.planned.takeIf { it.open } ?: planned.firstOrNull { it.open })?.let(::nextSet)

    private fun select(target: SetTarget) {
        val chosen = exercises.filter(target.planned::accepts)
        require(chosen.isNotEmpty()) { "Unknown exercise ${target.planned.exerciseName}" }
        if (target.planned != state.target.planned) checkOff = false
        limbs = chosen.map(::Limb)
        active = limbs.singleOrNull() ?: limbs.firstOrNull { it.exercise.side == lastSide[it.exercise.name] }
        ready = ReadyCheck(chosen)
        check = MovementCheck(chosen, exercises)
        state = state.copy(target = target, exercise = active?.exercise, repCount = 0, next = null, different = null)
    }

    /** The patient says they are doing the selected exercise. Believe them for as long as it is selected. */
    @Synchronized
    fun countAnyway() {
        checkOff = true
        check.reset()
        state = state.copy(different = null)
        settleHeld()
    }

    /** Leave the selected exercise for today and go on with the next one. */
    @Synchronized
    fun skipExercise() {
        if (state.status == SessionStatus.DONE || state.next != null) return
        pausedFrom = null
        stopMeasuring()
        saveSet()
        skipped += state.target.planned
        val next = upcoming()
        if (next == null) {
            state = state.copy(status = SessionStatus.DONE, secondsLeft = 0)
        } else {
            select(next)
            getReady()
        }
    }

    /** What the counter sees, in one line. Debug builds show it, so that a missed rep can be explained. */
    @Synchronized
    fun debugLine(): String {
        val model = check.top?.let { (e, p) -> String.format(Locale.US, "%s %s %.2f", e.id, e.side, p) } ?: "-"
        val signals = limbs.joinToString(" ") { limb ->
            val t = limb.tracker
            val needed = t.movementNeeded?.let { String.format(Locale.US, "/%.0f", it) }.orEmpty()
            val value = t.signal?.let { String.format(Locale.US, "%.0f°", it) } ?: "unseen"
            limb.exercise.side.first().uppercase() + " " + value + needed + (t.rejected?.let { " ($it)" } ?: "")
        }
        return "model $model${if (checkOff) " off" else if (check.doubting) " doubt" else ""} | $signals | $lastRep"
    }

    private fun cueDetail(id: String, event: RepEvent, exercise: Exercise): String {
        val band = exercise.typical ?: return ""
        return when (id) {
            "below_typical" -> "Moved ${event.excursion.roundToInt()}°. " +
                "Typical: ${band.excursionP10.roundToInt()}–${band.excursionP90.roundToInt()}°."
            "too_fast" ->
                String.format(Locale.US, "Took %.1f s. Typical: %.1f s or longer.", event.duration, band.durationP5)
            else -> ""
        }
    }

    private fun publish(t: Long, pose: SmoothedPose, seen: Boolean) {
        if (state.activeCue != null && t - cueShownAt >= CUE_MS) clearCue()
        val lost = state.status == SessionStatus.LOST_BODY
        val limb = active
        // Built from the start, because they learn from the first rep how the limb bends.
        val figures = limbs.associateWith {
            if (seen && it.seenIn(pose) && !lost && !state.tilted) it.guide.build(pose, it.tracker) else null
        }
        if (limb == null || limb.exercise.name !in unlocked) {
            overlay = OverlayFrame(null)
            return
        }
        val tracker = limb.tracker
        val angle = if (limb.seenIn(pose) && !lost && !state.tilted) tracker.displayAngle else null
        state = state.copy(angle = angle, typicalRange = tracker.typicalRange, needsStart = tracker.needsStart)
        overlay = OverlayFrame(
            pose,
            guide = figures[limb].takeIf { state.different == null },
            problemJoint = state.activeCue?.joint,
            angle = angle,
            dimmed = lost,
        )
    }

    private fun clearCue() {
        if (state.activeCue != null) state = state.copy(activeCue = null)
    }

    private fun loseBody() {
        clearCue()
        goodSince = null
        state = state.copy(status = SessionStatus.LOST_BODY, angle = null)
        overlay = OverlayFrame(overlay.pose, dimmed = true)
    }

    /** Leave tracking: the rep in progress and what the recognizer saw so far are dropped. */
    private fun stopMeasuring() {
        clearCue()
        limbs.forEach { it.tracker.breakOff() }
        lead.clear()
        bodyFound.clear()
        recWindow = RecRingBuffer()
        check.reset()
        held.clear()
        nextSampleMs = null
        ready.reset()
        unseenSince = null
        goodSince = null
        state = state.copy(angle = null, typicalRange = null, needsStart = false, needsLight = false, different = null)
        overlay = OverlayFrame(null)
    }

    private fun completeSet() {
        stopMeasuring()
        saveSet()
        val item = state.target.planned
        done[planned.indexOf(item)] = state.target.set
        val next = upcoming()
        remainingMs = if (next != null) item.restSec * 1000L else FINAL_HOLD_MS
        state = state.copy(status = SessionStatus.SET_COMPLETE, next = next, secondsLeft = seconds(remainingMs))
    }

    /** Keep the side that was counted, and the other one if it has reps too. */
    private fun saveSet() {
        for (limb in limbs) {
            val t = limb.tracker
            val keep = if (active == null || limb === active) t.events.isNotEmpty() else t.completeReps > 0
            if (keep) finished += t.result(state.target)
        }
        limbs = emptyList()
        active = null
    }

    /** End the rest now: go to the next set, or finish after the last planned one. */
    @Synchronized
    fun finishRest() {
        if (state.status != SessionStatus.SET_COMPLETE) return
        val next = state.next
        if (next != null) {
            select(next)
            getReady()
        } else {
            state = state.copy(status = SessionStatus.DONE, secondsLeft = 0)
        }
    }

    private fun getReady() {
        smoother.reset()
        state = state.copy(status = SessionStatus.GET_READY, secondsLeft = 0)
    }

    @Synchronized
    fun pause() {
        val s = state.status
        if (s == SessionStatus.PAUSED || s == SessionStatus.DONE) return
        pausedFrom = s
        stopMeasuring()
        state = state.copy(status = SessionStatus.PAUSED)
    }

    /** Back to the rest timer if paused there, otherwise wait until the patient has settled again. */
    @Synchronized
    fun resume() {
        if (state.status != SessionStatus.PAUSED) return
        if (pausedFrom == SessionStatus.SET_COMPLETE) {
            state = state.copy(status = SessionStatus.SET_COMPLETE)
        } else {
            getReady()
        }
        pausedFrom = null
    }

    /** Stop early, keeping the progress so far. */
    @Synchronized
    fun end() {
        if (state.status == SessionStatus.DONE) return
        stopMeasuring()
        saveSet() // adds nothing if the set was already saved
        state = state.copy(status = SessionStatus.DONE, secondsLeft = 0)
    }

    /** Forget frame timing and smoothing, for example after switching camera. */
    @Synchronized
    fun onSourceChanged() {
        lastFrameT = null
        smoother.reset()
        visibilityEma = null
        dimSince = null
        stopMeasuring()
    }

    /** Ignore all further frames and release the models. */
    @Synchronized
    fun close() {
        closed = true
        models.close()
    }

    @Synchronized
    fun result() = SessionResult(completed = planned.withIndex().none { (i, p) -> p.reps != null && done[i] < p.sets }, sets = finished.toList())

    private fun updateLightHint(frame: PoseFrame) {
        if (frame.landmarks.isEmpty()) {
            visibilityEma = null
        } else {
            val limb = active?.exercise?.chain ?: TRUNK
            val mean = limb.map { frame.landmarks[it.index].visibility }.average()
            visibilityEma = visibilityEma?.let { it + 0.1 * (mean - it) } ?: mean
        }
        val luma = frame.luma
        val dim = (luma != null && luma < DARK_LUMA) || (visibilityEma ?: 1.0) < LOW_CONFIDENCE
        val since = if (dim) dimSince ?: frame.t else null
        dimSince = since
        val show = since != null && frame.t - since >= LIGHT_HOLD_MS
        if (show != state.needsLight) state = state.copy(needsLight = show)
    }

    private fun seconds(ms: Long): Int = ceil(ms / 1000.0).toInt()

    companion object {
        /** How long the last set's result stays up before the session ends by itself. */
        const val FINAL_HOLD_MS = 5000L

        /** How long a cue stays up. */
        const val CUE_MS = 4000L

        /** Kept from before the patient was ready, to see whether they were at rest. */
        const val LEAD_S = 1.2

        /** A body must be found in most of the last 2 s before the recognizer is trusted. */
        const val SEEN_STEPS = 30
        const val SEEN_SHARE = 0.8
        private const val STEP_MS = 1000.0 / Contract.TIME_BASE_HZ
        private const val STALL_MS = 1000L
        private const val LOSE_MS = 500L
        private const val REGAIN_MS = 300L
        private const val MAX_GAP_MS = 500.0
        private const val DARK_LUMA = 45.0
        private const val LOW_CONFIDENCE = 0.65
        private const val LIGHT_HOLD_MS = 1000L
        private val NO_WORLD = Array(33) { DoubleArray(3) }
        private val NO_VISIBILITY = DoubleArray(33)
        private val TRUNK = listOf(
            LandmarkName.LEFT_SHOULDER, LandmarkName.RIGHT_SHOULDER, LandmarkName.LEFT_HIP, LandmarkName.RIGHT_HIP,
        )
    }
}
