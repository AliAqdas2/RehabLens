package com.rehablens.core.live

/**
 * Asks the recognizer one question only: is this clearly something else than the [selected] exercises?
 * It never chooses the exercise. [everything] is in the model's order.
 */
internal class MovementCheck(selected: List<Exercise>, private val everything: List<Exercise>) {
    // With one side selected the side matters. Exercises that move the same joint in the same posture can't
    // be told apart reliably, so they always count as the same movement.
    private val own = everything.map { e ->
        selected.any { s ->
            e.posture == s.posture && e.target == s.target && e.counter.method == s.counter.method &&
                (selected.size > 1 || e.side == s.side)
        }
    }
    private var against = 0
    private var agreed = 0

    /** Set while the patient is clearly doing this other exercise. */
    var different: Exercise? = null
        private set

    /** The model disagrees, but not for long enough to believe it. */
    val doubting: Boolean get() = different == null && against > 0

    /** The last answer, for debugging. */
    var top: Pair<Exercise, Double>? = null
        private set

    /** Feed the next 15 Hz answer. Null when there is nobody to judge: that changes nothing. */
    fun feed(probabilities: DoubleArray?) {
        if (probabilities == null) return
        val best = probabilities.indices.maxBy { probabilities[it] }
        top = everything[best] to probabilities[best]
        val mine = probabilities.indices.filter { own[it] }.sumOf { probabilities[it] }
        if (!own[best] && probabilities[best] >= OTHER_MIN && mine < OWN_MAX) {
            agreed = 0
            if (++against >= SURE_STEPS) different = everything[best]
        } else {
            against = 0
            if (++agreed >= CLEAR_STEPS) different = null
        }
    }

    fun reset() {
        against = 0
        agreed = 0
        different = null
        top = null
    }

    private companion object {
        const val OTHER_MIN = 0.8
        const val OWN_MAX = 0.2
        const val SURE_STEPS = 45 // 3 s
        const val CLEAR_STEPS = 15 // 1 s
    }
}
