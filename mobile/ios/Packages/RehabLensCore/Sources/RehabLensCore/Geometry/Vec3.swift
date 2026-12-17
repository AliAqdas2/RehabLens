import Foundation

/// A point or direction in MediaPipe world coordinates (metres, y points down).
public struct Vec3: Equatable, Sendable {
    public var x: Double
    public var y: Double
    public var z: Double

    public init(_ x: Double, _ y: Double, _ z: Double) {
        self.x = x; self.y = y; self.z = z
    }

    /// Vertical up in the MediaPipe world frame (decision U1).
    public static let up = Vec3(0, -1, 0)

    public static func - (a: Vec3, b: Vec3) -> Vec3 { Vec3(a.x - b.x, a.y - b.y, a.z - b.z) }

    public func dot(_ o: Vec3) -> Double { x * o.x + y * o.y + z * o.z }

    public var length: Double { dot(self).squareRoot() }

    /// Unit vector, or nil when the length is not finite or too small, as `_unit` in the reference.
    public var unit: Vec3? {
        let n = length
        guard n.isFinite, n >= 1e-9 else { return nil }
        return Vec3(x / n, y / n, z / n)
    }
}

/// One MediaPipe landmark: world position plus visibility score.
public struct Landmark: Equatable, Sendable {
    public var position: Vec3
    public var visibility: Double

    public init(position: Vec3, visibility: Double) {
        self.position = position
        self.visibility = visibility
    }
}
