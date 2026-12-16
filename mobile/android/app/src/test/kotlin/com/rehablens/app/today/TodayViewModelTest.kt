package com.rehablens.app.today

import android.util.Log
import com.rehablens.app.data.refreshStarterPlan
import com.rehablens.core.bundle.BundleException
import com.rehablens.core.bundle.loadMvpBundle
import com.rehablens.core.program.Feeling
import com.rehablens.core.program.PlanItem
import com.rehablens.core.program.Profile
import com.rehablens.core.program.ProfileRepository
import com.rehablens.core.program.ProgramRepository
import com.rehablens.core.program.SessionRecord
import com.rehablens.core.program.SessionRepository
import com.rehablens.core.program.SessionTarget
import com.rehablens.core.program.SetRecord
import com.rehablens.core.program.StarterPlan
import com.rehablens.core.program.TodayOverview
import com.rehablens.core.program.TodayStatus
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.advanceTimeBy
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.shadows.ShadowLog
import java.io.File
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.ZoneId
import java.time.ZonedDateTime

@OptIn(ExperimentalCoroutinesApi::class)
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], application = android.app.Application::class)
class TodayViewModelTest {
    private val dispatcher = StandardTestDispatcher()
    private val bundle = loadMvpBundle(File("../core/src/test/resources/final_mp_v1"))
    private val program = FakeProgram()
    private val starter = StarterPlan.parse(File("src/main/assets/starter_plan.json").readText(), bundle.catalog)
    private val karachi = ZoneId.of("Asia/Karachi")

    @Before
    fun before() = Dispatchers.setMain(dispatcher)

    @After
    fun after() = Dispatchers.resetMain()

    private fun model(load: suspend () -> Unit = {}, clock: () -> ZonedDateTime) = TodayViewModel(
        program, NoSessions, object : ProfileRepository {
            override val profile = flowOf<Profile?>(null)
            override suspend fun save(profile: Profile) = error("not used")
            override suspend fun delete() = error("not used")
        },
        loadBundle = { load(); bundle },
        refreshPlan = { refreshStarterPlan(program) { starter } },
        clock = clock,
    )

    private fun TestScope.show(model: TodayViewModel) {
        backgroundScope.launch { model.state.collect {} }
        runCurrent()
    }

    private val TodayViewModel.today: TodayOverview get() = (state.value as TodayState.Ready).today

    @Test
    fun midnightAndTimeZoneChangesMoveToday() = runTest(dispatcher) {
        val start = ZonedDateTime.of(2026, 12, 31, 23, 59, 30, 0, karachi)
        var zone = karachi
        val model = model { start.plusNanos(testScheduler.currentTime * 1_000_000).withZoneSameInstant(zone) }
        show(model)
        assertEquals(LocalDate.of(2026, 12, 31), model.today.date)
        assertEquals(TodayStatus.PLANNED, model.today.status)
        assertEquals(8, model.today.items.size)

        advanceTimeBy(29_000)
        assertEquals(LocalDate.of(2026, 12, 31), model.today.date)
        advanceTimeBy(2_000)
        assertEquals(LocalDate.of(2027, 1, 1), model.today.date)
        advanceTimeBy(24 * 3600_000L)
        assertEquals(LocalDate.of(2027, 1, 2), model.today.date)

        zone = ZoneId.of("America/New_York") // where it is still the day before
        model.onResume()
        runCurrent()
        assertEquals(LocalDate.of(2027, 1, 1), model.today.date)
    }

    @Test
    fun planChangesShowAtOnce() = runTest(dispatcher) {
        val model = model { ZonedDateTime.of(2026, 12, 16, 12, 0, 0, 0, karachi) }
        show(model)
        program.replacePlan(listOf(starter[0].copy(weekdays = setOf(DayOfWeek.MONDAY))))
        runCurrent()
        assertEquals(TodayStatus.REST_DAY, model.today.status)
        program.replacePlan(emptyList())
        runCurrent()
        assertEquals(TodayStatus.NO_PLAN, model.today.status)
    }

    @Test
    fun aDamagedBundleIsReported() = runTest(dispatcher) {
        val model = model({ throw BundleException("damaged") }) { ZonedDateTime.now() }
        show(model)
        assertEquals(TodayState.Failed, model.state.value)
        assertEquals(1, ShadowLog.getLogsForTag("TodayViewModel").count { it.type == Log.ERROR })
    }

    @Test
    fun theStarterPlanIsRefreshedButNeverReplacesAnotherPlan() = runBlocking {
        suspend fun refresh(read: () -> List<PlanItem>) = refreshStarterPlan(program, read)
        refresh { StarterPlan.parse("broken", bundle.catalog) }
        assertEquals(emptyList<PlanItem>(), program.plan.value)
        refresh { starter }
        assertEquals(starter, program.plan.value)
        refresh { starter }
        assertEquals(1, program.writes) // nothing to change the second time
        val changed = starter.map { it.copy(reps = 6) }
        refresh { changed }
        assertEquals(changed, program.plan.value)
        refresh { StarterPlan.parse("{\"items\":[{}]}", bundle.catalog) }
        assertEquals(changed, program.plan.value)

        val real = listOf(starter[0].copy(id = "from a physiotherapist"))
        program.replacePlan(real)
        refresh { starter }
        assertEquals(real, program.plan.value)
    }

    private class FakeProgram : ProgramRepository {
        override val plan = MutableStateFlow(emptyList<PlanItem>())
        var writes = 0
        override suspend fun replacePlan(items: List<PlanItem>) {
            writes++
            plan.value = items
        }
        override suspend fun delete(itemId: String) = error("not used")
    }

    private object NoSessions : SessionRepository {
        override fun sessions(from: LocalDate, to: LocalDate): Flow<List<SessionRecord>> = flowOf(emptyList())
        override fun session(id: String): Flow<SessionRecord?> = flowOf(null)
        override suspend fun start(startedAtMs: Long, date: LocalDate, bundleId: String, targets: List<SessionTarget>) =
            error("not used")
        override suspend fun addSet(sessionId: String, set: SetRecord) = error("not used")
        override suspend fun finish(sessionId: String, completed: Boolean, endedAtMs: Long) = error("not used")
        override suspend fun setFeeling(sessionId: String, feeling: Feeling?) = error("not used")
        override suspend fun delete(sessionId: String) = error("not used")
        override suspend fun closeUnfinished() = error("not used")
    }
}
