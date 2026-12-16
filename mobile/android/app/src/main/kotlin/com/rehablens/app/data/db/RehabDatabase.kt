package com.rehablens.app.data.db

import androidx.room.Database
import androidx.room.RoomDatabase

/**
 * Everything the app remembers, on this phone only. When a table changes, raise the version, add a
 * migration and commit the new file in app/schemas. Never drop the old data instead.
 */
@Database(
    entities = [
        ProfileEntity::class,
        PlanItemEntity::class,
        SessionEntity::class,
        SessionTargetEntity::class,
        ExerciseSetEntity::class,
        RepEntity::class,
        SetCueEntity::class,
    ],
    version = 1,
)
abstract class RehabDatabase : RoomDatabase() {
    abstract fun profiles(): ProfileDao
    abstract fun plans(): PlanDao
    abstract fun sessions(): SessionDao

    companion object {
        const val FILE_NAME = "rehablens.db"
    }
}
