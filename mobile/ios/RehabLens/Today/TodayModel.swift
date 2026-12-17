import Foundation
import RehabLensCore

/// Loads today's plan from the app bundle. A clinician-set plan will replace
/// the starter plan once local storage is ported.
@MainActor
final class TodayModel: ObservableObject {
    @Published private(set) var items: [PlanItem] = []
    @Published private(set) var postures: [String: String] = [:]
    @Published private(set) var estimatedMinutes = 0
    @Published private(set) var loadError: String?

    func load(bundle: Bundle = .main) {
        do {
            let plan = try StarterPlan.decode(try data(named: "starter_plan", in: bundle))
            let catalog = try Catalog.decode(try data(named: "catalog_v1", in: bundle))
            items = plan.items
            estimatedMinutes = plan.estimatedMinutes
            postures = Dictionary(
                catalog.entries.values.map { ($0.name, $0.posture.capitalized) },
                uniquingKeysWith: { first, _ in first }
            )
        } catch {
            loadError = "Could not load today's plan."
        }
    }

    private func data(named name: String, in bundle: Bundle) throws -> Data {
        guard let url = bundle.url(forResource: name, withExtension: "json") else {
            throw CocoaError(.fileNoSuchFile)
        }
        return try Data(contentsOf: url)
    }
}
