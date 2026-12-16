package com.rehablens.app.exercises

import android.util.Log
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.rehablens.app.data.AppContainer
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.program.ExerciseInfo
import com.rehablens.core.program.LastResult
import com.rehablens.core.program.PlanItem
import com.rehablens.core.program.ProgramRepository
import com.rehablens.core.program.SessionRepository
import com.rehablens.core.program.exerciseInfos
import com.rehablens.core.program.lastResults
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.emitAll
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.stateIn

sealed interface ExercisesState {
    data object Loading : ExercisesState
    data class Ready(
        val exercises: List<ExerciseInfo>,
        val plan: List<PlanItem> = emptyList(),
        /** By exercise name. */
        val last: Map<String, LastResult> = emptyMap(),
    ) : ExercisesState

    /** The model bundle or the database can't be opened. */
    data object Failed : ExercisesState
}

/** For the list and for the details of one exercise. */
class ExercisesViewModel(
    program: ProgramRepository,
    sessions: SessionRepository,
    loadBundle: suspend () -> MvpBundle,
) : ViewModel() {
    constructor(c: AppContainer) : this(c.program, c.sessions, c::bundle)

    val state: StateFlow<ExercisesState> = flow<ExercisesState> {
        val bundle = loadBundle()
        val exercises = exerciseInfos(bundle)
        emitAll(
            combine(program.plan, sessions.sessions()) { plan, saved ->
                ExercisesState.Ready(exercises, plan, lastResults(saved, bundle.catalog))
            },
        )
    }.catch {
        Log.e("ExercisesViewModel", "The exercises can't be shown", it)
        emit(ExercisesState.Failed)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), ExercisesState.Loading)
}
