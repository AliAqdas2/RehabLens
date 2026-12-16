package com.rehablens.app.data

import android.content.Context
import androidx.room.Room
import com.rehablens.app.data.db.RehabDatabase
import com.rehablens.core.bundle.CatalogEntry
import com.rehablens.core.bundle.parseCatalog
import com.rehablens.core.program.ProfileRepository
import com.rehablens.core.program.ProgramRepository
import com.rehablens.core.program.SessionRepository

/**
 * The app's shared objects. Creating them is cheap: the database file is opened by the first query and the
 * catalog is read by the first write, both off the main thread.
 */
class AppContainer(context: Context) {
    private val app = context.applicationContext
    private val db by lazy { Room.databaseBuilder(app, RehabDatabase::class.java, RehabDatabase.FILE_NAME).build() }
    private val catalog: Map<String, CatalogEntry> by lazy {
        parseCatalog(app.assets.open("final_mp_v1/catalog_v1.json").bufferedReader().use { it.readText() })
    }

    val profile: ProfileRepository by lazy { RoomProfileRepository(db) }
    val program: ProgramRepository by lazy { RoomProgramRepository(db, { catalog }) }
    val sessions: SessionRepository by lazy { RoomSessionRepository(db, { catalog }) }
}
