package com.rehablens.core.program

import com.rehablens.core.bundle.CatalogEntry
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.live.AngleRange
import com.rehablens.core.live.exercisesFrom
import java.time.LocalDate

/** Typical values in our recordings, which are not goals. Null where there is none or it may not be shown. */
data class SideInfo(
    val side: String,
    /** Degrees moved in a rep, from the 10th to the 90th percentile. */
    val movement: AngleRange?,
    /** Median seconds per rep. */
    val secondsPerRep: Double?,
)

/** One exercise as the patient knows it. The model has a class for each side. */
data class ExerciseInfo(
    val name: String,
    val posture: String,
    val usesLeg: Boolean,
    /** The catalog's name of the measured angle. Null if only reps are counted. */
    val angle: String?,
    /** The policy's label for the rep counter, for example "Experimental". */
    val counterStatus: String,
    val sides: List<SideInfo>,
)

/** The 8 exercises the model knows, in its order, and nothing else. */
fun exerciseInfos(bundle: MvpBundle): List<ExerciseInfo> =
    exercisesFrom(bundle).groupBy { it.name }.map { (name, sides) ->
        val first = sides.first()
        ExerciseInfo(
            name = name,
            posture = first.posture,
            usesLeg = bundle.catalog.getValue(first.id).chain == "lower",
            angle = first.target.takeIf { sides.all { it.angleShown } },
            counterStatus = first.counterStatus,
            sides = sides.map { e ->
                SideInfo(
                    e.side,
                    e.typical?.takeIf { e.angleShown }?.let { AngleRange(it.excursionP10, it.excursionP90) },
                    e.typical?.durationP50,
                )
            },
        )
    }

/** What was counted for one exercise, both sides together, in the last session that had it. */
data class LastResult(val date: LocalDate, val sets: Int, val reps: Int)

fun lastResults(sessions: List<SessionRecord>, catalog: Map<String, CatalogEntry>): Map<String, LastResult> =
    buildMap {
        for (session in sessions.sortedBy { it.startedAtMs }) {
            for ((name, sets) in session.sets.groupBy { catalog.getValue(it.exerciseId).name }) {
                put(name, LastResult(session.date, sets.size, sets.sumOf { it.reps.size }))
            }
        }
    }
