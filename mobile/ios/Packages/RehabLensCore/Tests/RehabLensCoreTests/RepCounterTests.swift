import Foundation
import XCTest
@testable import RehabLensCore

final class RepCounterTests: XCTestCase {
    private let step = Contract.stepSeconds

    /// Rest at 0, move out to `amplitude` and back, `reps` times, each rep `seconds` long.
    private func signal(reps: Int, amplitude: Double, seconds: Double, rest: Double = 1) -> [Double] {
        var out = Array(repeating: 0.0, count: Int(rest / step))
        let n = Int(seconds / step)
        for _ in 0..<reps {
            for i in 0..<n { out.append(amplitude * sin(Double.pi * Double(i) / Double(n))) }
            out += Array(repeating: 0.0, count: Int(rest / step))
        }
        return out
    }

    private func count(_ values: [Double], _ counter: RepCounter) -> [RepEvent] {
        values.enumerated().compactMap { i, v in counter.update(t: Double(i) * step, value: v) }
    }

    func testCountsCleanReps() {
        let reps = count(signal(reps: 4, amplitude: 60, seconds: 3), RepCounter(CounterParams(aMin: 30, h: 15)))
        XCTAssertEqual(reps.count, 4)
        XCTAssertTrue(reps.allSatisfy { $0.completeReturn && $0.direction == 1 })
        XCTAssertEqual(reps[0].excursion, 60, accuracy: 6)
    }

    func testCountsNegativeDirection() {
        let values = signal(reps: 3, amplitude: -50, seconds: 2.5)
        XCTAssertEqual(count(values, RepCounter(CounterParams(aMin: 30, h: 15))).count, 3)
    }

    func testIgnoresSmallMovements() {
        let values = signal(reps: 5, amplitude: 20, seconds: 2)
        XCTAssertTrue(count(values, RepCounter(CounterParams(aMin: 30, h: 15))).isEmpty)
    }

    func testIgnoresTooFastReps() {
        let values = signal(reps: 3, amplitude: 60, seconds: 0.5)
        XCTAssertTrue(count(values, RepCounter(CounterParams(aMin: 30, h: 15))).isEmpty)
    }

    func testLongGapResetsBaseline() {
        let counter = RepCounter(CounterParams(aMin: 30, h: 15))
        _ = counter.update(t: 0, value: 10)
        XCTAssertNotNil(counter.baseline)
        for i in 1...20 { _ = counter.update(t: Double(i) * step, value: .nan) }
        XCTAssertNil(counter.baseline)
    }

    func testCircleCounterCountsTurns() {
        let counter = CircleCounter()
        var count = 0
        let perTurn = 30 // 2 s per circle at 15 Hz
        for i in 0..<(perTurn * 3 + 1) {
            let az = pythonMod(Double(i) * 360 / Double(perTurn), 360)
            if counter.update(t: Double(i) * step, azimuth: az, radius: 0.5) != nil { count += 1 }
        }
        XCTAssertEqual(count, 3)
    }

    func testPythonMod() {
        XCTAssertEqual(pythonMod(-10, 360), 350)
        XCTAssertEqual(pythonMod(370, 360), 10)
        XCTAssertEqual(pythonMod(0, 360), 0)
    }
}
