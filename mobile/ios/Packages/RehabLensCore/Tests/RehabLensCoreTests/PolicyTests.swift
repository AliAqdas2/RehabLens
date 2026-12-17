import Foundation
import XCTest
@testable import RehabLensCore

final class PolicyTests: XCTestCase {
    private func bundleFile(_ name: String) throws -> Data {
        var url = URL(fileURLWithPath: #filePath)
        for _ in 0..<7 { url.deleteLastPathComponent() }
        let file = url.appendingPathComponent("artifacts/final_mp_v1/\(name)")
        guard let data = try? Data(contentsOf: file) else { throw XCTSkip("final_mp_v1 bundle not present") }
        return data
    }

    func testRealPolicyCoversEveryExercise() throws {
        let policy = try Policy.decode(try bundleFile("policy_mvp_v1.json"))
        for id in Contract.exercises {
            XCTAssertNotNil(policy.status[id], "status \(id)")
            XCTAssertNotNil(policy.counter[id], "counter \(id)")
        }
        XCTAssertEqual(policy.decision.dwellSteps, 15)
    }

    func testAngleShownMatchesContract() throws {
        let policy = try Policy.decode(try bundleFile("policy_mvp_v1.json"))
        let shown = Set(policy.status.filter { $0.value.showsAngle }.keys)
        XCTAssertEqual(shown, Contract.angleShown)
    }

    func testCounterParamsForAngleExercise() throws {
        let policy = try Policy.decode(try bundleFile("policy_mvp_v1.json"))
        let p = try XCTUnwrap(policy.counterParams(for: "01"))
        XCTAssertGreaterThan(p.aMin, p.h)
    }

    func testRejectsOtherContract() {
        let json = #"{"contract": "old_v0", "counter": {}, "typical": {}, "status": {},"# +
            #""decision": {"dwell_steps": 15, "p_min": 0.6}}"#
        XCTAssertThrowsError(try Policy.decode(Data(json.utf8)))
    }
}
