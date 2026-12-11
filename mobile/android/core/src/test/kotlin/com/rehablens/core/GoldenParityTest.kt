package com.rehablens.core

import com.rehablens.core.bundle.BundleException
import com.rehablens.core.bundle.loadMvpBundle
import com.rehablens.core.counter.CircleCounter
import com.rehablens.core.counter.CounterParams
import com.rehablens.core.counter.RepCounter
import com.rehablens.core.cues.repCues
import com.rehablens.core.decision.StableDecider
import com.rehablens.core.display.toDisplay
import com.rehablens.core.features.recFeatures
import com.rehablens.core.features.routeFeatures
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.boolean
import kotlinx.serialization.json.double
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import java.io.File
import kotlin.math.abs
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertNull
import kotlin.test.assertTrue

class GoldenParityTest {
    private val json = Json { ignoreUnknownKeys = true }
    private val resources = File("src/test/resources/final_mp_v1")

    @Test
    fun recognitionAndAngleFeaturesMatchGolden() {
        val g = json.parseToJsonElement(resources.resolve("golden_compact.json").readText()).jsonObject
        val route = g.getValue("route").jsonPrimitive.int
        val world = g.getValue("world").jsonArray
        val vis = g.getValue("vis").jsonArray
        val detected = g.getValue("detected").jsonArray
        val recExp = g.getValue("rec_features").jsonArray
        val angExp = g.getValue("ang_features").jsonArray
        var worst = 0.0
        for (i in world.indices) {
            val w = parseWorld(world[i].jsonArray)
            val v = vis[i].jsonArray.map { it.jsonPrimitive.double }.toDoubleArray()
            val det = detected[i].jsonPrimitive.boolean
            val rec = recFeatures(w, v, det)
            val ang = routeFeatures(w, v, det, route)
            worst = maxOf(worst, maxAbs(rec, recExp[i].jsonArray), maxAbs(ang, angExp[i].jsonArray))
        }
        assertTrue(worst <= 1e-5, "worst feature abs diff $worst")
    }

    @Test
    fun missingHistoryRowsAreZerosPlusRouteOneHot() {
        val rec = recFeatures(Array(33) { DoubleArray(3) }, DoubleArray(33), false)
        assertTrue(rec.all { it == 0f })
        val ang = routeFeatures(Array(33) { DoubleArray(3) }, DoubleArray(33), false, 2)
        assertEquals(1f, ang[12])
        assertEquals(0f, ang[10])
        assertEquals(0f, ang[16])
    }

    @Test
    fun stableDeciderMatchesPythonScript() {
        val expected = json.parseToJsonElement(resources.resolve("synthetic_expected.json").readText())
            .jsonObject.getValue("decider").jsonArray.map {
                if (it is JsonNull) null else it.jsonPrimitive.int
            }
        val d = StableDecider()
        val got = mutableListOf<Int?>()
        repeat(20) {
            got += d.update(doubleArrayOf(0.7, 0.2, 0.1))
        }
        repeat(20) {
            got += d.update(doubleArrayOf(0.2, 0.7, 0.1))
        }
        repeat(20) {
            got += d.update(doubleArrayOf(0.3, 0.3, 0.4))
        }
        assertEquals(expected, got)
    }

    @Test
    fun goldenCounterAndCues() {
        val bundle = loadMvpBundle(resources)
        val g = json.parseToJsonElement(resources.resolve("golden_compact.json").readText()).jsonObject
        val q50 = g.getValue("q50_trace").jsonArray.map { it.jsonPrimitive.double }
        val params = bundle.policy.counter.getValue("01").params!!
        val counter = RepCounter(
            CounterParams(params.aMin, params.h, params.rRet, params.minRepS, params.refractoryS, params.maxGapS, params.emaAlpha),
        )
        val events = mutableListOf<com.rehablens.core.counter.RepEvent>()
        q50.forEachIndexed { i, v ->
            counter.update(i * Contract.STEP_S, v)?.let { events += it }
        }
        val expected = g.getValue("counter_events").jsonArray
        assertEquals(expected.size, events.size)
        expected.forEachIndexed { i, el ->
            val o = el.jsonObject
            val ev = events[i]
            assertEquals(o.getValue("complete_return").jsonPrimitive.boolean, ev.completeReturn)
            assertTrue(abs(o.getValue("t_start").jsonPrimitive.double - ev.tStart) < 1e-9)
            assertTrue(abs(o.getValue("t_peak").jsonPrimitive.double - ev.tPeak) < 1e-9)
            assertTrue(abs(o.getValue("t_end").jsonPrimitive.double - ev.tEnd) < 1e-9)
            val cues = repCues(ev, "01", bundle.policy)
            val expCues = o.getValue("cues").jsonArray.map { it.jsonPrimitive.content }
            assertEquals(expCues, cues)
        }
    }

    @Test
    fun syntheticCountersMatchPython() {
        val exp = json.parseToJsonElement(resources.resolve("synthetic_expected.json").readText()).jsonObject
        val p = CounterParams(aMin = 20.0, h = 10.0)
        val four = RepCounter(p)
        var n = 0
        var t = 0.0
        repeat(4) {
            repeat(30) {
                val v = 180.0 - 90.0 * (it + 1) / 30.0
                if (four.update(t, v) != null) n++
                t += Contract.STEP_S
            }
            repeat(30) {
                val v = 90.0 + 90.0 * (it + 1) / 30.0
                if (four.update(t, v) != null) n++
                t += Contract.STEP_S
            }
        }
        assertEquals(exp.getValue("four_reps_count").jsonPrimitive.int, n)

        val hold = RepCounter(p)
        var nHold = 0
        repeat(90) { if (hold.update(it * Contract.STEP_S, 180.0) != null) nHold++ }
        assertEquals(exp.getValue("hold_count").jsonPrimitive.int, nHold)

        val jitter = RepCounter(p)
        var nJit = 0
        repeat(90) {
            val v = 180.0 + 5.0 * kotlin.math.sin(it.toDouble())
            if (jitter.update(it * Contract.STEP_S, v) != null) nJit++
        }
        assertEquals(exp.getValue("jitter_count").jsonPrimitive.int, nJit)

        val part = RepCounter(p)
        var nPart = 0
        repeat(8) { if (part.update(it * Contract.STEP_S, 180.0 - 40.0 * (it + 1) / 8.0) != null) nPart++ }
        repeat(8) { if (part.update((8 + it) * Contract.STEP_S, 140.0 + 40.0 * (it + 1) / 8.0) != null) nPart++ }
        assertEquals(exp.getValue("partial_count").jsonPrimitive.int, nPart)

        val gap = RepCounter(p)
        var nGap = 0
        repeat(20) { if (gap.update(it * Contract.STEP_S, 180.0 - 3.0 * it) != null) nGap++ }
        repeat(20) { if (gap.update((20 + it) * Contract.STEP_S, Double.NaN, valid = false) != null) nGap++ }
        repeat(40) {
            val i = it
            val v = if (i < 20) 180.0 - 90.0 * i / 20.0 else 90.0 + 90.0 * (i - 20) / 20.0
            if (gap.update((40 + i) * Contract.STEP_S, v) != null) nGap++
        }
        assertEquals(exp.getValue("gap_count").jsonPrimitive.int, nGap)

        val circle = CircleCounter()
        var nC = 0
        repeat(180) {
            val az = (it * 6.5) % 360.0
            if (circle.update(it * Contract.STEP_S, az, 0.5) != null) nC++
        }
        assertEquals(exp.getValue("circle_count").jsonPrimitive.int, nC)
    }

    @Test
    fun displayConversionSwapsBounds() {
        val knee = toDisplay("knee_angle", 80.0, 90.0, 100.0)
        assertEquals("Knee flexion", knee.label)
        assertEquals(90.0, knee.q50)
        assertEquals(80.0, knee.q05)
        assertEquals(100.0, knee.q95)
        val kneeStraight = toDisplay("knee_angle", 180.0, 180.0, 180.0)
        assertEquals(0.0, kneeStraight.q50)
        val shoulder = toDisplay("upper_arm_elevation_vs_vertical", 170.0, 180.0, 180.0)
        assertEquals(0.0, shoulder.q50)
        assertEquals(0.0, shoulder.q05)
        assertEquals(10.0, shoulder.q95)
        val raise = toDisplay("thigh_elevation_vs_vertical", 180.0, 180.0, 180.0)
        assertEquals(-90.0, raise.q50)
    }

    @Test
    fun bundleLoaderRejectsBadContractAndMissingFile() {
        val ok = loadMvpBundle(resources)
        assertEquals(Contract.VERSION, ok.contract)
        val tmp = kotlin.io.path.createTempDirectory("bad-bundle").toFile()
        tmp.resolve("feature_spec.json").writeText("""{"contract":"nope","landmarker":{"sha256":"abc","file":"pose_landmarker_full.task"}}""")
        tmp.resolve("final_mp_v1.json").writeText("{}")
        tmp.resolve("catalog_v1.json").writeText("{}")
        tmp.resolve("policy_mvp_v1.json").writeText("""{"contract":"nope","counter":{},"typical":{},"status":{},"decision":{"dwell_steps":15,"p_min":0.6},"cue_cooldown_s":10,"incomplete_return_frac":0.3,"min_chain_visibility":0.5,"poor_tracking_window_steps":15}""")
        tmp.resolve("cue_text_v1.json").writeText("{}")
        assertFailsWith<BundleException> { loadMvpBundle(tmp) }
        tmp.deleteRecursively()
        val missing = kotlin.io.path.createTempDirectory("missing-bundle").toFile()
        assertFailsWith<BundleException> { loadMvpBundle(missing) }
        missing.deleteRecursively()
    }

    @Test
    fun lowConfidenceClearsStable() {
        val d = StableDecider()
        repeat(15) { d.update(doubleArrayOf(0.9, 0.05, 0.05)) }
        assertEquals(0, d.stable)
        repeat(15) { d.update(doubleArrayOf(0.2, 0.2, 0.2)) }
        assertNull(d.stable)
    }

    private fun parseWorld(frame: JsonArray): Array<DoubleArray> {
        return Array(frame.size) { i ->
            val xyz = frame[i].jsonArray
            doubleArrayOf(xyz[0].jsonPrimitive.double, xyz[1].jsonPrimitive.double, xyz[2].jsonPrimitive.double)
        }
    }

    private fun maxAbs(got: FloatArray, exp: JsonArray): Double {
        var m = 0.0
        for (i in got.indices) {
            m = maxOf(m, abs(got[i] - exp[i].jsonPrimitive.double))
        }
        return m
    }
}
