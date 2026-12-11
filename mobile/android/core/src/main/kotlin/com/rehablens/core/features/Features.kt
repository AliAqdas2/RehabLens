package com.rehablens.core.features

import com.rehablens.core.Contract
import kotlin.math.acos
import kotlin.math.atan2
import kotlin.math.sqrt

private fun norm(v: DoubleArray): Double {
    var s = 0.0
    for (x in v) s += x * x
    return sqrt(s)
}

private fun unit(v: DoubleArray): DoubleArray? {
    val n = norm(v)
    if (!n.isFinite() || n < 1e-9) return null
    return DoubleArray(v.size) { v[it] / n }
}

private fun sub(a: DoubleArray, b: DoubleArray): DoubleArray =
    doubleArrayOf(a[0] - b[0], a[1] - b[1], a[2] - b[2])

private fun dot(a: DoubleArray, b: DoubleArray): Double =
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

fun interiorAngleDeg(a: DoubleArray, b: DoubleArray, c: DoubleArray): Double {
    val u = unit(sub(a, b)) ?: return Double.NaN
    val w = unit(sub(c, b)) ?: return Double.NaN
    val clipped = dot(u, w).coerceIn(-1.0, 1.0)
    return Math.toDegrees(acos(clipped))
}

fun elevationDeg(proximal: DoubleArray, distal: DoubleArray, up: DoubleArray = Contract.UP): Double {
    val u = unit(sub(distal, proximal)) ?: return Double.NaN
    val clipped = dot(u, up).coerceIn(-1.0, 1.0)
    return Math.toDegrees(acos(clipped))
}

fun targetAngleDeg(j0: DoubleArray, j1: DoubleArray, j2: DoubleArray, kind: String): Double {
    return if (kind == "knee_angle") {
        interiorAngleDeg(j0, j1, j2)
    } else {
        elevationDeg(j0, j1)
    }
}

fun recFeatures(world: Array<DoubleArray>, vis: DoubleArray, detected: Boolean): FloatArray {
    val out = FloatArray(Contract.F_REC)
    if (!detected) return out
    val hipMid = doubleArrayOf(
        0.5 * (world[23][0] + world[24][0]),
        0.5 * (world[23][1] + world[24][1]),
        0.5 * (world[23][2] + world[24][2]),
    )
    var i = 0
    for (lm in Contract.REC_LANDMARKS) {
        val dx = world[lm][0] - hipMid[0]
        val dy = world[lm][1] - hipMid[1]
        val dz = world[lm][2] - hipMid[2]
        if (!dx.isFinite() || !dy.isFinite() || !dz.isFinite()) {
            return FloatArray(Contract.F_REC)
        }
        out[i++] = dx.toFloat()
        out[i++] = dy.toFloat()
        out[i++] = dz.toFloat()
    }
    for (lm in Contract.REC_LANDMARKS) {
        out[i++] = vis[lm].toFloat()
    }
    out[Contract.REC_VALID_COL] = 1f
    return out
}

fun routeFeatures(
    world: Array<DoubleArray>,
    vis: DoubleArray,
    detected: Boolean,
    routeIdx: Int,
): FloatArray {
    val out = FloatArray(Contract.F_ANG)
    out[10 + routeIdx] = 1f
    if (!detected) return out
    val (kind, side) = Contract.ROUTES[routeIdx]
    val chain = Contract.KIND_CHAIN.getValue(kind)
    val (i0, i1, i2) = Contract.CHAIN_IDX.getValue(chain to side)
    val j0 = world[i0]
    val j1 = world[i1]
    val j2 = world[i2]
    val b0 = norm(sub(j0, j1))
    val b2 = norm(sub(j2, j1))
    if (!b0.isFinite() || !b2.isFinite()) return out
    if (b0 < Contract.MIN_BONE_M || b2 < Contract.MIN_BONE_M || (b0 + b2) < Contract.MIN_CHAIN_LEN_M) {
        return out
    }
    val geom = targetAngleDeg(j0, j1, j2, kind)
    if (!geom.isFinite()) return out
    val scale = b0 + b2
    val u0 = sub(j0, j1)
    val u2 = sub(j2, j1)
    out[0] = (u0[0] / scale).toFloat()
    out[1] = (u0[1] / scale).toFloat()
    out[2] = (u0[2] / scale).toFloat()
    out[3] = (u2[0] / scale).toFloat()
    out[4] = (u2[1] / scale).toFloat()
    out[5] = (u2[2] / scale).toFloat()
    out[6] = vis[i0].toFloat()
    out[7] = vis[i1].toFloat()
    out[8] = vis[i2].toFloat()
    out[Contract.ANG_GEOM_COL] = geom.toFloat()
    out[Contract.ANG_VALID_COL] = 1f
    return out
}

fun missingRecRow(): FloatArray = FloatArray(Contract.F_REC)

fun missingAngRow(routeIdx: Int): FloatArray {
    val out = FloatArray(Contract.F_ANG)
    out[10 + routeIdx] = 1f
    return out
}

/** Python-compatible modulo for unwrap / circle counting. */
fun pythonMod(a: Double, m: Double): Double {
    val r = a % m
    return if (r < 0) r + m else r
}

fun horizontalAzimuth(vec: DoubleArray, up: DoubleArray = Contract.UP): Pair<Double, Double> {
    val n = norm(vec)
    if (!n.isFinite() || n < 1e-9) return Double.NaN to 0.0
    val proj = dot(vec, up)
    val h = doubleArrayOf(vec[0] - proj * up[0], vec[1] - proj * up[1], vec[2] - proj * up[2])
    val az = Math.toDegrees(atan2(h[2], h[0]))
    return az to (norm(h) / n)
}

fun secondarySignal(
    kind: String,
    shoulder: DoubleArray,
    elbow: DoubleArray,
    wrist: DoubleArray,
): Pair<Double, Double> {
    return when (kind) {
        "upper_arm_azimuth" -> horizontalAzimuth(sub(elbow, shoulder))
        "forearm_azimuth" -> horizontalAzimuth(sub(wrist, elbow))
        "wrist_circle" -> horizontalAzimuth(sub(wrist, shoulder))
        else -> error("unknown secondary signal $kind")
    }
}

fun trunkLeanDeg(world: Array<DoubleArray>): Double {
    val hipMid = doubleArrayOf(
        0.5 * (world[23][0] + world[24][0]),
        0.5 * (world[23][1] + world[24][1]),
        0.5 * (world[23][2] + world[24][2]),
    )
    val shMid = doubleArrayOf(
        0.5 * (world[11][0] + world[12][0]),
        0.5 * (world[11][1] + world[12][1]),
        0.5 * (world[11][2] + world[12][2]),
    )
    return elevationDeg(hipMid, shMid)
}

fun shrugRatio(world: Array<DoubleArray>, side: String): Double {
    val (ear, sh) = if (side == "left") 7 to 11 else 8 to 12
    val width = norm(sub(world[11], world[12]))
    if (width < 1e-6) return Double.NaN
    return dot(sub(world[ear], world[sh]), Contract.UP) / width
}

fun chainVisibility(worldVis: DoubleArray, routeIdx: Int): Double {
    val (kind, side) = Contract.ROUTES[routeIdx]
    val chain = Contract.KIND_CHAIN.getValue(kind)
    val (i0, i1, i2) = Contract.CHAIN_IDX.getValue(chain to side)
    return minOf(worldVis[i0], worldVis[i1], worldVis[i2])
}
