package com.rehablens.ml

import android.content.Context
import com.rehablens.core.Contract
import com.rehablens.core.session.ModelOutputs
import com.rehablens.core.session.ModelRunner
import org.tensorflow.lite.Interpreter
import java.nio.MappedByteBuffer
import java.nio.channels.FileChannel

class OnDeviceModels(context: Context) : ModelRunner, AutoCloseable {
    private val rec: Interpreter = Interpreter(loadAsset(context, "final_mp_v1/recognizer.tflite"))
    private val ang: Interpreter = Interpreter(loadAsset(context, "final_mp_v1/angle.tflite"))
    private val recIn = Array(1) { Array(Contract.REC_WINDOW) { FloatArray(Contract.F_REC) } }
    private val angIn = Array(1) { Array(Contract.ANG_WINDOW) { FloatArray(Contract.F_ANG) } }
    private val classOut = Array(1) { FloatArray(16) }
    private val sideOut = Array(1) { FloatArray(2) }
    private val postureOut = Array(1) { FloatArray(3) }
    private val qOut = Array(1) { FloatArray(3) }
    private val recOutMap: Map<Int, Any> = mapRecOutputs()

    override fun run(recWindow: FloatArray, angWindow: FloatArray, routeActive: Boolean): ModelOutputs {
        copy(recWindow, recIn[0], Contract.REC_WINDOW, Contract.F_REC)
        rec.runForMultipleInputsOutputs(arrayOf(recIn), recOutMap)
        var quantiles: DoubleArray? = null
        if (routeActive) {
            copy(angWindow, angIn[0], Contract.ANG_WINDOW, Contract.F_ANG)
            ang.run(angIn, qOut)
            quantiles = DoubleArray(3) { qOut[0][it].toDouble() }
        }
        return ModelOutputs(
            classProbs = DoubleArray(16) { classOut[0][it].toDouble() },
            sideProbs = DoubleArray(2) { sideOut[0][it].toDouble() },
            postureProbs = DoubleArray(3) { postureOut[0][it].toDouble() },
            quantiles = quantiles,
        )
    }

    override fun close() {
        rec.close()
        ang.close()
    }

    private fun mapRecOutputs(): Map<Int, Any> {
        val map = mutableMapOf<Int, Any>()
        for (i in 0 until rec.outputTensorCount) {
            val name = rec.getOutputTensor(i).name().lowercase()
            map[i] = when {
                "side" in name -> sideOut
                "post" in name -> postureOut
                else -> classOut
            }
        }
        if (map.size < 3) {
            map[0] = classOut
            map[1] = sideOut
            map[2] = postureOut
        }
        return map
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
