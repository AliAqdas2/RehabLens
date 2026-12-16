package com.rehablens.core.live

import kotlinx.serialization.Serializable
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/** Where poses come from. The session screen knows nothing else about the camera. */
interface PoseSource : AutoCloseable {
    /** True when the picture is shown mirrored, as for the front camera. */
    val mirrored: Boolean

    /** Begin delivering frames, in time order, on the source's own thread. */
    fun start(onFrame: (PoseFrame) -> Unit, onError: (Throwable) -> Unit)

    /** Stop or resume pose work without releasing the source. */
    fun setActive(active: Boolean)
}

/** A synthetic clip. [exerciseId] is what the body model performs, for [ScriptedModels]. */
class PoseRecording(val id: String, val exerciseId: String, val frames: List<PoseFrame>) {
    init {
        require(frames.isNotEmpty()) { "Recording $id has no frames" }
        require(frames.zipWithNext().all { (a, b) -> a.t < b.t }) { "Recording $id is not in time order" }
    }
}

/** On disk only the landmarks in [landmarks] are kept: x, y, visibility in image and x, y, z in world. */
@Serializable
private class RecordingFile(
    val id: String,
    val exerciseId: String,
    val frameSize: FrameSize,
    val luma: Double,
    val landmarks: List<Int>,
    val frames: List<Row>,
) {
    @Serializable
    class Row(val t: Long, val image: List<Double>, val world: List<Double>)
}

fun parseRecording(json: String): PoseRecording {
    val file = liveJson.decodeFromString<RecordingFile>(json)
    val frames = file.frames.map { row ->
        if (row.image.isEmpty()) return@map PoseFrame(row.t, emptyList(), file.frameSize, null, file.luma)
        val image = MutableList(33) { Landmark(0.0, 0.0, visibility = 0.0) }
        val world = MutableList(33) { listOf(0.0, 0.0, 0.0) }
        file.landmarks.forEachIndexed { i, lm ->
            image[lm] = Landmark(row.image[3 * i], row.image[3 * i + 1], visibility = row.image[3 * i + 2])
            world[lm] = row.world.subList(3 * i, 3 * i + 3)
        }
        PoseFrame(row.t, image, file.frameSize, world, file.luma)
    }
    return PoseRecording(file.id, file.exerciseId, frames)
}

/** Plays a recording at its own speed, in a loop. Holds its place while inactive. */
class ReplayPoseSource(private val recording: PoseRecording, override val mirrored: Boolean = false) : PoseSource {
    private val executor = Executors.newSingleThreadScheduledExecutor { r -> Thread(r, "rehablens-replay") }

    @Volatile
    private var active = true
    private var index = 0
    private var loopOffset = 0L
    private var playedMs = 0.0
    private var lastNano = 0L

    override fun start(onFrame: (PoseFrame) -> Unit, onError: (Throwable) -> Unit) {
        lastNano = System.nanoTime()
        val first = recording.frames.first().t
        val length = recording.frames.last().t - first + LOOP_GAP_MS
        executor.scheduleWithFixedDelay({
            val now = System.nanoTime()
            if (active) playedMs += (now - lastNano) / 1e6
            lastNano = now
            try {
                while (active) {
                    val f = recording.frames[index]
                    val due = f.t - first + loopOffset
                    if (due > playedMs) break
                    onFrame(f.copy(t = due))
                    if (++index == recording.frames.size) {
                        index = 0
                        loopOffset += length
                    }
                }
            } catch (e: Exception) {
                onError(e)
                throw e // stops the schedule
            }
        }, 0, 5, TimeUnit.MILLISECONDS)
    }

    override fun setActive(active: Boolean) {
        this.active = active
    }

    override fun close() {
        active = false
        executor.shutdownNow()
    }

    private companion object {
        const val LOOP_GAP_MS = 50L
    }
}
