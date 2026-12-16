package com.rehablens.app.old

import android.Manifest
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.rehablens.app.R
import com.rehablens.app.bundle.installBundleFromAssets
import com.rehablens.app.live.LiveSessionActivity

/** Debug builds only: the first demo screen, kept for comparison until step 10 removes it. */
class OldCameraActivity : ComponentActivity() {
    private var pipeline: AnalysisPipeline? = null
    private var hasCamera by mutableStateOf(false)
    private var front by mutableStateOf(false)
    private var debug by mutableStateOf(false)
    private var info by mutableStateOf(false)
    private var error by mutableStateOf<String?>(null)

    private val askCamera = registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        hasCamera = granted
        if (granted) startPipeline()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        hasCamera = ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) ==
            android.content.pm.PackageManager.PERMISSION_GRANTED
        if (hasCamera) startPipeline()
        setContent {
            MaterialTheme(colorScheme = darkColorScheme()) {
                when {
                    error != null -> ErrorPane(error!!)
                    !hasCamera -> PermissionPane { askCamera.launch(Manifest.permission.CAMERA) }
                    pipeline != null -> {
                        LiveScreen(
                            pipeline = pipeline!!,
                            frontCamera = front,
                            debug = debug,
                            onFront = { front = it },
                            onDebug = { debug = it },
                            onInfo = { info = true },
                            onSession = { startActivity(Intent(this, LiveSessionActivity::class.java)) },
                        )
                        if (info) InfoDialog { info = false }
                    }
                }
            }
        }
    }

    private fun startPipeline() {
        try {
            val bundle = installBundleFromAssets(this)
            pipeline?.close()
            pipeline = AnalysisPipeline(this, bundle, experimentalTips = false).also { it.start() }
        } catch (e: Exception) {
            error = e.message ?: e.javaClass.simpleName
        }
    }

    override fun onDestroy() {
        pipeline?.close()
        super.onDestroy()
    }
}

@Composable
private fun PermissionPane(onGrant: () -> Unit) {
    Column(
        Modifier
            .fillMaxSize()
            .background(Color(0xFF0B1220))
            .padding(24.dp),
    ) {
        Text(stringResource(R.string.camera_permission), color = Color.White)
        Button(onClick = onGrant, modifier = Modifier.padding(top = 16.dp)) {
            Text(stringResource(R.string.grant_camera))
        }
    }
}

@Composable
private fun ErrorPane(message: String) {
    Column(
        Modifier
            .fillMaxSize()
            .background(Color(0xFF0B1220))
            .padding(24.dp),
    ) {
        Text(message, color = Color(0xFFFF8A80))
    }
}

@Composable
private fun InfoDialog(onClose: () -> Unit) {
    AlertDialog(
        onDismissRequest = onClose,
        confirmButton = { TextButton(onClick = onClose) { Text(stringResource(R.string.close)) } },
        title = { Text(stringResource(R.string.info_title)) },
        text = {
            Column {
                Text("Validated: not yet. This MVP is a development demo.")
                Text("Unvalidated, protocol-checked: counts matched the documented 4-rep protocol on train subjects; not human-verified.")
                Text("Experimental: did not pass that check. Each exercise shows its own label.")
                Text("Tested phone: not yet recorded (M5).")
                Text("Stand the phone upright in portrait. Angles hide when it leans more than 30°.")
                Text(stringResource(R.string.not_medical))
            }
        },
    )
}
