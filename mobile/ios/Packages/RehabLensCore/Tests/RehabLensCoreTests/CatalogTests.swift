import Foundation
import XCTest
@testable import RehabLensCore

final class CatalogTests: XCTestCase {
    private func entry(_ id: String) -> String {
        """
        "\(id)": {"chain": "lower", "name": "Exercise \(id)", "posture": "seated",
                  "route": 0, "side": "left", "target": "knee_angle"}
        """
    }

    func testDecodesAllSixteenExercises() throws {
        let json = "{" + Contract.exercises.map(entry).joined(separator: ",") + "}"
        let catalog = try Catalog.decode(Data(json.utf8))
        XCTAssertEqual(catalog.entries.count, 16)
        XCTAssertEqual(catalog["01"]?.target, "knee_angle")
    }

    func testRejectsCatalogWithMissingExercise() {
        let json = "{" + Contract.exercises.dropLast().map(entry).joined(separator: ",") + "}"
        XCTAssertThrowsError(try Catalog.decode(Data(json.utf8))) { error in
            XCTAssertEqual(error as? BundleError, .missingExercise("16"))
        }
    }

    func testContractCheck() throws {
        XCTAssertNoThrow(try checkContract(Data(#"{"contract": "mvp_tasks_v1"}"#.utf8)))
        XCTAssertThrowsError(try checkContract(Data(#"{"contract": "old_v0"}"#.utf8)))
    }

    func testRealBundleCatalogMatchesContract() throws {
        let root = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
            .deletingLastPathComponent()
        let bundle = root.appendingPathComponent("artifacts/final_mp_v1")
        guard let catalogData = try? Data(contentsOf: bundle.appendingPathComponent("catalog_v1.json")) else {
            throw XCTSkip("final_mp_v1 bundle not present")
        }
        let catalog = try Catalog.decode(catalogData)
        XCTAssertEqual(catalog["01"]?.name, "Knee bend no support")
        try checkContract(Data(contentsOf: bundle.appendingPathComponent("policy_mvp_v1.json")))
    }
}
