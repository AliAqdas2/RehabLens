import Foundation

public enum Tilt {
    /// Max tilt from upright portrait before angles are hidden (same limit as Android).
    public static let limitDegrees = 30.0

    /// Degrees from upright portrait for a CoreMotion gravity vector in device
    /// coordinates (x right, y up the screen, z out of the screen; units of g).
    /// 0 = phone standing upright; any lean adds to it; upside down is 180.
    /// Returns nil when gravity is not available (free fall or no reading).
    public static func degreesFromUpright(gravity g: Vec3) -> Double? {
        let n = g.length
        guard n.isFinite, n >= 1e-6 else { return nil }
        // Upright portrait: gravity points down the screen, i.e. along -y.
        let aligned = min(1, max(-1, -g.y / n))
        return acos(aligned) * 180 / .pi
    }

    public static func isOverLimit(_ degrees: Double?, limit: Double = limitDegrees) -> Bool {
        guard let degrees else { return false }
        return degrees > limit
    }
}
