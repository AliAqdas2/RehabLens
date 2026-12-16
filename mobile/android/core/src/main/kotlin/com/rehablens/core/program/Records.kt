package com.rehablens.core.program

import java.time.DayOfWeek
import java.time.LocalDate

/** What the patient told us about themselves. Everything is optional. */
data class Profile(
    val condition: String? = null,
    val programStart: LocalDate? = null,
    val programWeeks: Int? = null,
    val therapistName: String? = null,
    val therapistPhone: String? = null,
    val therapistNote: String? = null,
) {
    init {
        require(programWeeks == null || programWeeks > 0) { "A program lasts at least one week" }
    }
}

/** One planned exercise. [side] is null when either side counts. */
data class PlanItem(
    val id: String,
    val exerciseName: String,
    val side: String?,
    val sets: Int,
    val reps: Int,
    val restSec: Int,
    val weekdays: Set<DayOfWeek>,
) {
    init {
        require(sets > 0 && reps > 0 && restSec >= 0) { "Sets and reps must be positive" }
        require(weekdays.isNotEmpty()) { "A planned exercise needs at least one weekday" }
    }
}

/** Copy of a plan item when the session started, so later plan changes never change history. */
data class SessionTarget(
    val planItemId: String,
    val exerciseName: String,
    val side: String?,
    val sets: Int,
    val reps: Int,
)

enum class SessionOutcome { IN_PROGRESS, COMPLETED, ENDED_EARLY }

/** Answer to "How do you feel now?". */
enum class Feeling { NONE, MILD, MODERATE, SEVERE }

/** Degrees are null when the angle isn't shown for the exercise or the start wasn't known. */
data class RepRecord(val durationS: Double, val rangeDeg: Double? = null, val endAngleDeg: Double? = null)

data class SetRecord(
    val id: String,
    /** The planned exercise this set counts towards, if any. */
    val planItemId: String?,
    /** Model ID, "01" to "16". Name and side come from the catalog. */
    val exerciseId: String,
    /** 0-based. */
    val setIndex: Int,
    val targetReps: Int?,
    val incompleteReps: Int,
    val startedAtMs: Long,
    val endedAtMs: Long,
    val reps: List<RepRecord>,
    /** Cue id to the number of times it was shown. */
    val cues: Map<String, Int>,
)

/** Derived results only. Holds no images, no landmarks and no model input. */
data class SessionRecord(
    val id: String,
    val startedAtMs: Long,
    /** Null while the session is in progress. */
    val endedAtMs: Long?,
    /** The patient's date when the session started, whatever the time zone is later. */
    val date: LocalDate,
    val outcome: SessionOutcome,
    val feeling: Feeling?,
    /** The model bundle that produced the results. */
    val bundleId: String,
    val targets: List<SessionTarget>,
    val sets: List<SetRecord>,
)
