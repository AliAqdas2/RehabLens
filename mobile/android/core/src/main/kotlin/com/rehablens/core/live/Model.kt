package com.rehablens.core.live

import com.rehablens.core.Contract
import com.rehablens.core.bundle.CounterConfig
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.bundle.TypicalBand
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

/** Smallest landmark visibility that counts as "seen". */
const val MIN_VISIBILITY = 0.5

/** Image landmark, x and y normalized 0-1 in the camera frame's own orientation. */
@Serializable
data class Landmark(val x: Double, val y: Double, val z: Double? = null, val visibility: Double)

/** [rotation] is the clockwise rotation in degrees that makes the frame upright (CameraX convention). */
@Serializable
data class FrameSize(val w: Int, val h: Int, val rotation: Int = 0) {
    init {
        require(w > 0 && h > 0) { "Frame size must be positive" }
        require(rotation in setOf(0, 90, 180, 270)) { "Unsupported rotation $rotation" }
    }

    val uprightW: Int get() = if (rotation % 180 == 0) w else h
    val uprightH: Int get() = if (rotation % 180 == 0) h else w
}

/**
 * One pose result.
 *
 * [landmarks] has 33 entries in MediaPipe Pose order, or is empty when no body was detected.
 * [world] holds the matching 3D landmarks in meters ([x, y, z] each). The models need it.
 * [luma] is the mean frame brightness, 0-255, when the source measures it.
 */
@Serializable
data class PoseFrame(
    val t: Long,
    val landmarks: List<Landmark>,
    val frameSize: FrameSize,
    val world: List<List<Double>>? = null,
    val luma: Double? = null,
)

/** Landmarks this screen draws. Sides are the patient's own, whatever the mirroring. */
enum class LandmarkName(val index: Int) {
    NOSE(0),
    LEFT_SHOULDER(11), RIGHT_SHOULDER(12),
    LEFT_ELBOW(13), RIGHT_ELBOW(14),
    LEFT_WRIST(15), RIGHT_WRIST(16),
    LEFT_HIP(23), RIGHT_HIP(24),
    LEFT_KNEE(25), RIGHT_KNEE(26),
    LEFT_ANKLE(27), RIGHT_ANKLE(28);

    companion object {
        fun of(index: Int): LandmarkName = entries.first { it.index == index }
    }
}

/** One of the 16 dataset exercises, exactly as the model bundle describes it. */
class Exercise internal constructor(
    val id: String,
    val name: String,
    val side: String,
    val posture: String,
    val target: String,
    val route: Int,
    val counter: CounterConfig,
    /** Angle and typical range may be shown. False for the diagnostic-only exercises. */
    val angleShown: Boolean,
    val typical: TypicalBand?,
    /** Capability label of the rep counter, for example "Experimental". */
    val counterStatus: String,
) {
    /** The working limb: hip, knee, ankle or shoulder, elbow, wrist. */
    val chain: List<LandmarkName> =
        Contract.CHAIN_IDX.getValue(Contract.KIND_CHAIN.getValue(target) to side).toList().map(LandmarkName::of)

    /** The joint the movement happens at. */
    val mainJoint: LandmarkName =
        if (target == "knee_angle" || counter.method == "forearm_azimuth") chain[1] else chain[0]
}

/** Every exercise the app knows: the model's 16 classes, in the model's order, and nothing else. */
fun exercisesFrom(bundle: MvpBundle): List<Exercise> {
    require(bundle.catalog.keys == Contract.EXERCISES.toSet()) { "Catalog does not match the model's 16 classes" }
    return Contract.EXERCISES.map { id ->
        val entry = bundle.catalog.getValue(id)
        val status = bundle.policy.status.getValue(id)
        Exercise(
            id, entry.name, entry.side, entry.posture, entry.target, entry.route, bundle.policy.counter.getValue(id),
            angleShown = id in Contract.ANGLE_SHOWN && status.angleDisplay == "shown",
            typical = bundle.policy.typical[id],
            counterStatus = status.counter,
        )
    }
}

/** One exercise of a session. [side] is null when either side counts. */
data class PlannedExercise(
    /** The plan item it counts towards. Null for an exercise that isn't in today's plan, or is already done. */
    val id: String?,
    val exerciseName: String,
    val side: String?,
    val sets: Int,
    /** Null counts without a target, until the patient ends the session. */
    val reps: Int?,
    val restSec: Int,
    /** Sets that were already done when the session started. */
    val setsDone: Int = 0,
) {
    init {
        require(sets > 0 && (reps == null || reps > 0) && restSec >= 0 && setsDone >= 0) { "Reps and sets must be positive" }
    }

    fun accepts(exercise: Exercise): Boolean =
        exercise.name == exerciseName && (side == null || side == exercise.side)
}

/** What this session works through, in order. Only the exercise whose turn it is gets counted. */
data class SessionPlan(val exercises: List<PlannedExercise> = emptyList()) {
    /** False if there is nothing to do. */
    val hasWork: Boolean get() = exercises.any { it.setsDone < it.sets }
}

/**
 * [GET_READY] waits for the patient to settle, [COUNTING] for the first complete rep of an exercise. From
 * then on the session is [GUIDED]: only here are the skeleton and the guide shown.
 */
enum class SessionStatus {
    GET_READY, COUNTING, GUIDED, PAUSED, LOST_BODY, SET_COMPLETE, DONE;

    /** The patient's movement is being followed. */
    val following: Boolean get() = this == COUNTING || this == GUIDED
}

/** The set that the current reps count towards. [set] is 1-based. */
data class SetTarget(val planned: PlannedExercise, val set: Int) {
    val reps: Int? get() = planned.reps
    val sets: Int get() = planned.sets
}

/** A measurement tip after a rep. [id] is the cue id in the bundle's cue text. */
data class RepCue(val id: String, val text: String, val detail: String, val joint: LandmarkName)

/** Display angles in degrees. */
data class AngleRange(val low: Double, val high: Double)

data class SessionState(
    val status: SessionStatus,
    /** The selected exercise and its set. Nothing else is counted. */
    val target: SetTarget,
    /** [target] on the side that is being moved. Null until that is known. */
    val exercise: Exercise? = null,
    /** Complete reps of [exercise] in this set. */
    val repCount: Int = 0,
    /** The patient is clearly doing this exercise instead, so counting is on hold. */
    val different: Exercise? = null,
    /** What comes after the set that was just completed. Null after the last one. */
    val next: SetTarget? = null,
    /** The start position isn't known, so there is no guide until the patient holds still in it. */
    val needsStart: Boolean = false,
    val activeCue: RepCue? = null,
    /** Current angle in display degrees; null when not shown or not measurable. */
    val angle: Double? = null,
    /** Where typical reps end, given where this patient starts. */
    val typicalRange: AngleRange? = null,
    val tilted: Boolean = false,
    /** Seconds left in the rest after a set. */
    val secondsLeft: Int = 0,
    val needsLight: Boolean = false,
    /** Goes up by one each time a cue appears, so the UI can react once. */
    val cueSerial: Int = 0,
)

@Serializable
data class RepResult(
    val durationS: Double,
    /** Range of movement in degrees; null for exercises without a shown angle. */
    val rangeDeg: Double? = null,
)

@Serializable
data class SetResult(
    /** 0-based, within the planned exercise. 0 for an extra. */
    val setIndex: Int,
    val exerciseId: String,
    val exerciseName: String,
    val side: String,
    val counterStatus: String,
    /** Complete reps only. */
    val reps: List<RepResult>,
    /** Cue id to the number of times it was shown. */
    val cues: Map<String, Int>,
    /** The planned exercise this counts towards. Null for an extra. */
    val planItemId: String? = null,
    val targetReps: Int? = null,
    val incompleteReps: Int = 0,
)

/** Derived results only. Holds no frames and no landmarks. */
@Serializable
data class SessionResult(
    /** Every planned set was done. Also true if none was planned. */
    val completed: Boolean,
    val sets: List<SetResult>,
    /** Only in files of earlier builds, which had one target for the whole session. */
    val repsPerSet: Int? = null,
)

internal val liveJson: Json = Json { ignoreUnknownKeys = true }
