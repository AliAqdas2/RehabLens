package com.rehablens.app

import android.Manifest
import android.app.Application
import android.content.pm.PackageManager
import androidx.test.core.app.ApplicationProvider
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [35], application = Application::class)
class OfflineTest {
    /** Libraries can add permissions to the merged manifest without anyone noticing. */
    @Test
    fun theAppCannotUseTheInternet() {
        val app = ApplicationProvider.getApplicationContext<Application>()
        val permissions = app.packageManager
            .getPackageInfo(app.packageName, PackageManager.GET_PERMISSIONS).requestedPermissions.orEmpty()
        assertTrue(Manifest.permission.CAMERA in permissions)
        assertFalse(Manifest.permission.INTERNET in permissions)
    }
}
