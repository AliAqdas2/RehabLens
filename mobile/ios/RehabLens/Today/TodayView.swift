import RehabLensCore
import SwiftUI

struct TodayView: View {
    @StateObject private var model = TodayModel()

    var body: some View {
        NavigationStack {
            List {
                if let error = model.loadError {
                    Text(error).foregroundStyle(.secondary)
                } else {
                    Section {
                        ForEach(model.items) { item in
                            PlanRow(item: item, posture: model.postures[item.exercise])
                        }
                    } footer: {
                        Text("About \(model.estimatedMinutes) minutes. Prop your phone 2 m away so your whole body is in frame.")
                    }
                }
            }
            .navigationTitle("Today's session")
            .safeAreaInset(edge: .bottom) {
                Button("Start session") {}
                    .buttonStyle(.borderedProminent)
                    .controlSize(.large)
                    .frame(maxWidth: .infinity)
                    .padding()
                    .disabled(true) // live session is not ported yet
            }
        }
        .task { model.load() }
    }
}

private struct PlanRow: View {
    let item: PlanItem
    let posture: String?

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text(item.exercise).font(.body.weight(.medium))
                Text(item.doseText).font(.subheadline).foregroundStyle(.secondary)
            }
            Spacer()
            if let posture {
                Text(posture).font(.footnote).foregroundStyle(.secondary)
            }
        }
    }
}

#Preview {
    TodayView()
}
