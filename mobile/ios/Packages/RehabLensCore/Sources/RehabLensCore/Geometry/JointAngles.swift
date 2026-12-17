import Foundation

/// Raw 3D joint angles, matching `reference_inference.py` so the phone and
/// the Python reference agree. Results are in package degrees; use
/// `toDisplay` before showing them. NaN means the angle is undefined.
public enum JointAngles {
    /// MediaPipe BlazePose indices (proximal, middle, distal) per chain and side.
    public static let chainIndices: [String: (Int, Int, Int)] = [
        "lower.left": (23, 25, 27),
        "lower.right": (24, 26, 28),
        "upper.left": (11, 13, 15),
        "upper.right": (12, 14, 16),
    ]

    /// Angle at `b` between `a` and `c`, in degrees (180 = straight).
    public static func interior(_ a: Vec3, _ b: Vec3, _ c: Vec3) -> Double {
        guard let u = (a - b).unit, let w = (c - b).unit else { return .nan }
        return degrees(acos(clamp(u.dot(w))))
    }

    /// Angle of the proximal->distal bone from vertical up (0 = up, 180 = down).
    public static func elevation(_ proximal: Vec3, _ distal: Vec3, up: Vec3 = .up) -> Double {
        guard let u = (distal - proximal).unit else { return .nan }
        return degrees(acos(clamp(u.dot(up))))
    }

    /// Package-convention target angle for a kind from the three chain joints.
    public static func target(kind: String, _ j0: Vec3, _ j1: Vec3, _ j2: Vec3) -> Double {
        kind == "knee_angle" ? interior(j0, j1, j2) : elevation(j0, j1)
    }

    /// Target angle for a route straight from a frame of 33 landmarks.
    public static func target(kind: String, side: String, landmarks: [Landmark]) -> Double {
        guard let chain = Contract.kindChain[kind],
              let (i0, i1, i2) = chainIndices["\(chain).\(side)"],
              landmarks.count > max(i0, i1, i2) else { return .nan }
        return target(kind: kind, landmarks[i0].position, landmarks[i1].position, landmarks[i2].position)
    }

    private static func clamp(_ v: Double) -> Double { min(1, max(-1, v)) }
    private static func degrees(_ r: Double) -> Double { r * 180 / .pi }
}
