import Foundation
import XCTest
@testable import RehabLensCore

final class StarterPlanTests: XCTestCase {
    func testDecodesPlanAndDoseText() throws {
        let json = #"{"items": [{"exercise": "Shoulder flexion", "sets": 3, "reps": 12, "restSec": 30},"# +
            #"{"exercise": "Circular pendulum", "sets": 1, "reps": 1, "restSec": 0}]}"#
        let plan = try StarterPlan.decode(Data(json.utf8))
        XCTAssertEqual(plan.items.count, 2)
        XCTAssertEqual(plan.items[0].doseText, "3 sets × 12 reps")
        XCTAssertEqual(plan.items[1].doseText, "1 set × 1 rep")
        XCTAssertEqual(plan.estimatedMinutes, 3) // 108 s reps + 60 s rest + 3 s
    }
}
