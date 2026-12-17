/// An angle interval in the units shown to the patient.
public struct DisplayAngle: Equatable, Sendable {
    public let label: String
    public let q50: Double
    public let q05: Double
    public let q95: Double
}

/// Convert package-convention quantiles to clinical-style display units.
/// Sign-flipping conversions swap the interval bounds. Same rules as Android `toDisplay`.
public func toDisplay(kind: String, q05: Double, q50: Double, q95: Double) -> DisplayAngle {
    switch kind {
    case "knee_angle":
        return convert("Knee flexion", q05, q50, q95) { 180 - $0 }
    case "upper_arm_elevation_vs_vertical":
        return convert("Shoulder flexion", q05, q50, q95) { 180 - $0 }
    case "thigh_elevation_vs_vertical":
        return convert("Leg raise", q05, q50, q95) { 90 - $0 }
    default:
        return DisplayAngle(label: kind, q50: q50, q05: q05, q95: q95)
    }
}

/// Inverse of the display conversion, for clinician range goals.
public func goalDisplayToPackage(kind: String, displayValue: Double) -> Double {
    switch kind {
    case "knee_angle", "upper_arm_elevation_vs_vertical": return 180 - displayValue
    case "thigh_elevation_vs_vertical": return 90 - displayValue
    default: return displayValue
    }
}

private func convert(
    _ label: String, _ q05: Double, _ q50: Double, _ q95: Double,
    _ f: (Double) -> Double
) -> DisplayAngle {
    let a = f(q05), b = f(q50), c = f(q95)
    return DisplayAngle(label: label, q50: b, q05: min(a, c), q95: max(a, c))
}
