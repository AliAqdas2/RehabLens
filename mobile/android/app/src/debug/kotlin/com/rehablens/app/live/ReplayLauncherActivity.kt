package com.rehablens.app.live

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
            SessionTheme {
                Column(
                    Modifier.fillMaxSize().background(SessionColors.bg).safeDrawingPadding()
                        .verticalScroll(rememberScrollState()).padding(24.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    Text("Replay", style = SessionType.heading)
                    Text(
                        "Synthetic recordings. Recognition is scripted here: the trained recognizer is not used.",
                        style = SessionType.label,
                    )
                    for (name in recordings) FilledButton(name.removeSuffix(".json"), { open(name) })
                }
            }
        }
    }

    private fun open(recording: String) = startActivity(
        Intent(this, LiveSessionActivity::class.java).putExtra(LiveSessionActivity.EXTRA_RECORDING, recording),
    )
}
