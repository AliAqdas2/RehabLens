package com.rehablens.core.live

/** Speak a cue once, then not again for [repeatMs]. */
class VoiceGate(private val repeatMs: Long = 8000) {
    private val lastSpoken = mutableMapOf<String, Long>()

    fun shouldSpeak(cueId: String, nowMs: Long): Boolean {
        val last = lastSpoken[cueId]
        if (last != null && nowMs - last < repeatMs) return false
        lastSpoken[cueId] = nowMs
        return true
    }
}
