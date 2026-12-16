package com.rehablens.app.today

import android.util.Log
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.rehablens.app.data.AppContainer
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.program.ProfileRepository
import com.rehablens.core.program.ProgramRepository
import com.rehablens.core.program.SessionRepository
import com.rehablens.core.program.TodayOverview
import com.rehablens.core.program.mondayOf
import com.rehablens.core.program.todayOverview
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.distinctUntilChanged
import kotlinx.coroutines.flow.emitAll
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.update
import java.time.Duration
import java.time.LocalDate
import java.time.ZonedDateTime

sealed interface TodayState {
    data object Loading : TodayState
    data class Ready(val today: TodayOverview) : TodayState

    /** The model bundle or the database can't be opened. */
    data object Failed : TodayState
}

@OptIn(ExperimentalCoroutinesApi::class)
class TodayViewModel(
    private val program: ProgramRepository,
    private val sessions: SessionRepository,
    private val profile: ProfileRepository,
    private val loadBundle: suspend () -> MvpBundle,
    private val refreshPlan: suspend () -> Unit,
    private val clock: () -> ZonedDateTime = ZonedDateTime::now,
) : ViewModel() {
    constructor(c: AppContainer) : this(c.program, c.sessions, c.profile, c::bundle, c::refreshStarterPlan)

    private val looks = MutableStateFlow(0)

    val state: StateFlow<TodayState> = flow<TodayState> {
        val bundle = loadBundle()
        refreshPlan()
        emitAll(looks.flatMapLatest { dates() }.distinctUntilChanged().flatMapLatest { overview(it, bundle) })
    }.catch {
        Log.e("TodayViewModel", "Today can't be shown", it)
        emit(TodayState.Failed)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), TodayState.Loading)

    /** Look at the clock again: the date or the time zone may have changed while the app was away. */
    fun onResume() = looks.update { it + 1 }

    /** Today's date, and the new one each time midnight passes. */
    private fun dates(): Flow<LocalDate> = flow {
        while (true) {
            val now = clock()
            emit(now.toLocalDate())
            val midnight = now.toLocalDate().plusDays(1).atStartOfDay(now.zone)
            delay(Duration.between(now, midnight).toMillis() + 1)
        }
    }

    private fun overview(date: LocalDate, bundle: MvpBundle): Flow<TodayState> = combine(
        program.plan, sessions.sessions(mondayOf(date), mondayOf(date).plusDays(6)), profile.profile,
    ) { plan, saved, profile ->
        TodayState.Ready(
            todayOverview(date, plan, saved, profile, bundle.catalog, bundle.policy.typical)
                // Finished sessions aren't in the database before step 8, so a count would be wrong.
                .copy(week = null),
        )
    }
}
