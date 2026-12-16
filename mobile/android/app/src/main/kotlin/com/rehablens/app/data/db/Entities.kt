package com.rehablens.app.data.db

import androidx.room.ColumnInfo
import androidx.room.Embedded
import androidx.room.Entity
import androidx.room.ForeignKey
import androidx.room.Index
import androidx.room.PrimaryKey
import androidx.room.Relation
import com.rehablens.core.program.Feeling
import com.rehablens.core.program.SessionOutcome

// Dates are epoch days, so they sort and compare as numbers.

@Entity(tableName = "profile")
data class ProfileEntity(
    /** There is only one row. */
    @PrimaryKey val id: Int = 0,
    val condition: String?,
    val programStart: Long?,
    val programWeeks: Int?,
    val therapistName: String?,
    val therapistPhone: String?,
    val therapistNote: String?,
    val updatedAtMs: Long,
)

@Entity(tableName = "plan_item")
data class PlanItemEntity(
    @PrimaryKey val id: String,
    val exerciseName: String,
    val side: String?,
    val sets: Int,
    val reps: Int,
    val restSec: Int,
    /** Bit 0 is Monday. */
    val weekdays: Int,
    val position: Int,
    val archived: Boolean,
    val createdAtMs: Long,
    val updatedAtMs: Long,
)

@Entity(tableName = "session", indices = [Index("localDate")])
data class SessionEntity(
    @PrimaryKey val id: String,
    val startedAtMs: Long,
    val endedAtMs: Long?,
    val localDate: Long,
    val status: SessionOutcome,
    val feeling: Feeling?,
    val bundleId: String,
    val updatedAtMs: Long,
)

@Entity(
    tableName = "session_target",
    primaryKeys = ["sessionId", "planItemId"],
    foreignKeys = [
        ForeignKey(SessionEntity::class, ["id"], ["sessionId"], onDelete = ForeignKey.CASCADE),
    ],
)
data class SessionTargetEntity(
    val sessionId: String,
    val planItemId: String,
    val position: Int,
    val exerciseName: String,
    val side: String?,
    val sets: Int,
    val reps: Int,
)

@Entity(
    tableName = "exercise_set",
    indices = [Index("sessionId")],
    foreignKeys = [
        ForeignKey(SessionEntity::class, ["id"], ["sessionId"], onDelete = ForeignKey.CASCADE),
    ],
)
data class ExerciseSetEntity(
    @PrimaryKey val id: String,
    val sessionId: String,
    val planItemId: String?,
    val exerciseId: String,
    val setIndex: Int,
    val targetReps: Int?,
    val incompleteReps: Int,
    val startedAtMs: Long,
    val endedAtMs: Long,
)

@Entity(
    tableName = "rep",
    primaryKeys = ["setId", "repIndex"],
    foreignKeys = [
        ForeignKey(ExerciseSetEntity::class, ["id"], ["setId"], onDelete = ForeignKey.CASCADE),
    ],
)
data class RepEntity(
    val setId: String,
    val repIndex: Int,
    val durationS: Double,
    val rangeDeg: Double?,
    val endAngleDeg: Double?,
)

@Entity(
    tableName = "set_cue",
    primaryKeys = ["setId", "cueId"],
    foreignKeys = [
        ForeignKey(ExerciseSetEntity::class, ["id"], ["setId"], onDelete = ForeignKey.CASCADE),
    ],
)
data class SetCueEntity(
    val setId: String,
    val cueId: String,
    @ColumnInfo(name = "count") val shown: Int,
)

class SetWithDetails(
    @Embedded val set: ExerciseSetEntity,
    @Relation(parentColumn = "id", entityColumn = "setId") val reps: List<RepEntity>,
    @Relation(parentColumn = "id", entityColumn = "setId") val cues: List<SetCueEntity>,
)

class SessionWithDetails(
    @Embedded val session: SessionEntity,
    @Relation(parentColumn = "id", entityColumn = "sessionId") val targets: List<SessionTargetEntity>,
    @Relation(entity = ExerciseSetEntity::class, parentColumn = "id", entityColumn = "sessionId")
    val sets: List<SetWithDetails>,
)
