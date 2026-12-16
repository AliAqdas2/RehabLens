package com.rehablens.app

import android.app.Application
import com.rehablens.app.data.AppContainer

class RehabLensApp : Application() {
    val container by lazy { AppContainer(this) }
}
