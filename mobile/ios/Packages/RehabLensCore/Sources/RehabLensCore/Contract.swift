/// Constants shared with the model bundle. Mirrors `Contract.kt` on Android;
/// keep the two in step when the bundle contract changes.
public enum Contract {
    public static let version = "mvp_tasks_v1"
    public static let timeBaseHz = 15.0
    public static let stepSeconds = 1.0 / timeBaseHz

    public static let exercises: [String] = (1...16).map { String(format: "%02d", $0) }
    public static let sides = ["left", "right"]
    public static let postures = ["seated", "supine", "standing"]

    public static let kinds = [
        "knee_angle",
        "thigh_elevation_vs_vertical",
        "upper_arm_elevation_vs_vertical",
    ]

    public static let kindChain: [String: String] = [
        "knee_angle": "lower",
        "thigh_elevation_vs_vertical": "lower",
        "upper_arm_elevation_vs_vertical": "upper",
    ]

    /// Exercises whose angle is reliable enough to show in degrees.
    public static let angleShown: Set<String> = [
        "01", "02", "03", "04", "05", "06", "07", "08", "09", "13",
    ]

    public static let recWindow = 64
    public static let angWindow = 16
}
