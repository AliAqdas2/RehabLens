import Foundation
import RehabLensCore

/// One exercise as the patient sees it: both sides of the same movement
/// are shown once, as in the Android list.
struct ExerciseInfo: Identifiable, Equatable {
    let name: String
    let posture: String
    let target: String
    /// Exercise id per side, e.g. ["left": "01", "right": "05"].
    let ids: [String: String]
    let showsAngle: Bool
    let typical: [String: TypicalBand]

    var id: String { name }
}

@MainActor
final class ExercisesModel: ObservableObject {
    @Published private(set) var exercises: [ExerciseInfo] = []
    @Published private(set) var plan: [String: PlanItem] = [:]
    @Published private(set) var failed = false

    func load(bundle: Bundle = .main) {
        guard exercises.isEmpty else { return }
        do {
            let catalog = try Catalog.decode(try BundleFiles.data("catalog_v1", in: bundle))
            let policy = try Policy.decode(try BundleFiles.data("policy_mvp_v1", in: bundle))
            let starter = try StarterPlan.decode(try BundleFiles.data("starter_plan", in: bundle))
            exercises = Self.group(catalog: catalog, policy: policy)
            plan = Dictionary(starter.items.map { ($0.exercise, $0) }, uniquingKeysWith: { a, _ in a })
        } catch {
            failed = true
        }
    }

    static func group(catalog: Catalog, policy: Policy) -> [ExerciseInfo] {
        var order: [String] = []
        var byName: [String: [String: String]] = [:]
        for id in catalog.ids {
            guard let entry = catalog[id] else { continue }
            if byName[entry.name] == nil { order.append(entry.name) }
            byName[entry.name, default: [:]][entry.side] = id
        }
        return order.compactMap { name in
            guard let ids = byName[name], let first = ids.values.sorted().first,
                  let entry = catalog[first] else { return nil }
            return ExerciseInfo(
                name: name,
                posture: entry.posture,
                target: entry.target,
                ids: ids,
                showsAngle: ids.values.contains { policy.status[$0]?.showsAngle == true },
                typical: ids.reduce(into: [:]) { out, pair in out[pair.key] = policy.typical[pair.value] }
            )
        }
    }
}
