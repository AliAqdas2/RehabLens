package com.rehablens.core.live

import com.rehablens.core.Contract
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import kotlin.math.sqrt

/**
 * The guide: the patient's own body with the working limb where a typical rep ends.
 * Points are in [SmoothedPose] units.
 */
class GuidePose(
    val points: Map<LandmarkName, Point>,
    /** Joints the guide moved, to be marked. */
    val moved: List<LandmarkName>,
    /** Closed path for the hand to follow, for the circular exercise. */
    val path: List<Point> = emptyList(),
)

/** Builds the guide in 3D from the world landmarks, so it fits any camera position. */
internal class GuideBuilder(private val exercise: Exercise) {
    // Remembered from earlier in the movement: undefined while the limb is straight or vertical.
    private var bendSide: Vec? = null
    private var horizontal: Vec? = null
    private var kneeSide: Vec? = null

    fun build(pose: SmoothedPose, tracker: ExerciseTracker): GuidePose? {
        val (n0, n1, n2) = exercise.chain
        val j0 = pose.world(n0)?.let(::Vec) ?: return null
        val j1 = pose.world(n1)?.let(::Vec) ?: return null
        val j2 = pose.world(n2)?.let(::Vec) ?: return null
        val project = projection(pose, pose[n0] ?: return null, j0) ?: return null
        val body = LandmarkName.entries.mapNotNull { n -> pose[n]?.let { n to it } }.toMap()
        val upper = j1 - j0
        val lower = j2 - j1

        if (tracker.isCircle) {
            val reach = j2 - j0
            val flat = reach - UP * (reach dot UP)
            if (flat.length < 0.25 * reach.length) return null
            val across = UP cross flat
            val path = (0 until 36).map {
                val a = 2 * PI * it / 36
                project(j0 + UP * (reach dot UP) + flat * cos(a) + across * sin(a))
            }
            return GuidePose(body, emptyList(), path)
        }

        // Learn the bend direction even before the goal is known.
        if (exercise.target == "knee_angle") {
            val thigh = (j0 - j1).unit() ?: return null
            val side = lower - thigh * (lower dot thigh)
            if (side.length > 0.2 * lower.length) bendSide = side.unit()
            val leg = (j2 - j0).unit() ?: return null
            val rise = upper - leg * (upper dot leg)
            if (rise.length > 0.2 * upper.length) kneeSide = rise.unit()
        } else if (exercise.counter.method == "angle") {
            val flat = upper - UP * (upper dot UP)
            if (flat.length > 0.2 * upper.length) horizontal = flat.unit()
        }
        val goal = tracker.guideSignal ?: return null

        if (exercise.target == "knee_angle" && exercise.posture == "supine") {
            // Lying down, the foot slides along the bed and the knee rises: a triangle on the hip-foot line.
            val leg = (j2 - j0).unit() ?: return null
            val rise = kneeSide?.let { (it - leg * (it dot leg)).unit() } ?: return null
            val (a, b) = upper.length to lower.length
            val reach = sqrt(a * a + b * b - 2 * a * b * cos(Math.toRadians(goal)))
            if (reach < 1e-6) return null
            val along = (a * a - b * b + reach * reach) / (2 * reach)
            val knee = j0 + leg * along + rise * sqrt((a * a - along * along).coerceAtLeast(0.0))
            return GuidePose(body + mapOf(n1 to project(knee), n2 to project(j0 + leg * reach)), listOf(n1, n2))
        }
        if (exercise.target == "knee_angle") {
            val thigh = (j0 - j1).unit() ?: return null
            val bend = bendSide?.let { (it - thigh * (it dot thigh)).unit() } ?: return null
            val a = Math.toRadians(goal)
            val foot = j1 + (thigh * cos(a) + bend * sin(a)) * lower.length
            return GuidePose(body + (n2 to project(foot)), listOf(n2))
        }
        if (exercise.counter.method == "angle") {
            val out = horizontal ?: return null
            val a = Math.toRadians(goal)
            val dir = UP * cos(a) + out * sin(a)
            val mid = j0 + dir * upper.length
            return GuidePose(
                body + mapOf(n1 to project(mid), n2 to project(mid + dir * lower.length)), listOf(n1, n2),
            )
        }
        // Turn the arm, or only the forearm, about the vertical by what is left of a typical rep.
        val turn = Math.toRadians(goal - (tracker.signal ?: return null))
        if (exercise.counter.method == "forearm_azimuth") {
            return GuidePose(body + (n2 to project(j1 + lower.turned(turn))), listOf(n2))
        }
        val mid = j0 + upper.turned(turn)
        return GuidePose(body + mapOf(n1 to project(mid), n2 to project(mid + lower.turned(turn))), listOf(n1, n2))
    }

    /** World meters to image: one scale fitted to this pose, exact at the limb's root. */
    private fun projection(pose: SmoothedPose, rootImage: Point, root: Vec): ((Vec) -> Point)? {
        val pairs = LandmarkName.entries.mapNotNull { n ->
            val p = pose[n]
            val w = pose.world(n)
            if (p == null || w == null) null else p to w
        }
        if (pairs.size < 4) return null
        val px = pairs.map { it.first.x }.average()
        val py = pairs.map { it.first.y }.average()
        val wx = pairs.map { it.second[0] }.average()
        val wy = pairs.map { it.second[1] }.average()
        val top = pairs.sumOf { (p, w) -> (p.x - px) * (w[0] - wx) + (p.y - py) * (w[1] - wy) }
        val bottom = pairs.sumOf { (_, w) -> (w[0] - wx) * (w[0] - wx) + (w[1] - wy) * (w[1] - wy) }
        if (bottom < 1e-6 || top <= 0) return null
        val scale = top / bottom
        return { v -> Point(rootImage.x + scale * (v.x - root.x), rootImage.y + scale * (v.y - root.y)) }
    }
}

private class Vec(val x: Double, val y: Double, val z: Double) {
    constructor(a: DoubleArray) : this(a[0], a[1], a[2])

    val length: Double get() = sqrt(x * x + y * y + z * z)
    operator fun plus(o: Vec) = Vec(x + o.x, y + o.y, z + o.z)
    operator fun minus(o: Vec) = Vec(x - o.x, y - o.y, z - o.z)
    operator fun times(k: Double) = Vec(x * k, y * k, z * k)
    infix fun dot(o: Vec) = x * o.x + y * o.y + z * o.z
    infix fun cross(o: Vec) = Vec(y * o.z - z * o.y, z * o.x - x * o.z, x * o.y - y * o.x)
    fun unit(): Vec? = length.let { if (it < 1e-6) null else this * (1 / it) }

    /** Turn about the vertical so that the azimuth atan2(z, x) grows by [a]. */
    fun turned(a: Double) = Vec(x * cos(a) - z * sin(a), y, x * sin(a) + z * cos(a))
}

private val UP = Vec(Contract.UP)
