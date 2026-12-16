package com.rehablens.core.live

import com.rehablens.core.Contract
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.counter.RepEvent
import com.rehablens.core.cues.CueArbiter
import com.rehablens.core.cues.formatCue
import com.rehablens.core.cues.repCues
import com.rehablens.core.decision.StableDecider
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
 * The session waits until the patient has settled, then the recognizer decides which of the 16 exercises
 * is being done. Because it needs a few seconds, recent samples are kept and counted once the exercise is
 * known. The first complete rep turns on the skeleton and the guide. The plan only supplies the targets.
 * Safe to call from several threads.
 */
class LiveSessionEngine(
    private val bundle: MvpBundle,
    private val models: SessionModels,
    plan: SessionPlan,
) {
    private val exercises = exercisesFrom(bundle)
    private val smoother = PoseSmoother()
    private val decider = StableDecider(bundle.policy.decision.pMin, bundle.policy.decision.dwellSteps)
    private var recWindow = RecRingBuffer()
    private val arbiter = CueArbiter(bundle.policy.cueCooldownS)
    private val ready = ReadyCheck()

    private val planned = plan.exercises
    /** Sets done per planned exercise, by its ID. */
    private val done = planned.associateTo(HashMap()) { it.id to it.setsDone }

    /** Exercises with a complete rep in this session. */
    private val unlocked = HashSet<String>()

    /** Samples of this stretch of tracking, newest last. */
    private val history = ArrayDeque<Sample>()
    private val trackers = LinkedHashMap<String, ExerciseTracker>()
    private var current: ExerciseTracker? = null
    private var guide: GuideBuilder? = null
    private var otherSteps = 0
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
    var state = SessionState(SessionStatus.GET_READY)
        private set

    @Volatile
    var overlay = OverlayFrame(null)
        private set

    /** Begin waiting for the patient. Until then nothing happens. */
    @Synchronized
    fun start() {
        started = true
    }

    /** True while poses are needed. The source can rest otherwise. */
    val needsPoses: Boolean
        get() = when (state.status) {
            SessionStatus.GET_READY, SessionStatus.DETECTING, SessionStatus.COUNTING, SessionStatus.GUIDED,
            SessionStatus.LOST_BODY -> true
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
        val exercise = current?.exercise
        if (exercise != null) return exercise.chain.all { pose[it] != null }
        return exercises.any { e -> e.chain.all { pose[it] != null } }
    }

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
    private fun following(): SessionStatus {
        val id = current?.exercise?.id ?: return SessionStatus.DETECTING
        return if (id in unlocked) SessionStatus.GUIDED else SessionStatus.COUNTING
    }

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
        history.addLast(s)
        val keep = if (s.counts) HISTORY_S else LEAD_S
        while (history.first().tS < s.tS - keep) history.removeFirst()
        if (!s.counts) {
            // Walking in and sitting down end here: counting starts with the next sample.
            if (ready.feed(s, seen)) {
                sinceFrameMs = 0
                state = state.copy(status = following())
            }
            return
        }
        recWindow.push(recFeatures(s.world, s.vis, s.detected))
        val stable = decider.update(if (bodySeen()) models.recognize(recWindow.asFlat()) else null)

        val tracker = current
        if (tracker != null) {
            tracker.feed(s, measurable = state.status.following)?.let { onRep(tracker, it, s.tS) }
            if (state.status == SessionStatus.SET_COMPLETE) return
        }
        // Low confidence keeps the current exercise. Only another one, held for a while, replaces it.
        val found = stable?.let { exercises[it] }
        if (found == null || found === tracker?.exercise) {
            otherSteps = 0
        } else if (tracker == null || ++otherSteps >= SWITCH_STEPS) {
            switchTo(found)
        }
    }

    /** The recognizer names some exercise even for an empty picture, so only ask it about a visible body. */
    private fun bodySeen(): Boolean {
        val recent = history.takeLast(SEEN_STEPS)
        return state.status.following && recent.size == SEEN_STEPS &&
            recent.count { it.detected } >= SEEN_STEPS * SEEN_SHARE
    }

    /** Start or go back to [exercise], and count what was done while recognizing it. */
    private fun switchTo(exercise: Exercise) {
        val previous = current
        clearCue()
        otherSteps = 0
        val tracker = trackers.getOrPut(exercise.id) {
            ExerciseTracker(exercise, models, bundle.policy.minChainVisibility)
        }
        // A rep already counted for the previous exercise must not count again for this one.
        val from = maxOf(tracker.lastT, previous?.events?.lastOrNull()?.tEnd ?: Double.NEGATIVE_INFINITY)
        tracker.breakOff()
        current = tracker
        guide = GuideBuilder(exercise)
        val target = targetOf(exercise)
        val extra = if (target == null) extraReason(exercise) else null
        state = state.copy(
            exercise = exercise, target = target, extra = extra,
            otherSideText = if (extra == ExtraReason.OTHER_SIDE) otherSideText(exercise) else null,
        )
        showCount(tracker)
        for (s in history) {
            if (s.tS <= from) continue
            val event = tracker.feed(s) ?: continue
            if (countRep(tracker, event)) return
        }
    }

    /** The set this exercise counts towards now. Null: count it without a target. */
    private fun targetOf(exercise: Exercise): SetTarget? =
        planned.firstOrNull { it.accepts(exercise) && it.open }?.let(::nextSet)

    private val PlannedExercise.open: Boolean get() = done.getValue(id) < sets
    private fun nextSet(p: PlannedExercise) = SetTarget(p, done.getValue(p.id) + 1)

    private fun extraReason(exercise: Exercise): ExtraReason = when {
        planned.isEmpty() -> ExtraReason.NO_PLAN
        plannedForOtherSide(exercise) != null -> ExtraReason.OTHER_SIDE
        planned.any { it.accepts(exercise) } -> ExtraReason.SETS_DONE
        else -> ExtraReason.NOT_PLANNED
    }

    private fun plannedForOtherSide(exercise: Exercise): PlannedExercise? =
        planned.firstOrNull { it.open && it.exerciseName == exercise.name && it.side != null && it.side != exercise.side }

    private fun otherSideText(exercise: Exercise): String? = plannedForOtherSide(exercise)?.let {
        formatCue("wrong_side", bundle.cueText, mapOf("assigned" to "${it.exerciseName}, ${it.side}"))
    }

    /** Only complete reps count and turn on the overlay. Returns true if this one finished the set. */
    private fun countRep(tracker: ExerciseTracker, event: RepEvent): Boolean {
        if (!event.completeReturn) return false
        unlocked += tracker.exercise.id
        showCount(tracker)
        val target = state.target
        if (target == null || tracker.completeReps < target.reps) return false
        completeSet(target)
        return true
    }

    private fun showCount(tracker: ExerciseTracker) {
        state = state.copy(
            repCount = tracker.completeReps,
            status = if (state.status.following) following() else state.status,
        )
    }

    private fun onRep(tracker: ExerciseTracker, event: RepEvent, tS: Double) {
        val exercise = tracker.exercise
        // The counter ends a rep while the limb is still coming back, so a completed return can look
        // incomplete at that moment. Use the tip exactly when the rep isn't counted.
        val candidates = repCues(event, exercise.id, bundle.policy) - "incomplete_return" +
            if (event.completeReturn) emptyList() else listOf("incomplete_return")
        // Return, range and timing are all measured from the start.
        val id = if (tracker.startKnown) arbiter.pick(tS, candidates) else null
        if (id != null) {
            tracker.cues.merge(id, 1, Int::plus)
            cueShownAt = (tS * 1000).toLong()
            val detail = cueDetail(id, event, exercise)
            state = state.copy(
                activeCue = RepCue(id, formatCue(id, bundle.cueText), detail, exercise.mainJoint),
                cueSerial = state.cueSerial + 1,
            )
        }
        countRep(tracker, event)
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
        val tracker = current
        val lost = state.status == SessionStatus.LOST_BODY
        val measuring = tracker != null && seen && !lost && !state.tilted
        // Built from the start, because it learns from the first rep how the limb bends.
        val figure = if (measuring) guide?.build(pose, tracker!!) else null
        if (tracker == null || tracker.exercise.id !in unlocked) {
            overlay = OverlayFrame(null)
            return
        }
        val angle = if (measuring) tracker.displayAngle else null
        state = state.copy(angle = angle, typicalRange = tracker.typicalRange, needsStart = tracker.needsStart)
        overlay = OverlayFrame(
            pose,
            guide = figure,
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
        trackers.values.forEach(ExerciseTracker::breakOff)
        history.clear()
        recWindow = RecRingBuffer()
        decider.reset()
        otherSteps = 0
        nextSampleMs = null
        ready.reset()
        unseenSince = null
        goodSince = null
        state = state.copy(angle = null, typicalRange = null, needsStart = false, needsLight = false)
        overlay = OverlayFrame(null)
    }

    /** Other exercises that were started stay open, and go on when the patient returns to them. */
    private fun completeSet(target: SetTarget) {
        val tracker = current ?: return
        stopMeasuring()
        val item = target.planned
        finished += tracker.result(target)
        trackers.remove(tracker.exercise.id)
        current = null
        guide = null
        done[item.id] = target.set
        // The same exercise again if it has sets left, otherwise the next one in the plan.
        val next = (if (item.open) item else planned.firstOrNull { it.open })?.let(::nextSet)
        remainingMs = if (next != null) item.restSec * 1000L else FINAL_HOLD_MS
        state = state.copy(status = SessionStatus.SET_COMPLETE, next = next, secondsLeft = seconds(remainingMs))
    }

    /** End the rest now: go to the next set, or finish after the last planned one. */
    @Synchronized
    fun finishRest() {
        if (state.status != SessionStatus.SET_COMPLETE) return
        if (state.next != null) {
            // The recognizer decides again: the patient may do another exercise than the planned one.
            state = state.copy(
                repCount = 0, exercise = null, target = null, extra = null, otherSideText = null, next = null,
            )
            getReady()
        } else {
            finish()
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
        finish()
    }

    /** Keep what is still open as well: extras, and sets that didn't reach their target. */
    private fun finish() {
        trackers.values.filter { it.events.isNotEmpty() }.forEach { finished += it.result(targetOf(it.exercise)) }
        trackers.clear()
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
    fun result() = SessionResult(completed = planned.none { it.open }, sets = finished.toList())

    private fun updateLightHint(frame: PoseFrame) {
        if (frame.landmarks.isEmpty()) {
            visibilityEma = null
        } else {
            val limb = current?.exercise?.chain ?: TRUNK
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
        private const val HISTORY_S = 20.0

        /** Kept from before the patient was ready, to see whether they were at rest. */
        const val LEAD_S = 1.2

        /** A body must be found in most of the last 2 s before the recognizer is trusted. */
        const val SEEN_STEPS = 30
        const val SEEN_SHARE = 0.8
        private const val STEP_MS = 1000.0 / Contract.TIME_BASE_HZ
        private const val SWITCH_STEPS = 45 // 3 s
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
