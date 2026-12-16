package com.rehablens.app.data

import android.util.Log
import androidx.room.withTransaction
import com.rehablens.app.data.db.RehabDatabase
import com.rehablens.core.live.SessionResult
import com.rehablens.core.program.RepRecord
import com.rehablens.core.program.SessionOutcome
import com.rehablens.core.program.SessionRecord
import com.rehablens.core.program.SetRecord
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.Json
import java.io.File
import java.time.Instant
import java.time.ZoneId
import java.util.UUID

/**
 * Moves the `sessions/<end time>.json` files of earlier builds into the database. Not used yet: those files
 * can also hold debug replays, so the phone's owner has to agree first.
 */
class OldSessionImporter(
    private val db: RehabDatabase,
    private val sessions: RoomSessionRepository,
    private val knownExercises: () -> Set<String>,
    private val zone: ZoneId = ZoneId.systemDefault(),
) {
    /**
     * Returns how many sessions were added. Imported files are deleted, files that can't be read stay.
     * Throws, and keeps every file, if the database can't be written.
     */
    suspend fun importAll(dir: File): Int = withContext(Dispatchers.IO) {
        val files = dir.listFiles { f -> f.extension == "json" }.orEmpty().sorted()
        val readable = files.mapNotNull { file ->
            runCatching { file to read(file) }
                .onFailure { Log.w("OldSessionImporter", "Left ${file.name} in place: ${it.javaClass.simpleName}") }
                .getOrNull()
        }
        val added = db.withTransaction {
            readable.count { (_, session) ->
                // Already there if the app was stopped before it could delete the file.
                val isNew = db.sessions().status(session.id) == null
                if (isNew) sessions.insert(session)
                isNew
            }
        }
        readable.forEach { (file, _) -> file.delete() }
        added
    }

    /** The old files only know when the session ended, so every time in the record is that moment. */
    private fun read(file: File): SessionRecord {
        val endMs = file.nameWithoutExtension.toLong()
        val old = Json.decodeFromString(SessionResult.serializer(), file.readText())
        require(old.sets.isNotEmpty() && old.sets.all { it.exerciseId in knownExercises() }) { "Not a usable session" }
        return SessionRecord(
            id = stableId("$endMs"),
            startedAtMs = endMs,
            endedAtMs = endMs,
            date = Instant.ofEpochMilli(endMs).atZone(zone).toLocalDate(),
            outcome = if (old.completed) SessionOutcome.COMPLETED else SessionOutcome.ENDED_EARLY,
            feeling = null,
            bundleId = OLD_BUNDLE_ID,
            targets = emptyList(),
            sets = old.sets.mapIndexed { i, set ->
                SetRecord(
                    id = stableId("$endMs/$i"),
                    planItemId = null,
                    exerciseId = set.exerciseId,
                    setIndex = set.setIndex,
                    targetReps = set.targetReps ?: old.repsPerSet,
                    incompleteReps = set.incompleteReps, // 0 in the oldest files, which didn't record it
                    startedAtMs = endMs,
                    endedAtMs = endMs,
                    reps = set.reps.map { RepRecord(it.durationS, it.rangeDeg) },
                    cues = set.cues,
                )
            },
        )
    }

    /** The same file always gets the same ID, so it can't be imported twice. */
    private fun stableId(name: String) = UUID.nameUUIDFromBytes("old-session/$name".toByteArray()).toString()

    private companion object {
        /** The only bundle that ever wrote these files. */
        const val OLD_BUNDLE_ID = "final_mp_v1"
    }
}
