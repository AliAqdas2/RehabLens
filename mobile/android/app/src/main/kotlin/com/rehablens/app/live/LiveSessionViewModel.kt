package com.rehablens.app.live

import android.app.Application
import android.content.pm.ApplicationInfo
import android.media.AudioManager
import android.media.ToneGenerator
import android.os.SystemClock
import android.speech.tts.TextToSpeech
import android.util.Log
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.live.LiveSessionEngine
import com.rehablens.core.live.OverlayFrame
import com.rehablens.core.live.PoseSource
import com.rehablens.core.live.SessionModels
import com.rehablens.core.live.SessionPlan
import com.rehablens.core.live.SessionResult
import com.rehablens.core.live.SessionState
import com.rehablens.core.live.SessionStatus
import com.rehablens.core.live.VoiceGate
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/** Connects a [PoseSource] and the clock to the session engine. Apart from poses, call on the main thread. */
class LiveSessionViewModel(
    app: Application,
    bundle: MvpBundle,
    models: SessionModels,
    plan: SessionPlan,
) : AndroidViewModel(app) {
    private val engine = LiveSessionEngine(bundle, models, plan)
    private val _state = MutableStateFlow(engine.state)
    private val _overlay = MutableStateFlow(engine.overlay)
    private val _result = MutableStateFlow<SessionResult?>(null)
    private val _error = MutableStateFlow<String?>(null)
    val state: StateFlow<SessionState> = _state
    val overlay: StateFlow<OverlayFrame> = _overlay
    /** Set once the session is done and its result is stored. */
    val result: StateFlow<SessionResult?> = _result
    val error: StateFlow<String?> = _error

    /** Why reps count or don't, in numbers. Null except in debug builds. */
    val debugLine = MutableStateFlow<String?>(null)
    private val debug = app.applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE != 0

    @Volatile
    private var source: PoseSource? = null
    private val voiceGate = VoiceGate()
    @Volatile
    private var tts: TextToSpeech? = null
    @Volatile
    private var ttsReady = false
    @Volatile
    private var tones: ToneGenerator? = null

    var voiceCues: Boolean = false
        set(on) {
            field = on
            if (on && tts == null) {
                tts = TextToSpeech(getApplication()) { ttsReady = it == TextToSpeech.SUCCESS }
            }
            if (!on) tts?.stop()
        }

    init {
        // Off the main thread: a tick may wait for the models to catch up.
        viewModelScope.launch(Dispatchers.Default) {
            var before = engine.state.status
            while (isActive && engine.state.status != SessionStatus.DONE) {
                engine.tick(SystemClock.elapsedRealtime())
                publish()
                val now = engine.state.status
                if (before == SessionStatus.GET_READY && now.following) readyTone()
                before = now
                speakCue()
                if (debug) debugLine.value = engine.debugLine()
                delay(TICK_MS)
            }
            tts?.stop()
            val r = engine.result()
            if (r.sets.isNotEmpty()) {
                try {
                    withContext(Dispatchers.IO) { saveResult(app, r, System.currentTimeMillis()) }
                } catch (e: java.io.IOException) {
                    _error.value = e.message ?: e.toString()
                }
            }
            _result.value = r
        }
    }

    /** Use this source from now on. The caller closes it, after [detach]. */
    fun attach(source: PoseSource) {
        engine.onSourceChanged()
        this.source = source
        _error.value = null
        source.setActive(engine.needsPoses)
        source.start(
            onFrame = { if (this.source === source) { engine.onFrame(it); publish() } },
            onError = { if (this.source === source) _error.value = it.message ?: it.toString() },
        )
    }

    fun detach(source: PoseSource) {
        if (this.source === source) this.source = null
    }

    fun start() = engine.start()
    fun setTilted(tilted: Boolean) = engine.setTilted(tilted)
    fun pause() = act { pause() }
    fun resume() = act { resume() }
    fun finishRest() = act { finishRest() }
    fun countAnyway() = act { countAnyway() }
    fun skipExercise() = act { skipExercise() }
    fun end() = act { end() }

    private fun act(block: LiveSessionEngine.() -> Unit) {
        engine.block()
        publish()
        if (engine.state.activeCue == null) tts?.stop()
    }

    @Synchronized
    private fun publish() {
        _state.value = engine.state
        _overlay.value = engine.overlay
        source?.setActive(engine.needsPoses)
    }

    /** The patient is 2 m away by now and may be lying down, so they can't rely on the screen. */
    private fun readyTone() {
        try {
            val tones = tones ?: ToneGenerator(AudioManager.STREAM_MUSIC, ToneGenerator.MAX_VOLUME).also { tones = it }
            tones.startTone(ToneGenerator.TONE_PROP_BEEP, READY_TONE_MS)
        } catch (e: RuntimeException) { // no free audio track: the screen still says it
            Log.w("LiveSessionViewModel", "No ready tone", e)
        }
    }

    private fun speakCue() {
        val cue = engine.state.activeCue ?: return
        if (voiceCues && ttsReady && voiceGate.shouldSpeak(cue.id, SystemClock.elapsedRealtime())) {
            tts?.speak(cue.text, TextToSpeech.QUEUE_FLUSH, null, cue.id)
        }
    }

    override fun onCleared() {
        tts?.shutdown()
        tones?.release()
        engine.close()
    }

    private companion object {
        const val TICK_MS = 33L
        const val READY_TONE_MS = 200
    }
}
