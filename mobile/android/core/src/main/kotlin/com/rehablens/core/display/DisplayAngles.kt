package com.rehablens.core.display

data class DisplayAngle(
    val label: String,
    val q50: Double,
    val q05: Double,
    val q95: Double,
)

/**
 * Convert package-convention quantiles to clinical-style display units.
 * Sign-flipping conversions swap the interval bounds.
 */
fun toDisplay(kind: String, q05: Double, q50: Double, q95: Double): DisplayAngle {
    return when (kind) {
        "knee_angle" -> convert("Knee flexion", q05, q50, q95) { 180.0 - it }
        "upper_arm_elevation_vs_vertical" -> convert("Shoulder flexion", q05, q50, q95) { 180.0 - it }
        "thigh_elevation_vs_vertical" -> convert("Leg raise", q05, q50, q95) { 90.0 - it }
        else -> DisplayAngle(kind, q50, q05, q95)
    }
}

private fun convert(
    label: String,
    q05: Double,
    q50: Double,
    q95: Double,
    f: (Double) -> Double,
): DisplayAngle {
    val a = f(q05)
    val b = f(q50)
    val c = f(q95)
    return DisplayAngle(label, b, minOf(a, c), maxOf(a, c))
}

fun goalDisplayToPackage(kind: String, displayValue: Double): Double {
    return when (kind) {
        "knee_angle" -> 180.0 - displayValue
        "upper_arm_elevation_vs_vertical" -> 180.0 - displayValue
        "thigh_elevation_vs_vertical" -> 90.0 - displayValue
        else -> displayValue
    }
}
