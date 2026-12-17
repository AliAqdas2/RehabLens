import Foundation

/// Counter settings from `policy_mvp_v1.json`. Same defaults as Android `CounterParams`.
public struct CounterParams: Equatable, Sendable {
    public var aMin: Double
    public var h: Double
    public var rRet: Double = 0.35
    public var minRepS: Double = 0.8
    public var refractoryS: Double = 0.3
    public var maxGapS: Double = 1.0
    public var emaAlpha: Double = 0.4
    public var baselineDrift: Double = 0.005

    public init(aMin: Double, h: Double, rRet: Double = 0.35, minRepS: Double = 0.8,
                refractoryS: Double = 0.3, maxGapS: Double = 1.0, emaAlpha: Double = 0.4) {
        self.aMin = aMin; self.h = h; self.rRet = rRet; self.minRepS = minRepS
        self.refractoryS = refractoryS; self.maxGapS = maxGapS; self.emaAlpha = emaAlpha
    }
}

/// One counted repetition.
public struct RepEvent: Equatable, Sendable {
    public let tStart: Double
    public let tPeak: Double
    public let tEnd: Double
    public let baseline: Double
    public let peak: Double
    public let endValue: Double
    public let direction: Int
    public let completeReturn: Bool

    public var duration: Double { tEnd - tStart }
    public var excursion: Double { (peak - baseline) * Double(direction) }
}

/// Out-and-back repetition counter on a 15 Hz signal (angle or azimuth).
/// Port of `RepCounter` in Android `:core` and `reference_inference.py`;
/// golden tests on both sides must keep agreeing.
public final class RepCounter {
    private enum Phase { case ready, outbound, returning }

    private let p: CounterParams
    public private(set) var direction = 0
    /// Rest value the current cycle is measured from; nil until the first valid sample.
    public private(set) var baseline: Double?

    private var phase = Phase.ready
    private var s: Double?
    private var peak = 0.0, trough = 0.0
    private var tStart = 0.0, tPeak = 0.0, tTrough = 0.0
    private var gap = 0.0
    private var lastCountT = -1e9

    public init(_ params: CounterParams) { p = params }

    public func reset() {
        phase = .ready; s = nil; baseline = nil
        peak = 0; trough = 0; tStart = 0; tPeak = 0; tTrough = 0
        gap = 0; lastCountT = -1e9
    }

    private func emit(tEnd: Double, endValue: Double, complete: Bool) -> RepEvent? {
        guard tEnd - tStart >= p.minRepS, tEnd - lastCountT >= p.refractoryS, let base = baseline else {
            return nil
        }
        lastCountT = tEnd
        return RepEvent(tStart: tStart, tPeak: tPeak, tEnd: tEnd, baseline: base, peak: peak,
                        endValue: endValue, direction: direction, completeReturn: complete)
    }

    /// Feed one step. Returns a rep when one completes on this step.
    public func update(t: Double, value: Double, valid: Bool = true) -> RepEvent? {
        guard valid, value.isFinite else {
            gap += Contract.stepSeconds
            if gap > p.maxGapS {
                let d = direction
                reset()
                direction = d
            }
            return nil
        }
        gap = 0
        let sv = s.map { p.emaAlpha * value + (1 - p.emaAlpha) * $0 } ?? value
        s = sv
        guard let base = baseline else {
            baseline = sv
            return nil
        }
        let d = Double(direction)

        switch phase {
        case .ready:
            let dev = sv - base
            if direction == 0, abs(dev) >= p.aMin { direction = dev > 0 ? 1 : -1 }
            if direction != 0, dev * Double(direction) >= p.aMin {
                phase = .outbound
                peak = sv; tPeak = t; tStart = t
            } else if abs(dev) < p.aMin {
                baseline = (1 - p.baselineDrift) * base + p.baselineDrift * sv
            }
            return nil

        case .outbound:
            if (sv - peak) * d > 0 {
                peak = sv; tPeak = t
            } else if (peak - sv) * d >= p.h {
                phase = .returning
                trough = sv; tTrough = t
            }
            return nil

        case .returning:
            if (sv - peak) * d > 0 {
                phase = .outbound
                peak = sv; tPeak = t
                return nil
            }
            if (trough - sv) * d > 0 { trough = sv; tTrough = t }
            let excursion = (peak - base) * d
            if (sv - base) * d <= p.rRet * excursion {
                let ev = emit(tEnd: t, endValue: sv, complete: true)
                phase = .ready
                return ev
            }
            if (sv - trough) * d >= p.h {
                let ev = emit(tEnd: tTrough, endValue: trough, complete: false)
                phase = .outbound
                peak = sv; tPeak = t; tStart = tTrough
                return ev
            }
            return nil
        }
    }
}

/// Counts full circles of an azimuth signal (wrist-circle exercises 12 and 16).
public final class CircleCounter {
    private let minRadius: Double, minRepS: Double, maxGapS: Double
    private var prev: Double?
    private var cum = 0.0, cumLast = 0.0, tLast = 0.0, gap = 0.0

    public init(minRadius: Double = 0.25, minRepS: Double = 0.8, maxGapS: Double = 1.0) {
        self.minRadius = minRadius; self.minRepS = minRepS; self.maxGapS = maxGapS
    }

    public func reset() { prev = nil; cum = 0; cumLast = 0; tLast = 0; gap = 0 }

    public func update(t: Double, azimuth az: Double, radius: Double, valid: Bool = true) -> RepEvent? {
        guard valid, az.isFinite, radius >= minRadius else {
            gap += Contract.stepSeconds
            if gap > maxGapS { reset(); tLast = t }
            return nil
        }
        gap = 0
        guard let last = prev else { prev = az; tLast = t; return nil }
        let delta = pythonMod(az - last + 180, 360) - 180
        prev = az
        cum += delta
        guard abs(cum - cumLast) >= 360 else { return nil }
        var ev: RepEvent?
        if t - tLast >= minRepS {
            ev = RepEvent(tStart: tLast, tPeak: t, tEnd: t, baseline: 0, peak: 360,
                          endValue: 0, direction: 1, completeReturn: true)
        }
        cumLast += 360 * (cum - cumLast).signum
        tLast = t
        return ev
    }
}

/// Python-style modulo: the result has the sign of the divisor.
func pythonMod(_ a: Double, _ b: Double) -> Double {
    let r = a.truncatingRemainder(dividingBy: b)
    return (r != 0 && (r < 0) != (b < 0)) ? r + b : r
}

private extension Double {
    var signum: Double { self > 0 ? 1 : (self < 0 ? -1 : 0) }
}
