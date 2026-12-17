@preconcurrency import AVFoundation
import Foundation

/// Front camera capture for the live session. Frames stay in memory on the
/// phone; nothing is recorded or uploaded. Pose estimation will attach to
/// `session` through a video data output in a later step.
@MainActor
final class CameraSession: ObservableObject {
    enum Status: Equatable {
        case idle, running, denied, unavailable
    }

    @Published private(set) var status: Status = .idle
    let session = AVCaptureSession()
    private let queue = DispatchQueue(label: "rehablens.camera")
    private var configured = false

    func start() async {
        guard await Self.requestAccess() else {
            status = .denied
            return
        }
        if !configured {
            guard configure() else {
                status = .unavailable
                return
            }
            configured = true
        }
        let session = session
        queue.async { if !session.isRunning { session.startRunning() } }
        status = .running
    }

    func stop() {
        let session = session
        queue.async { if session.isRunning { session.stopRunning() } }
        if status == .running { status = .idle }
    }

    private func configure() -> Bool {
        guard let device = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: .front),
              let input = try? AVCaptureDeviceInput(device: device) else { return false }
        session.beginConfiguration()
        defer { session.commitConfiguration() }
        session.sessionPreset = .hd1280x720
        guard session.canAddInput(input) else { return false }
        session.addInput(input)
        return true
    }

    private static func requestAccess() async -> Bool {
        switch AVCaptureDevice.authorizationStatus(for: .video) {
        case .authorized: return true
        case .notDetermined: return await AVCaptureDevice.requestAccess(for: .video)
        default: return false
        }
    }
}
