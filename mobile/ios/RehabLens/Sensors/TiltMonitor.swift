import CoreMotion
import Foundation
import RehabLensCore

/// Publishes how far the phone leans from upright portrait. Angles are hidden
/// while it is over `Tilt.limitDegrees`; recognition keeps running.
@MainActor
final class TiltMonitor: ObservableObject {
    @Published private(set) var degrees: Double?
    @Published private(set) var isOverLimit = false

    private let motion = CMMotionManager()

    var isAvailable: Bool { motion.isDeviceMotionAvailable }

    func start() {
        guard motion.isDeviceMotionAvailable, !motion.isDeviceMotionActive else { return }
        motion.deviceMotionUpdateInterval = 1.0 / 30.0
        motion.startDeviceMotionUpdates(to: .main) { [weak self] data, _ in
            guard let self, let g = data?.gravity else { return }
            let deg = Tilt.degreesFromUpright(gravity: Vec3(g.x, g.y, g.z))
            self.degrees = deg
            self.isOverLimit = Tilt.isOverLimit(deg)
        }
    }

    func stop() {
        motion.stopDeviceMotionUpdates()
    }
}
