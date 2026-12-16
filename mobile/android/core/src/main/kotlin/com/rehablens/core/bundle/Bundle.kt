package com.rehablens.core.bundle

import com.rehablens.core.Contract
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import java.io.File
import java.security.MessageDigest

private val json = Json { ignoreUnknownKeys = true }

@Serializable
data class CatalogEntry(
    val name: String,
    val chain: String,
    val posture: String,
    val route: Int,
    val side: String,
    val target: String,
)

@Serializable
data class TypicalBand(
    @SerialName("duration_p5") val durationP5: Double,
    @SerialName("duration_p50") val durationP50: Double,
    @SerialName("duration_p95") val durationP95: Double,
    @SerialName("excursion_p10") val excursionP10: Double,
    @SerialName("excursion_p50") val excursionP50: Double,
    @SerialName("excursion_p90") val excursionP90: Double,
)

@Serializable
data class CounterConfig(
    val method: String,
    val params: CounterParamValues? = null,
    val circle: CircleParams? = null,
)

@Serializable
data class CounterParamValues(
    @SerialName("a_min") val aMin: Double,
    val h: Double,
    @SerialName("ema_alpha") val emaAlpha: Double = 0.4,
    @SerialName("max_gap_s") val maxGapS: Double = 1.0,
    @SerialName("min_rep_s") val minRepS: Double = 0.8,
    @SerialName("r_ret") val rRet: Double = 0.35,
    @SerialName("refractory_s") val refractoryS: Double = 0.3,
)

@Serializable
data class CircleParams(
    @SerialName("max_gap_s") val maxGapS: Double = 1.0,
    @SerialName("min_radius") val minRadius: Double = 0.25,
    @SerialName("min_rep_s") val minRepS: Double = 0.8,
)

@Serializable
data class ExerciseStatus(
    @SerialName("angle_display") val angleDisplay: String,
    val counter: String,
    @SerialName("counter_method") val counterMethod: String,
    @SerialName("range_cues") val rangeCues: String,
)

@Serializable
data class DecisionParams(
    @SerialName("dwell_steps") val dwellSteps: Int,
    @SerialName("p_min") val pMin: Double,
)

@Serializable
data class Policy(
    val contract: String,
    val counter: Map<String, CounterConfig>,
    val typical: Map<String, TypicalBand>,
    val status: Map<String, ExerciseStatus>,
    val decision: DecisionParams,
    @SerialName("cue_cooldown_s") val cueCooldownS: Double,
    @SerialName("incomplete_return_frac") val incompleteReturnFrac: Double,
    @SerialName("min_chain_visibility") val minChainVisibility: Double,
    @SerialName("poor_tracking_window_steps") val poorTrackingWindowSteps: Int,
)

data class MvpBundle(
    val contract: String,
    val catalog: Map<String, CatalogEntry>,
    val policy: Policy,
    val cueText: Map<String, String>,
    val landmarkerSha256: String,
    val landmarkerFile: String,
)

class BundleException(message: String) : RuntimeException(message)

/** Exercise ID to entry. */
fun parseCatalog(text: String): Map<String, CatalogEntry> = json.decodeFromString(text)

fun loadMvpBundle(dir: File): MvpBundle {
    if (!dir.isDirectory) throw BundleException("Missing bundle directory: ${dir.path}")
    val specText = readRequired(dir, "feature_spec.json")
    val spec = json.parseToJsonElement(specText).jsonObject
    val contract = spec.getValue("contract").jsonPrimitive.content
    if (contract != Contract.VERSION) {
        throw BundleException("Unsupported contract $contract (need ${Contract.VERSION})")
    }
    val landmarker = spec.getValue("landmarker").jsonObject
    val expectedSha = landmarker.getValue("sha256").jsonPrimitive.content.lowercase()
    val landmarkerFile = landmarker.getValue("file").jsonPrimitive.content
    val task = dir.resolve(landmarkerFile)
    if (task.isFile) {
        val got = sha256(task)
        if (got != expectedSha) {
            throw BundleException("Landmarker SHA-256 mismatch: expected $expectedSha got $got")
        }
    }
    val manifest = json.parseToJsonElement(readRequired(dir, "final_mp_v1.json")).jsonObject
    val manifestContract = (manifest["train_config"] as? JsonObject)
        ?.get("contract")?.jsonPrimitive?.content
    if (manifestContract != null && manifestContract != Contract.VERSION) {
        throw BundleException("final_mp_v1.json contract $manifestContract")
    }
    val catalog = parseCatalog(readRequired(dir, "catalog_v1.json"))
    val policy = json.decodeFromString<Policy>(readRequired(dir, "policy_mvp_v1.json"))
    if (policy.contract != Contract.VERSION) {
        throw BundleException("policy contract ${policy.contract}")
    }
    val cueText = json.decodeFromString<Map<String, String>>(readRequired(dir, "cue_text_v1.json"))
    return MvpBundle(contract, catalog, policy, cueText, expectedSha, landmarkerFile)
}

private fun readRequired(dir: File, name: String): String {
    val f = dir.resolve(name)
    if (!f.isFile) throw BundleException("Missing $name")
    return f.readText()
}

fun sha256(file: File): String {
    val digest = MessageDigest.getInstance("SHA-256")
    file.inputStream().use { input ->
        val buf = ByteArray(64 * 1024)
        while (true) {
            val n = input.read(buf)
            if (n <= 0) break
            digest.update(buf, 0, n)
        }
    }
    return digest.digest().joinToString("") { "%02x".format(it) }
}
