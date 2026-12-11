package com.rehablens.core

object Contract {
    const val VERSION = "mvp_tasks_v1"
    const val TIME_BASE_HZ = 15.0
    const val STEP_S = 1.0 / TIME_BASE_HZ

    val EXERCISES: List<String> = (1..16).map { it.toString().padStart(2, '0') }
    val SIDES: List<String> = listOf("left", "right")
    val POSTURES: List<String> = listOf("seated", "supine", "standing")
    val KINDS: List<String> = listOf(
        "knee_angle",
        "thigh_elevation_vs_vertical",
        "upper_arm_elevation_vs_vertical",
    )
    val ROUTES: List<Pair<String, String>> = KINDS.flatMap { k -> SIDES.map { s -> k to s } }

    val KIND_CHAIN: Map<String, String> = mapOf(
        "knee_angle" to "lower",
        "thigh_elevation_vs_vertical" to "lower",
        "upper_arm_elevation_vs_vertical" to "upper",
    )

    val CHAIN_IDX: Map<Pair<String, String>, Triple<Int, Int, Int>> = mapOf(
        ("lower" to "left") to Triple(23, 25, 27),
        ("lower" to "right") to Triple(24, 26, 28),
        ("upper" to "left") to Triple(11, 13, 15),
        ("upper" to "right") to Triple(12, 14, 16),
    )

    val ANGLE_SHOWN: Set<String> = setOf(
        "01", "02", "03", "04", "05", "06", "07", "08", "09", "13",
    )

    val SECONDARY_COUNTER: Map<String, String> = mapOf(
        "10" to "upper_arm_azimuth",
        "14" to "upper_arm_azimuth",
        "11" to "forearm_azimuth",
        "15" to "forearm_azimuth",
        "12" to "wrist_circle",
        "16" to "wrist_circle",
    )

    val REC_LANDMARKS: IntArray = intArrayOf(
        0, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32,
    )
    val N_REC_LM: Int = REC_LANDMARKS.size
    const val F_REC: Int = 19 * 3 + 19 + 1
    const val REC_VALID_COL: Int = F_REC - 1
    const val F_ANG: Int = 6 + 3 + 1 + 6 + 1
    const val ANG_GEOM_COL: Int = 9
    val ANG_ROUTE_COLS: IntRange = 10 until 16
    const val ANG_VALID_COL: Int = F_ANG - 1
    const val MIN_CHAIN_LEN_M: Double = 0.05
    const val MIN_BONE_M: Double = 0.02

    val UP: DoubleArray = doubleArrayOf(0.0, -1.0, 0.0)

    const val REC_WINDOW: Int = 64
    const val ANG_WINDOW: Int = 16

    val SIDE_TWIN: Map<String, String> = mapOf(
        "01" to "05", "02" to "06", "03" to "07", "04" to "08",
        "09" to "13", "10" to "14", "11" to "15", "12" to "16",
        "05" to "01", "06" to "02", "07" to "03", "08" to "04",
        "13" to "09", "14" to "10", "15" to "11", "16" to "12",
    )
}
