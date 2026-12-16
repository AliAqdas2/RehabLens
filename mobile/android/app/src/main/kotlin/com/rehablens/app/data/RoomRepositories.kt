package com.rehablens.app.data

import androidx.room.withTransaction
import com.rehablens.app.data.db.ExerciseSetEntity
import com.rehablens.app.data.db.PlanItemEntity
import com.rehablens.app.data.db.ProfileEntity
import com.rehablens.app.data.db.RehabDatabase
import com.rehablens.app.data.db.RepEntity
import com.rehablens.app.data.db.SessionEntity
import com.rehablens.app.data.db.SessionTargetEntity
import com.rehablens.app.data.db.SessionWithDetails
import com.rehablens.app.data.db.SetCueEntity
import com.rehablens.app.data.db.SetWithDetails
import com.rehablens.core.bundle.CatalogEntry
import com.rehablens.core.program.Feeling
import com.rehablens.core.program.PlanItem
import com.rehablens.core.program.Profile
import com.rehablens.core.program.ProfileRepository
import com.rehablens.core.program.ProgramRepository
import com.rehablens.core.program.RepRecord
import com.rehablens.core.program.SessionOutcome
import com.rehablens.core.program.SessionRecord
import com.rehablens.core.program.SessionRepository
import com.rehablens.core.program.SessionTarget
import com.rehablens.core.program.SetRecord
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import java.time.DayOfWeek
import java.time.LocalDate
import java.util.UUID

class RoomProfileRepository(
    private val db: RehabDatabase,
    private val now: () -> Long = System::currentTimeMillis,
) : ProfileRepository {
    override val profile: Flow<Profile?> = db.profiles().profile().map { it?.toProfile() }

    override suspend fun save(profile: Profile) = db.profiles().save(
        ProfileEntity(
            condition = profile.condition,
            programStart = profile.programStart?.toEpochDay(),
            programWeeks = profile.programWeeks,
            therapistName = profile.therapistName,
            therapistPhone = profile.therapistPhone,
            therapistNote = profile.therapistNote,
            updatedAtMs = now(),
        ),
    )

    override suspend fun delete() = db.profiles().delete()
}

/** [catalog] is only read inside transactions, which never run on the main thread. */
class RoomProgramRepository(
    private val db: RehabDatabase,
    private val catalog: () -> Map<String, CatalogEntry>,
    private val now: () -> Long = System::currentTimeMillis,
) : ProgramRepository {
    override val plan: Flow<List<PlanItem>> = db.plans().active().map { items -> items.map { it.toPlanItem() } }

    override suspend fun replacePlan(items: List<PlanItem>) = db.withTransaction {
        items.forEach { catalog().requireExercise(it.exerciseName, it.side) }
        require(items.distinctBy { it.id }.size == items.size) { "Plan items need different IDs" }
        val time = now()
        val known = db.plans().all().associateBy { it.id }
        val dropped = (known - items.map { it.id }.toSet()).values.filter { !it.archived }
        db.plans().save(
            items.mapIndexed { i, item -> item.toEntity(i, known[item.id]?.createdAtMs ?: time, time) } +
                dropped.map { it.copy(archived = true, updatedAtMs = time) },
        )
    }

    override suspend fun delete(itemId: String) = db.plans().delete(itemId)
}

/** [catalog] is only read inside transactions, which never run on the main thread. */
class RoomSessionRepository(
    private val db: RehabDatabase,
    private val catalog: () -> Map<String, CatalogEntry>,
    private val now: () -> Long = System::currentTimeMillis,
) : SessionRepository {
    private val dao = db.sessions()

    override fun sessions(from: LocalDate, to: LocalDate): Flow<List<SessionRecord>> =
        dao.between(from.toEpochDay(), to.toEpochDay()).map { rows -> rows.map { it.toRecord() } }

    override fun session(id: String): Flow<SessionRecord?> = dao.session(id).map { it?.toRecord() }

    override suspend fun start(
        startedAtMs: Long,
        date: LocalDate,
        bundleId: String,
        targets: List<SessionTarget>,
    ): String {
        val id = UUID.randomUUID().toString()
        insert(
            SessionRecord(
                id, startedAtMs, null, date, SessionOutcome.IN_PROGRESS, null, bundleId, targets, emptyList(),
            ),
        )
        return id
    }

    override suspend fun addSet(sessionId: String, set: SetRecord) = db.withTransaction {
        check(dao.status(sessionId) == SessionOutcome.IN_PROGRESS) { "Session $sessionId is not in progress" }
        insertSet(sessionId, set)
    }

    override suspend fun finish(sessionId: String, completed: Boolean, endedAtMs: Long) {
        val outcome = if (completed) SessionOutcome.COMPLETED else SessionOutcome.ENDED_EARLY
        check(dao.finish(sessionId, outcome, endedAtMs, now()) == 1) { "Session $sessionId is not in progress" }
    }

    override suspend fun setFeeling(sessionId: String, feeling: Feeling?) =
        check(dao.setFeeling(sessionId, feeling, now()) == 1) { "No session $sessionId" }

    override suspend fun delete(sessionId: String) = dao.delete(sessionId)

    override suspend fun closeUnfinished() = db.withTransaction {
        dao.deleteUnfinishedWithoutSets()
        dao.endUnfinished(now())
    }

    /** Store a whole session at once. */
    internal suspend fun insert(session: SessionRecord) = db.withTransaction {
        dao.insert(
            SessionEntity(
                session.id, session.startedAtMs, session.endedAtMs, session.date.toEpochDay(), session.outcome,
                session.feeling, session.bundleId, now(),
            ),
        )
        session.targets.forEach { catalog().requireExercise(it.exerciseName, it.side) }
        dao.insertTargets(
            session.targets.mapIndexed { i, t ->
                SessionTargetEntity(session.id, t.planItemId, i, t.exerciseName, t.side, t.sets, t.reps)
            },
        )
        session.sets.forEach { insertSet(session.id, it) }
    }

    private suspend fun insertSet(sessionId: String, set: SetRecord) {
        require(set.exerciseId in catalog()) { "Exercise ${set.exerciseId} is not in the catalog" }
        dao.insert(
            ExerciseSetEntity(
                set.id, sessionId, set.planItemId, set.exerciseId, set.setIndex, set.targetReps, set.incompleteReps,
                set.startedAtMs, set.endedAtMs,
            ),
        )
        dao.insertReps(set.reps.mapIndexed { i, r -> RepEntity(set.id, i, r.durationS, r.rangeDeg, r.endAngleDeg) })
        dao.insertCues(set.cues.map { (cue, count) -> SetCueEntity(set.id, cue, count) })
    }
}

private fun Map<String, CatalogEntry>.requireExercise(name: String, side: String?) =
    require(values.any { it.name == name && (side == null || it.side == side) }) {
        "${listOfNotNull(name, side).joinToString(", ")} is not in the catalog"
    }

private fun ProfileEntity.toProfile() = Profile(
    condition, programStart?.let(LocalDate::ofEpochDay), programWeeks, therapistName, therapistPhone, therapistNote,
)

private fun PlanItem.toEntity(position: Int, createdAtMs: Long, updatedAtMs: Long) = PlanItemEntity(
    id, exerciseName, side, sets, reps, restSec, weekdays.sumOf { 1 shl it.ordinal }, position, false,
    createdAtMs, updatedAtMs,
)

private fun PlanItemEntity.toPlanItem() = PlanItem(
    id, exerciseName, side, sets, reps, restSec,
    DayOfWeek.entries.filter { weekdays and (1 shl it.ordinal) != 0 }.toSet(),
)

private fun SessionWithDetails.toRecord() = SessionRecord(
    session.id, session.startedAtMs, session.endedAtMs, LocalDate.ofEpochDay(session.localDate), session.status,
    session.feeling, session.bundleId,
    targets.sortedBy { it.position }.map { SessionTarget(it.planItemId, it.exerciseName, it.side, it.sets, it.reps) },
    sets.map { it.toRecord() }.sortedWith(compareBy({ it.startedAtMs }, { it.setIndex }, { it.exerciseId })),
)

private fun SetWithDetails.toRecord() = SetRecord(
    set.id, set.planItemId, set.exerciseId, set.setIndex, set.targetReps, set.incompleteReps, set.startedAtMs,
    set.endedAtMs,
    reps.sortedBy { it.repIndex }.map { RepRecord(it.durationS, it.rangeDeg, it.endAngleDeg) },
    cues.associate { it.cueId to it.shown },
)
