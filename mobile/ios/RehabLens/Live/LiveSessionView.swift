import RehabLensCore
import SwiftUI

/// Live session screen. For now it shows the camera and the tilt check;
/// pose, rep counting and cues are added as the pipeline is ported.
struct LiveSessionView: View {
    let item: PlanItem
    @Environment(\.dismiss) private var dismiss
    @StateObject private var camera = CameraSession()
    @StateObject private var tilt = TiltMonitor()

    var body: some View {
        ZStack {
            Color.black.ignoresSafeArea()
            if camera.status == .running {
                CameraPreview(session: camera.session).ignoresSafeArea()
            }
            VStack(spacing: 0) {
                header
                Spacer()
                messagePanel
            }
        }
        .preferredColorScheme(.dark)
        .task {
            tilt.start()
            await camera.start()
        }
        .onDisappear {
            camera.stop()
            tilt.stop()
        }
    }

    private var header: some View {
        HStack {
            Button { dismiss() } label: {
                Image(systemName: "xmark").font(.headline).padding(10)
                    .background(.ultraThinMaterial, in: Circle())
            }
            .accessibilityLabel("End session")
            Spacer()
            VStack(spacing: 2) {
                Text(item.exercise).font(.headline)
                Text(item.doseText).font(.caption).foregroundStyle(.secondary)
            }
            Spacer()
            Color.clear.frame(width: 40, height: 40)
        }
        .padding()
    }

    private var messagePanel: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(message.title).font(.headline)
            if let detail = message.detail {
                Text(detail).font(.subheadline).foregroundStyle(.secondary)
            }
            Button("End session") { dismiss() }
                .buttonStyle(.bordered)
                .frame(maxWidth: .infinity)
                .padding(.top, 8)
        }
        .padding()
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(.black.opacity(0.85))
    }

    private var message: (title: String, detail: String?) {
        switch camera.status {
        case .denied:
            return ("Camera access is off", "Turn it on in Settings so RehabLens can follow your movement.")
        case .unavailable:
            return ("No front camera found", nil)
        case .idle:
            return ("Starting the camera…", nil)
        case .running where tilt.isOverLimit:
            return ("Stand your phone upright", "It leans too far, so measuring is on hold.")
        case .running:
            return ("Step back so your whole body is in frame.",
                    "Rep counting on iPhone is coming in the next update.")
        }
    }
}
