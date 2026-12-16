package com.rehablens.app

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import com.rehablens.ml.OnDeviceModels
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.double
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import kotlin.math.abs

/** The models the live session uses must match the Python reference on the device (TESTING.md section 3). */
@RunWith(AndroidJUnit4::class)
class GoldenModelsTest {
    private val instrumentation = InstrumentationRegistry.getInstrumentation()
    private val golden = Json.parseToJsonElement(
        instrumentation.context.assets.open("golden_v1.json").bufferedReader().use { it.readText() },
    ).jsonObject

    private fun flat(e: JsonElement): List<Double> =
        if (e is JsonArray) e.flatMap(::flat) else listOf((e as JsonPrimitive).double)

    private fun worst(windows: String, expected: String, run: (FloatArray) -> DoubleArray): Double {
        val inputs = golden.getValue(windows).jsonArray
        val outputs = golden.getValue(expected).jsonArray
        assertEquals(inputs.size, outputs.size)
        assertTrue(inputs.isNotEmpty())
        return inputs.indices.maxOf { i ->
            val got = run(FloatArray(flat(inputs[i]).size).also { a -> flat(inputs[i]).forEachIndexed { k, v -> a[k] = v.toFloat() } })
            val want = flat(outputs[i])
            assertEquals(want.size, got.size)
            got.indices.maxOf { abs(got[it] - want[it]) }
        }
    }

    @Test
    fun recognizerAndAngleModelMatchPython() = OnDeviceModels(instrumentation.targetContext).use { models ->
        val p = worst("rec_windows", "rec_class_probs", models::recognize)
        val a = worst("ang_windows", "ang_q", models::angle)
        println("golden: worst probability difference $p, worst angle difference $a")
        assertTrue("probability difference $p", p <= 1e-4)
        assertTrue("angle difference $a", a <= 0.01)
    }
}
