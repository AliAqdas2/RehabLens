package com.rehablens.core.program

import com.rehablens.core.bundle.CatalogEntry
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.time.DayOfWeek

/** The plan that ships with the app until a physiotherapist's plan can be entered. Nobody prescribed it. */
object StarterPlan {
    private const val ID_PREFIX = "starter:"

    @Serializable
    private class PlanFile(val items: List<Item>)

    /** Without a side, either side counts. Without weekdays, it is planned every day. */
    @Serializable
    private class Item(
        val exercise: String,
        val side: String? = null,
        val sets: Int,
        val reps: Int,
        val restSec: Int,
        val weekdays: List<DayOfWeek> = DayOfWeek.entries,
    )

    /** Throws if the file is damaged or names an exercise the model doesn't know. */
    fun parse(text: String, catalog: Map<String, CatalogEntry>): List<PlanItem> {
        val items = Json.decodeFromString<PlanFile>(text).items.map {
            // The same exercise keeps its ID when the team changes its sets or reps.
            val id = ID_PREFIX + listOfNotNull(it.exercise, it.side).joinToString(":")
            PlanItem(id, it.exercise, it.side, it.sets, it.reps, it.restSec, it.weekdays.toSet())
        }
        for (item in items) require(catalog.values.any(item::accepts)) { "${item.id} is not in the catalog" }
        require(items.distinctBy { it.id }.size == items.size) { "The starter plan lists an exercise twice" }
        return items
    }

    fun owns(item: PlanItem): Boolean = item.id.startsWith(ID_PREFIX)
}
