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

/** What the patient set up before starting. */
data class SessionPlan(val repsPerSet: Int, val sets: Int, val restSec: Int) {
    init {
        require(repsPerSet > 0 && sets > 0 && restSec >= 0) { "Reps and sets must be positive" }
    }
}

enum class SessionStatus { COUNTDOWN, TRACKING, PAUSED, LOST_BODY, SET_COMPLETE, DONE }

/** A measurement tip after a rep. [id] is the cue id in the bundle's cue text. */
data class RepCue(val id: String, val text: String, val detail: String, val joint: LandmarkName)

/** Display angles in degrees. */
data class AngleRange(val low: Double, val high: Double)

data class SessionState(
    val status: SessionStatus,
    val plan: SessionPlan,
    /** 0-based. */
    val setIndex: Int = 0,
    /** Null until the recognizer is sure. */
    val exercise: Exercise? = null,
    /** Reps of [exercise] in this set. */
    val repCount: Int = 0,
    val activeCue: RepCue? = null,
    /** Current angle in display degrees; null when not shown or not measurable. */
    val angle: Double? = null,
    /** Where typical reps end, given where this patient starts. */
    val typicalRange: AngleRange? = null,
    val tilted: Boolean = false,
    /** Seconds left in the countdown, or in the rest after a set. */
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
    /** 0-based. */
    val setIndex: Int,
    val exerciseId: String,
    val exerciseName: String,
    val side: String,
    val counterStatus: String,
    val reps: List<RepResult>,
    /** Cue id to the number of times it was shown. */
    val cues: Map<String, Int>,
)

/** Derived results only. Holds no frames and no landmarks. */
@Serializable
data class SessionResult(val completed: Boolean, val repsPerSet: Int, val sets: List<SetResult>)

internal val liveJson: Json = Json { ignoreUnknownKeys = true }
