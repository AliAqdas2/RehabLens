package com.rehablens.app.live

import com.rehablens.app.design.LiveColors
import com.rehablens.app.design.LiveType
import com.rehablens.app.design.PrimaryButton
import com.rehablens.app.design.RehabTheme
import com.rehablens.app.design.SecondaryButton
import com.rehablens.app.old.OldCameraActivity
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/** Debug builds only: run the live session on a synthetic recording, with scripted recognition. */
class ReplayLauncherActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val recordings = assets.list("").orEmpty().filter { it.endsWith(".json") }.sorted()
        setContent {
            RehabTheme(live = true) {
                Column(
                    Modifier.fillMaxSize().background(LiveColors.bg).safeDrawingPadding()
                        .verticalScroll(rememberScrollState()).padding(24.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Text("Replay", style = LiveType.screenTitle)
                    Text(
                        "Synthetic recordings. Recognition is scripted here: the trained recognizer is not used.",
                        style = LiveType.secondary,
                    )
                    for (name in recordings) PrimaryButton(name.removeSuffix(".json"), { open(name) })
                    SecondaryButton("Old camera screen", {
                        startActivity(Intent(this@ReplayLauncherActivity, OldCameraActivity::class.java))
                    })
                }
            }
        }
    }

    private fun open(recording: String) = startActivity(
        Intent(this, LiveSessionActivity::class.java).putExtra(LiveSessionActivity.EXTRA_RECORDING, recording),
    )
}
