import XCTest
@testable import RehabLensCore

final class TiltTests: XCTestCase {
    func testUprightIsZero() throws {
        XCTAssertEqual(try XCTUnwrap(Tilt.degreesFromUpright(gravity: Vec3(0, -1, 0))), 0, accuracy: 1e-9)
    }

    func testFlatOnTableIsNinety() throws {
        XCTAssertEqual(try XCTUnwrap(Tilt.degreesFromUpright(gravity: Vec3(0, 0, -1))), 90, accuracy: 1e-9)
    }

    func testSidewaysLeanCounts() throws {
        let rad = 40.0 * .pi / 180
        let deg = try XCTUnwrap(Tilt.degreesFromUpright(gravity: Vec3(sin(rad), -cos(rad), 0)))
        XCTAssertEqual(deg, 40, accuracy: 1e-9)
        XCTAssertTrue(Tilt.isOverLimit(deg))
    }

    func testUpsideDownIsFullyTilted() throws {
        XCTAssertEqual(try XCTUnwrap(Tilt.degreesFromUpright(gravity: Vec3(0, 1, 0))), 180, accuracy: 1e-9)
    }

    func testNoGravityGivesNoReading() {
        XCTAssertNil(Tilt.degreesFromUpright(gravity: Vec3(0, 0, 0)))
        XCTAssertFalse(Tilt.isOverLimit(nil))
    }

    func testSmallLeanIsAllowed() throws {
        let rad = 20.0 * .pi / 180
        let deg = try XCTUnwrap(Tilt.degreesFromUpright(gravity: Vec3(0, -cos(rad), -sin(rad))))
        XCTAssertFalse(Tilt.isOverLimit(deg))
    }
}
