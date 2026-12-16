package com.rehablens.app.live

import android.content.Context
import com.rehablens.core.live.SessionResult
import kotlinx.serialization.json.Json
import java.io.File

/** Keep a finished session on this phone: reps, their timing and range, and tips. No video, no landmarks. */
fun saveResult(context: Context, result: SessionResult, endedAtMs: Long) {
    val dir = File(context.filesDir, "sessions").apply { mkdirs() }
    File(dir, "$endedAtMs.json").writeText(Json.encodeToString(SessionResult.serializer(), result))
}

class SessionSettings(context: Context) {
    private val prefs = context.getSharedPreferences("live_session", Context.MODE_PRIVATE)

    var voiceCues: Boolean
        get() = prefs.getBoolean("voice_cues", false)
        set(v) = prefs.edit().putBoolean("voice_cues", v).apply()

    /** On by default: it is the only camera that lets the patient see the screen. */
    var frontCamera: Boolean
        get() = prefs.getBoolean("front_camera", true)
        set(v) = prefs.edit().putBoolean("front_camera", v).apply()

    var noticeSeen: Boolean
        get() = prefs.getBoolean("notice_seen", false)
        set(v) = prefs.edit().putBoolean("notice_seen", v).apply()
}
