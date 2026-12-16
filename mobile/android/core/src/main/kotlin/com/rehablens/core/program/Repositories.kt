package com.rehablens.core.program

import kotlinx.coroutines.flow.Flow
import java.time.LocalDate

// Where plans, sessions and the profile are kept. Flows emit again after every change. Writes either
// happen completely or throw and change nothing. Exercises outside the catalog are rejected with
// IllegalArgumentException.

interface ProfileRepository {
    /** Null until something is saved. */
    val profile: Flow<Profile?>
    suspend fun save(profile: Profile)
    suspend fun delete()
}

interface ProgramRepository {
    /** The current plan, in order. */
    val plan: Flow<List<PlanItem>>

    /** Make [items] the whole plan. Items that are no longer in it are kept as archived. */
    suspend fun replacePlan(items: List<PlanItem>)

    /** Remove an item for good. Past sessions keep their own copy of it. */
    suspend fun delete(itemId: String)
}

interface SessionRepository {
    /** Sessions with a date from [from] to [to], both included, newest first. */
    fun sessions(from: LocalDate = LocalDate.MIN, to: LocalDate = LocalDate.MAX): Flow<List<SessionRecord>>

    /** Null if there is no such session. */
    fun session(id: String): Flow<SessionRecord?>

    /** Returns the ID of the new session. */
    suspend fun start(startedAtMs: Long, date: LocalDate, bundleId: String, targets: List<SessionTarget>): String

    /** Add a finished set to a session that is in progress. */
    suspend fun addSet(sessionId: String, set: SetRecord)

    suspend fun finish(sessionId: String, completed: Boolean, endedAtMs: Long)

    suspend fun setFeeling(sessionId: String, feeling: Feeling?)

    suspend fun delete(sessionId: String)

    /**
     * Close sessions that were cut off by a crash: ended early at their last set, or deleted if they have
     * no sets. Only call this when no session is running.
     */
    suspend fun closeUnfinished()
}
