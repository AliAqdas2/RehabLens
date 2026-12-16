package com.rehablens.app.data

import android.app.Application
import android.database.sqlite.SQLiteConstraintException
import android.database.sqlite.SQLiteDatabase
import android.os.Looper
import androidx.room.Room
import androidx.test.core.app.ApplicationProvider
import com.rehablens.app.data.db.RehabDatabase
import com.rehablens.core.bundle.parseCatalog
import com.rehablens.core.live.RepResult
import com.rehablens.core.live.SessionResult
import com.rehablens.core.live.SetResult
import com.rehablens.core.program.Feeling
import com.rehablens.core.program.PlanItem
import com.rehablens.core.program.Profile
import com.rehablens.core.program.RepRecord
import com.rehablens.core.program.SessionOutcome
import com.rehablens.core.program.SessionTarget
import com.rehablens.core.program.SetRecord
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.io.File
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.ZoneId

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], application = Application::class)
class DatabaseTest {
    @get:Rule
    val folder = TemporaryFolder()

    private val app = ApplicationProvider.getApplicationContext<Application>()
    private val catalog = parseCatalog(app.assets.open("final_mp_v1/catalog_v1.json").bufferedReader().use { it.readText() })
    private val readCatalog = {
        assertNotEquals("catalog read on the main thread", Looper.getMainLooper(), Looper.myLooper())
        catalog
    }
    private var time = 1_000L
    private lateinit var db: RehabDatabase
    private lateinit var profiles: RoomProfileRepository
    private lateinit var program: RoomProgramRepository
    private lateinit var sessions: RoomSessionRepository

    private val today = LocalDate.of(2026, 12, 16)
    private val knee = PlanItem("knee", "Knee bend no support", null, 1, 4, 30, DayOfWeek.entries.toSet())
    private val shoulder =
        PlanItem("shoulder", "Shoulder flexion", "right", 3, 12, 60, setOf(DayOfWeek.MONDAY, DayOfWeek.SUNDAY))
    private val targets = listOf(
        SessionTarget("shoulder", "Shoulder flexion", "right", 3, 12),
        SessionTarget("knee", "Knee bend no support", null, 1, 4),
    )

    private fun set(id: String, exerciseId: String = "01", startedAtMs: Long = 100, setIndex: Int = 0) = SetRecord(
        id, "knee", exerciseId, setIndex, 4, 1, startedAtMs, startedAtMs + 50,
        reps = (0 until 12).map { RepRecord(2.5 + it, 60.0 + it, 90.0 + it) } + RepRecord(3.0),
        cues = mapOf("too_fast" to 2, "incomplete_return" to 1),
    )

    @Before
    fun open() {
        // Room refuses main-thread queries here, as in the app.
        db = Room.inMemoryDatabaseBuilder(app, RehabDatabase::class.java).build()
        profiles = RoomProfileRepository(db) { time }
        program = RoomProgramRepository(db, readCatalog) { time }
        sessions = RoomSessionRepository(db, readCatalog) { time }
    }

    @After
    fun close() = db.close()

    private fun start(date: LocalDate = today, at: Long = 100) =
        runBlocking { sessions.start(at, date, "final_mp_v1", targets) }

    private fun load(id: String) = runBlocking { sessions.session(id).first() }

    private fun rowsIn(table: String): Int = runBlocking {
        db.openHelper.readableDatabase.query("SELECT COUNT(*) FROM $table").use { it.moveToFirst(); it.getInt(0) }
    }

    // Profile

    @Test
    fun profileIsSavedChangedAndDeleted() = runBlocking {
        assertNull(profiles.profile.first())
        val profile = Profile("Knee surgery", today, 12, "A. Therapist", "000", "Slowly")
        profiles.save(profile)
        assertEquals(profile, profiles.profile.first())
        profiles.save(Profile(condition = "Shoulder"))
        assertEquals(Profile(condition = "Shoulder"), profiles.profile.first())
        assertEquals(1, rowsIn("profile"))
        profiles.delete()
        assertNull(profiles.profile.first())
    }

    // Plan

    @Test
    fun planIsSavedInOrderAndReplaced() = runBlocking {
        program.replacePlan(listOf(shoulder, knee))
        assertEquals(listOf(shoulder, knee), program.plan.first())

        time = 2_000
        val changed = knee.copy(reps = 6, weekdays = setOf(DayOfWeek.FRIDAY))
        program.replacePlan(listOf(changed))
        assertEquals(listOf(changed), program.plan.first())
        val rows = db.plans().all().associateBy { it.id }
        assertTrue(rows.getValue("shoulder").archived)
        assertEquals(1_000L, rows.getValue("knee").createdAtMs)
        assertEquals(2_000L, rows.getValue("knee").updatedAtMs)

        program.replacePlan(listOf(knee, shoulder)) // an archived item can come back
        assertEquals(listOf(knee, shoulder), program.plan.first())
        program.delete("knee")
        assertEquals(listOf(shoulder), program.plan.first())
    }

    @Test
    fun planWithAnUnknownExerciseChangesNothing() {
        runBlocking { program.replacePlan(listOf(knee)) }
        for (bad in listOf(shoulder.copy(exerciseName = "Squat"), shoulder.copy(side = "both"))) {
            assertThrows(IllegalArgumentException::class.java) {
                runBlocking { program.replacePlan(listOf(knee.copy(reps = 9), bad)) }
            }
        }
        assertEquals(listOf(knee), runBlocking { program.plan.first() })
    }

    // Sessions

    @Test
    fun sessionReadsBackAsItWasWritten() = runBlocking {
        val id = start()
        assertEquals(SessionOutcome.IN_PROGRESS, load(id)!!.outcome)
        val second = set("b", "13", startedAtMs = 300)
        val first = set("a", startedAtMs = 200)
        sessions.addSet(id, second)
        sessions.addSet(id, first)
        sessions.finish(id, completed = true, endedAtMs = 900)
        sessions.setFeeling(id, Feeling.MILD)

        val saved = load(id)!!
        assertEquals(listOf(first, second), saved.sets)
        assertEquals(targets, saved.targets)
        assertEquals(SessionOutcome.COMPLETED, saved.outcome)
        assertEquals(Feeling.MILD, saved.feeling)
        assertEquals(listOf(100L, 900L), listOf(saved.startedAtMs, saved.endedAtMs))
        assertEquals(today, saved.date)
        assertEquals("final_mp_v1", saved.bundleId)

        sessions.setFeeling(id, null)
        assertNull(load(id)!!.feeling)
    }

    @Test
    fun sessionsAreFoundByDateNewestFirst() = runBlocking {
        val old = start(LocalDate.of(2025, 12, 31), 1)
        val morning = start(at = 10)
        val evening = start(at = 20)
        assertEquals(listOf(evening, morning, old), sessions.sessions().first().map { it.id })
        assertEquals(listOf(evening, morning), sessions.sessions(today, today).first().map { it.id })
        assertEquals(emptyList<String>(), sessions.sessions(today.plusDays(1)).first().map { it.id })
    }

    @Test
    fun laterPlanChangesDoNotTouchHistory() = runBlocking {
        program.replacePlan(listOf(shoulder, knee))
        val id = start()
        program.replacePlan(listOf(knee.copy(reps = 10)))
        program.delete("shoulder")
        assertEquals(targets, load(id)!!.targets)
    }

    @Test
    fun deletingASessionDeletesEverythingInIt() = runBlocking {
        val id = start()
        val other = start()
        sessions.addSet(id, set("a"))
        sessions.addSet(other, set("b"))
        sessions.delete(id)
        assertNull(load(id))
        assertEquals(listOf(set("b")), load(other)!!.sets)
        assertEquals(listOf(1, 2, 1, 13, 2), listOf("session", "session_target", "exercise_set", "rep", "set_cue").map(::rowsIn))
    }

    @Test
    fun onlyCatalogExercisesCanBeStored() {
        val id = start()
        for (unknown in listOf("17", "1", "")) {
            assertThrows(IllegalArgumentException::class.java) {
                runBlocking { sessions.addSet(id, set("a", unknown)) }
            }
        }
        assertThrows(IllegalArgumentException::class.java) {
            runBlocking { sessions.start(1, today, "final_mp_v1", listOf(targets[0].copy(exerciseName = "Squat"))) }
        }
        assertEquals(1, rowsIn("session"))
        assertEquals(0, rowsIn("exercise_set"))
        runBlocking { catalog.keys.forEach { sessions.addSet(id, set(it, it)) } }
        assertEquals(catalog.keys, load(id)!!.sets.map { it.exerciseId }.toSet())
    }

    @Test
    fun aFailedSetLeavesNothingBehindAndCanBeSavedAgain() {
        val id = start()
        val raw = db.openHelper.writableDatabase
        // Fails on the last table, after the set and its reps were written.
        raw.execSQL("CREATE TRIGGER fail BEFORE INSERT ON set_cue BEGIN SELECT RAISE(ABORT, 'disk'); END")
        assertThrows(SQLiteConstraintException::class.java) { runBlocking { sessions.addSet(id, set("a")) } }
        assertEquals(listOf(0, 0, 0), listOf("exercise_set", "rep", "set_cue").map(::rowsIn))
        raw.execSQL("DROP TRIGGER fail")
        runBlocking { sessions.addSet(id, set("a")) }
        assertEquals(listOf(set("a")), load(id)!!.sets)
    }

    @Test
    fun aFinishedSessionCannotChange() {
        val id = start()
        runBlocking { sessions.finish(id, completed = false, endedAtMs = 500) }
        assertThrows(IllegalStateException::class.java) { runBlocking { sessions.addSet(id, set("a")) } }
        assertThrows(IllegalStateException::class.java) { runBlocking { sessions.finish(id, true, 600) } }
        assertThrows(IllegalStateException::class.java) { runBlocking { sessions.setFeeling("other", Feeling.NONE) } }
        val saved = load(id)!!
        assertEquals(SessionOutcome.ENDED_EARLY, saved.outcome)
        assertEquals(500L, saved.endedAtMs)
        assertTrue(saved.sets.isEmpty())
    }

    @Test
    fun unfinishedSessionsAreClosed() = runBlocking {
        sessions.closeUnfinished() // nothing to do
        val done = start()
        sessions.finish(done, completed = true, endedAtMs = 500)
        val empty = start()
        val cutOff = start()
        sessions.addSet(cutOff, set("a", startedAtMs = 700))
        sessions.addSet(cutOff, set("b", startedAtMs = 200))
        val before = load(done)

        sessions.closeUnfinished()

        assertEquals(before, load(done))
        assertNull(load(empty))
        val closed = load(cutOff)!!
        assertEquals(SessionOutcome.ENDED_EARLY, closed.outcome)
        assertEquals(750L, closed.endedAtMs)
        assertEquals(2, closed.sets.size)
    }

    // Files of earlier builds

    private val endMs = 1_797_375_600_000 // 2026-12-15 23:00 UTC
    private val importer get() = OldSessionImporter(db, sessions, { catalog.keys }, ZoneId.of("Asia/Karachi"))

    private fun oldFile(name: String, exerciseId: String = "09"): File {
        val set = SetResult(
            0, exerciseId, "Shoulder flexion", "left", "Experimental",
            listOf(RepResult(2.0, 80.0), RepResult(3.0)), mapOf("too_fast" to 1),
        )
        val result = SessionResult(false, listOf(set, set.copy(setIndex = 1)), repsPerSet = 4)
        return folder.root.resolve(name).apply {
            writeText(Json.encodeToString(SessionResult.serializer(), result))
        }
    }

    @Test
    fun oldFilesAreImportedOnce() = runBlocking {
        val file = oldFile("$endMs.json")
        val content = file.readText()
        assertEquals(1, importer.importAll(folder.root))
        assertFalse(file.exists())
        val session = sessions.sessions().first().single()
        assertEquals(LocalDate.of(2026, 12, 16), session.date)
        assertEquals(SessionOutcome.ENDED_EARLY, session.outcome)
        assertEquals(listOf(0, 1), session.sets.map { it.setIndex })
        assertEquals(listOf(RepRecord(2.0, 80.0), RepRecord(3.0)), session.sets[0].reps)
        assertEquals(mapOf("too_fast" to 1), session.sets[0].cues)
        assertEquals(4, session.sets[0].targetReps)

        assertEquals(0, importer.importAll(folder.root))
        file.writeText(content) // as if the app had stopped before deleting it
        assertEquals(0, importer.importAll(folder.root))
        assertFalse(file.exists())
        assertEquals(listOf(session), sessions.sessions().first())
    }

    @Test
    fun unreadableOldFilesStayWhereTheyAre() = runBlocking {
        val bad = listOf(
            folder.newFile("$endMs.json").apply { writeText("{\"completed\": tr") },
            oldFile("notes.json"),
            oldFile("${endMs + 1}.json", exerciseId = "squat"),
        )
        val good = oldFile("${endMs + 2}.json")
        assertEquals(1, importer.importAll(folder.root))
        assertTrue(bad.all { it.exists() })
        assertFalse(good.exists())
        assertEquals(0, importer.importAll(folder.root.resolve("missing")))
    }

    @Test
    fun oldFilesStayWhenTheDatabaseCannotBeWritten() {
        val files = listOf(oldFile("$endMs.json"), oldFile("${endMs + 1}.json"))
        db.openHelper.writableDatabase
            .execSQL("CREATE TRIGGER fail BEFORE INSERT ON set_cue BEGIN SELECT RAISE(ABORT, 'disk'); END")
        assertThrows(SQLiteConstraintException::class.java) { runBlocking { importer.importAll(folder.root) } }
        assertTrue(files.all { it.exists() })
        assertEquals(0, rowsIn("session"))
    }

    // Schema

    /**
     * Builds a version 1 file from the committed schema and opens it with the current code, which makes Room
     * run its migrations and compare every table. Add later versions here with their migration.
     */
    @Test
    fun aVersion1FileOpensWithItsData() {
        val schema = Json.parseToJsonElement(
            File("schemas/${RehabDatabase::class.java.name}/1.json").readText(),
        ).jsonObject.getValue("database").jsonObject
        assertEquals(1, schema.getValue("version").jsonPrimitive.int)
        val file = folder.root.resolve("v1.db")
        SQLiteDatabase.openOrCreateDatabase(file, null).use { raw ->
            for (entity in schema.getValue("entities").jsonArray.map { it.jsonObject }) {
                val table = entity.getValue("tableName").jsonPrimitive.content
                val indices = entity["indices"]?.jsonArray.orEmpty().map { it.jsonObject }
                for (part in listOf(entity) + indices) {
                    raw.execSQL(part.getValue("createSql").jsonPrimitive.content.replace("\${TABLE_NAME}", table))
                }
            }
            schema.getValue("setupQueries").jsonArray.forEach { raw.execSQL(it.jsonPrimitive.content) }
            raw.execSQL("INSERT INTO session VALUES ('s', 1, 2, ${today.toEpochDay()}, 'COMPLETED', 'SEVERE', 'final_mp_v1', 3)")
            raw.execSQL("INSERT INTO exercise_set VALUES ('a', 's', NULL, '07', 0, 4, 0, 1, 2)")
            raw.execSQL("INSERT INTO rep VALUES ('a', 0, 2.5, 40.0, NULL)")
            raw.version = 1
        }
        val opened = Room.databaseBuilder(app, RehabDatabase::class.java, file.path).build()
        try {
            val session = runBlocking { RoomSessionRepository(opened, readCatalog).session("s").first() }!!
            assertEquals(today, session.date)
            assertEquals(Feeling.SEVERE, session.feeling)
            assertEquals("07", session.sets.single().exerciseId)
            assertEquals(listOf(RepRecord(2.5, 40.0)), session.sets.single().reps)
        } finally {
            opened.close()
        }
    }

    /** The real wiring: a file on disk, the catalog from the assets, and data that survives a restart. */
    @Test
    fun theAppKeepsItsDataAfterARestart() = runBlocking {
        AppContainer(app).program.replacePlan(listOf(knee))
        assertEquals(listOf(knee), AppContainer(app).program.plan.first())
        assertTrue(app.getDatabasePath(RehabDatabase.FILE_NAME).exists())
    }
}
