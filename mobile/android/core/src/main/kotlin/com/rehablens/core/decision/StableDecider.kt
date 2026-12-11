package com.rehablens.core.decision

class StableDecider(
    private val pMin: Double = 0.6,
    private val dwellSteps: Int = 15,
) {
    var stable: Int? = null
        private set
    private var cand: Int? = null
    private var run: Int = 0
    private var low: Int = 0

    fun reset() {
        stable = null
        cand = null
        run = 0
        low = 0
    }

    fun update(probs: DoubleArray?): Int? {
        if (probs == null) {
            low += 1
            cand = null
            run = 0
            if (low >= dwellSteps) stable = null
            return stable
        }
        var top = 0
        var best = probs[0]
        for (i in 1 until probs.size) {
            if (probs[i] > best) {
                best = probs[i]
                top = i
            }
        }
        if (best < pMin) {
            low += 1
            cand = null
            run = 0
            if (low >= dwellSteps) stable = null
            return stable
        }
        low = 0
        if (top == cand) {
            run += 1
        } else {
            cand = top
            run = 1
        }
        if (run >= dwellSteps) stable = top
        return stable
    }
}
