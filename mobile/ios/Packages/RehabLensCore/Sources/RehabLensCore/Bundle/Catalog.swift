import Foundation

/// One exercise in `catalog_v1.json`.
public struct CatalogEntry: Codable, Equatable, Sendable {
    public let name: String
    public let chain: String
    public let posture: String
    public let route: Int
    public let side: String
    public let target: String
}

public enum BundleError: Error, Equatable {
    case contractMismatch(found: String)
    case missingExercise(String)
}

/// Exercise catalog keyed by the two-digit exercise id ("01" ... "16").
public struct Catalog: Sendable {
    public let entries: [String: CatalogEntry]

    public init(entries: [String: CatalogEntry]) throws {
        for id in Contract.exercises where entries[id] == nil {
            throw BundleError.missingExercise(id)
        }
        self.entries = entries
    }

    public static func decode(_ data: Data) throws -> Catalog {
        let entries = try JSONDecoder().decode([String: CatalogEntry].self, from: data)
        return try Catalog(entries: entries)
    }

    public subscript(id: String) -> CatalogEntry? { entries[id] }

    /// Exercise ids in catalogue order.
    public var ids: [String] { Contract.exercises }
}

/// The few fields of `final_mp_v1.json` the app checks at start-up.
public struct BundleManifest: Decodable, Sendable {
    public let id: String
    public let fingerprint: String
    public let catalogHash: String

    enum CodingKeys: String, CodingKey {
        case id, fingerprint
        case catalogHash = "catalog_hash"
    }
}

/// Reads `contract` from a bundle JSON file and refuses anything but the
/// contract this build was written for.
public func checkContract(_ data: Data) throws {
    struct Head: Decodable { let contract: String }
    let head = try JSONDecoder().decode(Head.self, from: data)
    guard head.contract == Contract.version else {
        throw BundleError.contractMismatch(found: head.contract)
    }
}
