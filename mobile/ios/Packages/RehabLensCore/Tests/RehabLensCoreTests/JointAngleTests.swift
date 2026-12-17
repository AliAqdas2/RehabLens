import XCTest
@testable import RehabLensCore

final class JointAngleTests: XCTestCase {
    func testStraightLegIsOneEighty() {
        let hip = Vec3(0, 0, 0), knee = Vec3(0, 0.4, 0), ankle = Vec3(0, 0.8, 0)
        XCTAssertEqual(JointAngles.interior(hip, knee, ankle), 180, accuracy: 1e-9)
    }

    func testRightAngleKnee() {
        let hip = Vec3(0, 0, 0), knee = Vec3(0, 0.4, 0), ankle = Vec3(0.4, 0.4, 0)
        XCTAssertEqual(JointAngles.interior(hip, knee, ankle), 90, accuracy: 1e-9)
    }

    func testElevationAgainstUp() {
        let shoulder = Vec3(0, 0, 0)
        XCTAssertEqual(JointAngles.elevation(shoulder, Vec3(0, 0.3, 0)), 180, accuracy: 1e-9) // arm down
        XCTAssertEqual(JointAngles.elevation(shoulder, Vec3(0.3, 0, 0)), 90, accuracy: 1e-9)   // arm forward
        XCTAssertEqual(JointAngles.elevation(shoulder, Vec3(0, -0.3, 0)), 0, accuracy: 1e-9)   // arm up
    }

    func testDegenerateBoneIsNaN() {
        let p = Vec3(0.1, 0.2, 0.3)
        XCTAssertTrue(JointAngles.interior(p, p, Vec3(0, 1, 0)).isNaN)
        XCTAssertTrue(JointAngles.elevation(p, p).isNaN)
    }

    func testTargetFromLandmarkFrame() {
        var frame = Array(repeating: Landmark(position: Vec3(0, 0, 0), visibility: 0), count: 33)
        frame[23] = Landmark(position: Vec3(0, 0, 0), visibility: 1)
        frame[25] = Landmark(position: Vec3(0, 0.4, 0), visibility: 1)
        frame[27] = Landmark(position: Vec3(0.4, 0.4, 0), visibility: 1)
        XCTAssertEqual(JointAngles.target(kind: "knee_angle", side: "left", landmarks: frame), 90, accuracy: 1e-9)
        XCTAssertTrue(JointAngles.target(kind: "knee_angle", side: "left", landmarks: []).isNaN)
    }

    func testKneeDisplaySwapsBounds() {
        let d = toDisplay(kind: "knee_angle", q05: 100, q50: 110, q95: 125)
        XCTAssertEqual(d.label, "Knee flexion")
        XCTAssertEqual(d.q50, 70)
        XCTAssertEqual(d.q05, 55)
        XCTAssertEqual(d.q95, 80)
    }

    func testGoalRoundTrip() {
        for kind in Contract.kinds {
            let pkg = goalDisplayToPackage(kind: kind, displayValue: 40)
            XCTAssertEqual(toDisplay(kind: kind, q05: pkg, q50: pkg, q95: pkg).q50, 40, accuracy: 1e-9)
        }
    }
}
