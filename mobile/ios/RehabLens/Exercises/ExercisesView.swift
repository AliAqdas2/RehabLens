import RehabLensCore
import SwiftUI

struct ExercisesView: View {
    @StateObject private var model = ExercisesModel()

    var body: some View {
        NavigationStack {
            List {
                if model.failed {
                    Text("The exercises can't be shown right now.").foregroundStyle(.secondary)
                } else {
                    Section {
                        ForEach(model.exercises) { exercise in
                            NavigationLink(value: exercise.name) {
                                VStack(alignment: .leading, spacing: 2) {
                                    Text(exercise.name).font(.body.weight(.medium))
                                    Text(exercise.posture.capitalized)
                                        .font(.subheadline).foregroundStyle(.secondary)
                                }
                            }
                        }
                    } header: {
                        Text("The 8 movements RehabLens can follow, each on the left and right side.")
                            .textCase(nil)
                    }
                }
            }
            .navigationTitle("Exercises")
            .navigationDestination(for: String.self) { name in
                if let exercise = model.exercises.first(where: { $0.name == name }) {
                    ExerciseDetailView(exercise: exercise, planItem: model.plan[name])
                }
            }
        }
        .task { model.load() }
    }
}

struct ExerciseDetailView: View {
    let exercise: ExerciseInfo
    let planItem: PlanItem?

    var body: some View {
        List {
            Section("In your plan") {
                if let planItem {
                    Text(planItem.doseText)
                    Text("Part of the starter plan.").font(.footnote).foregroundStyle(.secondary)
                } else {
                    Text("Not in your plan.")
                }
            }
            Section("What is measured") {
                Text(measures)
                if !exercise.showsAngle {
                    Text("Degrees are not shown for this exercise; reps are still counted.")
                        .font(.footnote).foregroundStyle(.secondary)
                }
            }
            if !exercise.typical.isEmpty {
                Section {
                    ForEach(exercise.typical.keys.sorted(), id: \.self) { side in
                        if let band = exercise.typical[side] {
                            LabeledContent(side.capitalized, value: typicalText(band))
                        }
                    }
                } header: {
                    Text("Typical in our reference recordings")
                } footer: {
                    Text("From healthy volunteers. Your physiotherapist sets your own goal.")
                }
            }
        }
        .navigationTitle(exercise.name)
        .navigationBarTitleDisplayMode(.inline)
    }

    private var measures: String {
        switch exercise.target {
        case "knee_angle": return "Knee flexion and repetitions"
        case "upper_arm_elevation_vs_vertical": return "Shoulder flexion and repetitions"
        case "thigh_elevation_vs_vertical": return "Leg raise and repetitions"
        default: return "Repetitions"
        }
    }

    private func typicalText(_ band: TypicalBand) -> String {
        let range = "\(Int(band.excursionP10.rounded()))–\(Int(band.excursionP90.rounded()))°"
        let seconds = String(format: "%.1f s per rep", band.durationP50)
        return exercise.showsAngle ? "\(range) · \(seconds)" : seconds
    }
}
