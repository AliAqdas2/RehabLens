package com.rehablens.ml

import android.content.Context
import com.rehablens.core.Contract
import com.rehablens.core.live.SessionModels
import com.rehablens.core.session.ModelOutputs
import com.rehablens.core.session.ModelRunner
import org.tensorflow.lite.Interpreter
import java.nio.MappedByteBuffer
import java.nio.channels.FileChannel

class OnDeviceModels(context: Context) : ModelRunner, SessionModels {
    private val rec: Interpreter = Interpreter(loadAsset(context, "final_mp_v1/recognizer.tflite"))
    private val ang: Interpreter = Interpreter(loadAsset(context, "final_mp_v1/angle.tflite"))
    private val recIn = Array(1) { Array(Contract.REC_WINDOW) { FloatArray(Contract.F_REC) } }
    private val angIn = Array(1) { Array(Contract.ANG_WINDOW) { FloatArray(Contract.F_ANG) } }
    private val classOut = Array(1) { FloatArray(16) }
    private val sideOut = Array(1) { FloatArray(2) }
    private val postureOut = Array(1) { FloatArray(3) }
    private val qOut = Array(1) { FloatArray(3) }
    private val recOutMap: Map<Int, Any> = mapRecOutputs()

    init {
        checkShapes()
    }

    override fun run(recWindow: FloatArray, angWindow: FloatArray, routeActive: Boolean): ModelOutputs {
        val classProbs = recognize(recWindow)
        val quantiles = if (routeActive) angle(angWindow) else null
        return ModelOutputs(
            classProbs = classProbs,
            sideProbs = DoubleArray(2) { sideOut[0][it].toDouble() },
            postureProbs = DoubleArray(3) { postureOut[0][it].toDouble() },
            quantiles = quantiles,
        )
    }

    override fun recognize(recWindow: FloatArray): DoubleArray {
        copy(recWindow, recIn[0], Contract.REC_WINDOW, Contract.F_REC)
        rec.runForMultipleInputsOutputs(arrayOf(recIn), recOutMap)
        return DoubleArray(16) { classOut[0][it].toDouble() }
    }

    override fun angle(angWindow: FloatArray): DoubleArray {
        copy(angWindow, angIn[0], Contract.ANG_WINDOW, Contract.F_ANG)
        ang.run(angIn, qOut)
        return DoubleArray(3) { qOut[0][it].toDouble() }
    }

    override fun close() {
        rec.close()
        ang.close()
    }

    /**
     * Map recognizer outputs by their size, not by name or order. The exported tensors are named
     * "PartitionedCall:N" and their order is not guaranteed, but the sizes are unique:
     * 16 = class_probs, 2 = side_probs, 3 = posture_probs.
     */
    private fun mapRecOutputs(): Map<Int, Any> {
        require(rec.outputTensorCount == 3) { "recognizer.tflite: expected 3 outputs, got ${rec.outputTensorCount}" }
        val map = mutableMapOf<Int, Any>()
        for (i in 0 until rec.outputTensorCount) {
            val shape = rec.getOutputTensor(i).shape()
            map[i] = when (shape.last()) {
                16 -> classOut
                2 -> sideOut
                3 -> postureOut
                else -> error("recognizer.tflite: unexpected output shape ${shape.contentToString()}")
            }
        }
        require(map.values.toSet().size == 3) { "recognizer.tflite: output sizes are not 16/2/3" }
        return map
    }

    private fun checkShapes() {
        val recIn = rec.getInputTensor(0).shape()
        require(recIn.contentEquals(intArrayOf(1, Contract.REC_WINDOW, Contract.F_REC))) {
            "recognizer.tflite: input shape ${recIn.contentToString()} != [1, ${Contract.REC_WINDOW}, ${Contract.F_REC}]"
        }
        val angIn = ang.getInputTensor(0).shape()
        require(angIn.contentEquals(intArrayOf(1, Contract.ANG_WINDOW, Contract.F_ANG))) {
            "angle.tflite: input shape ${angIn.contentToString()} != [1, ${Contract.ANG_WINDOW}, ${Contract.F_ANG}]"
        }
        require(ang.outputTensorCount == 1 && ang.getOutputTensor(0).shape().last() == 3) {
            "angle.tflite: expected one [1, 3] quantile output"
        }
    }

    private fun copy(src: FloatArray, dest: Array<FloatArray>, t: Int, f: Int) {
        var i = 0
        for (row in 0 until t) {
            for (c in 0 until f) dest[row][c] = src[i++]
        }
    }
}

fun loadAsset(context: Context, path: String): MappedByteBuffer {
    val afd = context.assets.openFd(path)
    afd.use {
        return it.createInputStream().channel.map(
            FileChannel.MapMode.READ_ONLY,
            it.startOffset,
            it.declaredLength,
        )
    }
}
