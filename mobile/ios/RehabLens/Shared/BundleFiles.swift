import Foundation

/// Reads the model bundle JSON files copied into the app at build time.
enum BundleFiles {
    static func data(_ name: String, in bundle: Bundle = .main) throws -> Data {
        guard let url = bundle.url(forResource: name, withExtension: "json") else {
            throw CocoaError(.fileNoSuchFile, userInfo: [NSFilePathErrorKey: "\(name).json"])
        }
        return try Data(contentsOf: url)
    }
}
