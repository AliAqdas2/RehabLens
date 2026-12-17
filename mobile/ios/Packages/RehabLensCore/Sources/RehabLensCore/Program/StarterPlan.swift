import Foundation

/// One line of a rehab plan: an exercise with its dose.
public struct PlanItem: Codable, Equatable, Identifiable, Sendable {
    public let exercise: String
    public let sets: Int
    public let reps: Int
    public let restSec: Int

    public var id: String { exercise }

    /// Short dose text for lists, e.g. "3 sets × 12 reps".
    public var doseText: String {
        let s = sets == 1 ? "1 set" : "\(sets) sets"
        let r = reps == 1 ? "1 rep" : "\(reps) reps"
        return "\(s) × \(r)"
    }
}

/// The plan shipped with the app (`starter_plan.json`), used until a clinician sets one.
public struct StarterPlan: Codable, Equatable, Sendable {
    public let items: [PlanItem]

    public static func decode(_ data: Data) throws -> StarterPlan {
        try JSONDecoder().decode(StarterPlan.self, from: data)
    }

    /// Rough session length in minutes: about 3 s per rep plus rest between sets.
    public var estimatedMinutes: Int {
        let seconds = items.reduce(0) { total, item in
            total + item.sets * item.reps * 3 + max(0, item.sets - 1) * item.restSec
        }
        return max(1, Int((Double(seconds) / 60).rounded()))
    }
}
