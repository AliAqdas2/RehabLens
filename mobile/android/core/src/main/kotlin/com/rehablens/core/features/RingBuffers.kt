package com.rehablens.core.features

import com.rehablens.core.Contract

class RecRingBuffer(private val size: Int = Contract.REC_WINDOW) {
    private val rows = Array(size) { missingRecRow() }
    private var filled = 0

    fun push(row: FloatArray) {
        System.arraycopy(rows, 1, rows, 0, size - 1)
        rows[size - 1] = row.copyOf()
        if (filled < size) filled++
    }

    fun window(): Array<FloatArray> = Array(size) { rows[it].copyOf() }

    fun asFlat(): FloatArray {
        val out = FloatArray(size * Contract.F_REC)
        var i = 0
        for (row in rows) {
            for (v in row) out[i++] = v
        }
        return out
    }
}

class AngRingBuffer(private val size: Int = Contract.ANG_WINDOW) {
    private var routeIdx: Int = 0
    private val rows = Array(size) { missingAngRow(0) }
    private var filled = 0

    fun clear(routeIdx: Int) {
        this.routeIdx = routeIdx
        for (i in 0 until size) rows[i] = missingAngRow(routeIdx)
        filled = 0
    }

    fun push(row: FloatArray) {
        System.arraycopy(rows, 1, rows, 0, size - 1)
        rows[size - 1] = row.copyOf()
        if (filled < size) filled++
    }

    fun asFlat(): FloatArray {
        val out = FloatArray(size * Contract.F_ANG)
        var i = 0
        for (row in rows) {
            for (v in row) out[i++] = v
        }
        return out
    }
}
