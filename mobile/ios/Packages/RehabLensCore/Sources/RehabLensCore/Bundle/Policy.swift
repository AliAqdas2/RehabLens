import Foundation

/// Typical rep duration and range from the reference recordings, per exercise.
public struct TypicalBand: Codable, Equatable, Sendable {
    public let durationP5: Double
    public let durationP50: Double
    public let durationP95: Double
    public let excursionP10: Double
    public let excursionP50: Double
    public let excursionP90: Double

    enum CodingKeys: String, CodingKey {
        case durationP5 = "duration_p5", durationP50 = "duration_p50", durationP95 = "duration_p95"
        case excursionP10 = "excursion_p10", excursionP50 = "excursion_p50", excursionP90 = "excursion_p90"
    }
}

/// What the app may show for an exercise.
public struct ExerciseStatus: Codable, Equatable, Sendable {
    public let angleDisplay: String
    public let counter: String
    public let counterMethod: String
    public let rangeCues: String

    enum CodingKeys: String, CodingKey {
        case angleDisplay = "angle_display", counter
        case counterMethod = "counter_method", rangeCues = "range_cues"
    }

    public var showsAngle: Bool { angleDisplay == "shown" }
    public var rangeCuesEnabled: Bool { rangeCues == "enabled" }
}

public struct CounterConfig: Codable, Equatable, Sendable {
    public struct Params: Codable, Equatable, Sendable {
        public let aMin: Double
        public let h: Double
        public let emaAlpha: Double?
        public let maxGapS: Double?
        public let minRepS: Double?
        public let rRet: Double?
        public let refractoryS: Double?

        enum CodingKeys: String, CodingKey {
            case aMin = "a_min", h, emaAlpha = "ema_alpha", maxGapS = "max_gap_s"
            case minRepS = "min_rep_s", rRet = "r_ret", refractoryS = "refractory_s"
        }
    }

    public struct Circle: Codable, Equatable, Sendable {
        public let maxGapS: Double?
        public let minRadius: Double?
        public let minRepS: Double?

        enum CodingKeys: String, CodingKey {
            case maxGapS = "max_gap_s", minRadius = "min_radius", minRepS = "min_rep_s"
        }
    }

    public let method: String
    public let params: Params?
    public let circle: Circle?
}

public struct DecisionParams: Codable, Equatable, Sendable {
    public let dwellSteps: Int
    public let pMin: Double

    enum CodingKeys: String, CodingKey { case dwellSteps = "dwell_steps", pMin = "p_min" }
}

/// `policy_mvp_v1.json`: thresholds and per-exercise settings. Values come from
/// the bundle, never from constants in code, so a new bundle needs no app change.
public struct Policy: Codable, Sendable {
    public let contract: String
    public let counter: [String: CounterConfig]
    public let typical: [String: TypicalBand]
    public let status: [String: ExerciseStatus]
    public let decision: DecisionParams

    public static func decode(_ data: Data) throws -> Policy {
        try checkContract(data)
        return try JSONDecoder().decode(Policy.self, from: data)
    }

    /// Counter settings for an exercise, or nil if it uses the circle counter or has none.
    public func counterParams(for exercise: String) -> CounterParams? {
        guard let p = counter[exercise]?.params else { return nil }
        return CounterParams(
            aMin: p.aMin, h: p.h,
            rRet: p.rRet ?? 0.35, minRepS: p.minRepS ?? 0.8,
            refractoryS: p.refractoryS ?? 0.3, maxGapS: p.maxGapS ?? 1.0,
            emaAlpha: p.emaAlpha ?? 0.4
        )
    }
}
