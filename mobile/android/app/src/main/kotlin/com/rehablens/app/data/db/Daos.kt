package com.rehablens.app.data.db

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.Query
import androidx.room.Transaction
import androidx.room.Upsert
import com.rehablens.core.program.Feeling
import com.rehablens.core.program.SessionOutcome
import kotlinx.coroutines.flow.Flow

@Dao
interface ProfileDao {
    @Query("SELECT * FROM profile LIMIT 1")
    fun profile(): Flow<ProfileEntity?>

    @Upsert
    suspend fun save(profile: ProfileEntity)

    @Query("DELETE FROM profile")
    suspend fun delete()
}

@Dao
interface PlanDao {
    @Query("SELECT * FROM plan_item WHERE NOT archived ORDER BY position")
    fun active(): Flow<List<PlanItemEntity>>

    @Query("SELECT * FROM plan_item")
    suspend fun all(): List<PlanItemEntity>

    @Upsert
    suspend fun save(items: List<PlanItemEntity>)

    @Query("DELETE FROM plan_item WHERE id = :id")
    suspend fun delete(id: String)
}

@Dao
interface SessionDao {
    @Transaction
    @Query("SELECT * FROM session WHERE localDate BETWEEN :from AND :to ORDER BY startedAtMs DESC")
    fun between(from: Long, to: Long): Flow<List<SessionWithDetails>>

    @Transaction
    @Query("SELECT * FROM session WHERE id = :id")
    fun session(id: String): Flow<SessionWithDetails?>

    @Query("SELECT status FROM session WHERE id = :id")
    suspend fun status(id: String): SessionOutcome?

    @Insert
    suspend fun insert(session: SessionEntity)

    @Insert
    suspend fun insertTargets(targets: List<SessionTargetEntity>)

    @Insert
    suspend fun insert(set: ExerciseSetEntity)

    @Insert
    suspend fun insertReps(reps: List<RepEntity>)

    @Insert
    suspend fun insertCues(cues: List<SetCueEntity>)

    /** Returns the number of changed rows. */
    @Query(
        "UPDATE session SET status = :status, endedAtMs = :endedAtMs, updatedAtMs = :now " +
            "WHERE id = :id AND status = 'IN_PROGRESS'",
    )
    suspend fun finish(id: String, status: SessionOutcome, endedAtMs: Long, now: Long): Int

    /** Returns the number of changed rows. */
    @Query("UPDATE session SET feeling = :feeling, updatedAtMs = :now WHERE id = :id")
    suspend fun setFeeling(id: String, feeling: Feeling?, now: Long): Int

    @Query("DELETE FROM session WHERE id = :id")
    suspend fun delete(id: String)

    @Query(
        "DELETE FROM session WHERE status = 'IN_PROGRESS' " +
            "AND NOT EXISTS (SELECT 1 FROM exercise_set WHERE sessionId = session.id)",
    )
    suspend fun deleteUnfinishedWithoutSets()

    @Query(
        "UPDATE session SET status = 'ENDED_EARLY', updatedAtMs = :now, " +
            "endedAtMs = (SELECT MAX(endedAtMs) FROM exercise_set WHERE sessionId = session.id) " +
            "WHERE status = 'IN_PROGRESS'",
    )
    suspend fun endUnfinished(now: Long)
}
