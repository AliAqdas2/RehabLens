package com.rehablens.core.live

import com.rehablens.core.Contract

/** The two trained models. */
interface SessionModels : AutoCloseable {
    /** Probabilities of the 16 exercises from a flat [REC_WINDOW x F_REC] window. */
    fun recognize(recWindow: FloatArray): DoubleArray

    /** q05, q50 and q95 in package degrees from a flat [ANG_WINDOW x F_ANG] window. */
    fun angle(angWindow: FloatArray): DoubleArray

    override fun close() = Unit
}

/**
 * Stand-in for replays and tests. It does NOT recognize anything: it names the recording's own
 * exercise after a delay like the real model's, and reads the plain geometry angle.
 */
class ScriptedModels(exerciseId: String, private val delaySteps: Int = 60) : SessionModels {
    private val index =
        Contract.EXERCISES.indexOf(exerciseId).also { require(it >= 0) { "Unknown exercise $exerciseId" } }
    private var steps = 0

    override fun recognize(recWindow: FloatArray): DoubleArray =
        if (steps++ < delaySteps) DoubleArray(16) { 1.0 / 16 }
        else DoubleArray(16) { if (it == index) 0.9 else 0.1 / 15 }

    override fun angle(angWindow: FloatArray): DoubleArray {
        val q = angWindow[angWindow.size - Contract.F_ANG + Contract.ANG_GEOM_COL].toDouble()
        return doubleArrayOf(q - 2, q, q + 2)
    }
}
