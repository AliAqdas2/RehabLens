package com.rehablens.app.data

import android.content.Context
import android.util.Log
import androidx.room.Room
import com.rehablens.app.bundle.installBundleFromAssets
import com.rehablens.app.data.db.RehabDatabase
import com.rehablens.core.bundle.CatalogEntry
import com.rehablens.core.bundle.MvpBundle
import com.rehablens.core.bundle.parseCatalog
import com.rehablens.core.program.PlanItem
import com.rehablens.core.program.ProfileRepository
import com.rehablens.core.program.ProgramRepository
import com.rehablens.core.program.SessionRepository
import com.rehablens.core.program.StarterPlan
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

/**
 * The app's shared objects. Creating them is cheap: the database file is opened by the first query and the
 * catalog is read by the first write, both off the main thread.
 */
class AppContainer(context: Context) {
    private val app = context.applicationContext
    private val db by lazy { Room.databaseBuilder(app, RehabDatabase::class.java, RehabDatabase.FILE_NAME).build() }
    private val catalog: Map<String, CatalogEntry> by lazy { parseCatalog(asset("final_mp_v1/catalog_v1.json")) }

    val profile: ProfileRepository by lazy { RoomProfileRepository(db) }
    val program: ProgramRepository by lazy { RoomProgramRepository(db, { catalog }) }
    val sessions: SessionRepository by lazy { RoomSessionRepository(db, { catalog }) }

    private val bundleLock = Mutex()
    private var bundle: MvpBundle? = null

    /** The model bundle, loaded once and off the main thread. Throws if it is damaged. */
    suspend fun bundle(): MvpBundle = withContext(Dispatchers.IO) {
        bundleLock.withLock { bundle ?: installBundleFromAssets(app).also { bundle = it } }
    }

    /** Bring the stored plan up to date with the starter plan in this build. */
    suspend fun refreshStarterPlan() = withContext(Dispatchers.IO) {
        refreshStarterPlan(program) { StarterPlan.parse(asset("starter_plan.json"), catalog) }
    }

    private fun asset(name: String) = app.assets.open(name).bufferedReader().use { it.readText() }
}

/** Leaves any other plan alone. If the file can't be read, what is stored stays as it is. */
internal suspend fun refreshStarterPlan(program: ProgramRepository, read: () -> List<PlanItem>) {
    val current = program.plan.first()
    if (!current.all(StarterPlan::owns)) return
    val wanted = try {
        read()
    } catch (e: IllegalArgumentException) { // also what the JSON parser throws
        Log.e("AppContainer", "The starter plan can't be used", e)
        return
    }
    if (wanted != current) program.replacePlan(wanted)
}
