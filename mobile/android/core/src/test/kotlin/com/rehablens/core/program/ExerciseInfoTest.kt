package com.rehablens.core.program

import com.rehablens.core.bundle.loadMvpBundle
import java.io.File
import java.time.LocalDate
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNotNull
import kotlin.test.assertNull

class ExerciseInfoTest {
    private val bundle = loadMvpBundle(File("src/test/resources/final_mp_v1"))
    private val infos = exerciseInfos(bundle)

    @Test
    fun theListEqualsTheCatalog() {
        assertEquals(8, infos.size)
        val listed = infos.flatMap { e -> e.sides.map { Triple(e.name, it.side, e.posture) } }
        val catalog = bundle.catalog.values.map { Triple(it.name, it.side, it.posture) }
        assertEquals(16, listed.size)
        assertEquals(catalog.toSet(), listed.toSet())
        for (e in infos) assertEquals(listOf("left", "right"), e.sides.map { it.side }, e.name)
    }

    @Test
    fun onlyExercisesWithAShownAngleHaveDegrees() {
        for (id in bundle.catalog.keys) {
            val entry = bundle.catalog.getValue(id)
            val info = infos.single { it.name == entry.name }
            val side = info.sides.single { it.side == entry.side }
            if (id in setOf("10", "11", "12", "14", "15", "16")) {
                assertNull(info.angle, id)
                assertNull(side.movement, id)
            } else {
                assertEquals(entry.target, info.angle, id)
                val band = bundle.policy.typical.getValue(id)
                assertEquals(band.excursionP10, assertNotNull(side.movement, id).low, id)
                assertEquals(band.excursionP90, side.movement!!.high, id)
            }
            assertEquals(bundle.policy.typical[id]?.durationP50, side.secondsPerRep, id)
        }
    }

    @Test
    fun theLastResultIsFromTheNewestSessionWithThatExercise() {
        fun set(exerciseId: String, reps: Int) = SetRecord(
            "s", null, exerciseId, 0, 4, 0, 0, 1, List(reps) { RepRecord(2.0) }, emptyMap(),
        )
        fun session(day: Int, vararg sets: SetRecord) = SessionRecord(
            "$day", day.toLong(), 1, LocalDate.of(2026, 12, day), SessionOutcome.COMPLETED, null, "b", emptyList(),
            sets.toList(),
        )
        val last = lastResults(
            listOf(
                session(14, set("01", 9)),
                session(16, set("09", 4)),
                session(15, set("01", 4), set("05", 3), set("02", 1)),
                session(13, set("01", 1)),
            ),
            bundle.catalog,
        )
        assertEquals(LastResult(LocalDate.of(2026, 12, 15), 2, 7), last["Knee bend no support"]) // left and right
        assertEquals(LastResult(LocalDate.of(2026, 12, 16), 1, 4), last["Shoulder flexion"])
        assertNull(last["Circular pendulum"])
    }
}
