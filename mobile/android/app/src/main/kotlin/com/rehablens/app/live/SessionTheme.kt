package com.rehablens.app.live

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shadow
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.LineHeightStyle
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp
import com.rehablens.app.R

internal object SessionColors {
    val bg = Color(0xFF0F1416)
    val panel = Color(0xFF111719)
    val panelBorder = Color(0xFF232C2F)
    val text = Color.White
    val textSecondary = Color(0xFFAEB6BB)
    val skeleton = Color(0xFF3FD0B8)

    /** Only ever means "fix this". */
    val warn = Color(0xFFF5A524)
    val zone = Color(0xFF1F6F63)
    val track = Color(0xFF2A3236)
    val ghost = Color.White.copy(alpha = 0.16f)
    val outline = Color.White.copy(alpha = 0.28f)
    val buttonFill = bg.copy(alpha = 0.7f)
}

private val Inter = FontFamily(
    Font(R.font.inter_medium, FontWeight.Medium),
    Font(R.font.inter_semibold, FontWeight.SemiBold),
    Font(R.font.inter_bold, FontWeight.Bold),
)

private fun style(size: Int, line: Int, weight: FontWeight, color: Color = SessionColors.text) = TextStyle(
    fontFamily = Inter,
    fontSize = size.sp,
    lineHeight = line.sp,
    fontWeight = weight,
    color = color,
    fontFeatureSettings = "tnum",
    // Exactly the design's line height, also for a single line.
    lineHeightStyle = LineHeightStyle(LineHeightStyle.Alignment.Center, LineHeightStyle.Trim.None),
)

internal object SessionType {
    val reps = style(80, 80, FontWeight.Bold).copy(letterSpacing = (-0.02).em)
    val countdown = style(120, 120, FontWeight.Bold).copy(letterSpacing = (-0.02).em)
    val heading = style(28, 34, FontWeight.Bold)
    val cue = style(18, 24, FontWeight.SemiBold)
    val title = style(16, 22, FontWeight.SemiBold)
    val button = style(15, 20, FontWeight.SemiBold)
    val label = style(13, 18, FontWeight.Medium, SessionColors.textSecondary)
    val readout = style(13, 18, FontWeight.SemiBold)
}

/** Keeps text readable over a bright camera picture. */
internal fun TextStyle.overCamera() =
    copy(shadow = Shadow(Color.Black.copy(alpha = 0.6f), blurRadius = 12f))

@Composable
internal fun SessionTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = SessionColors.skeleton,
            onPrimary = SessionColors.bg,
            background = SessionColors.bg,
            surface = SessionColors.panel,
            surfaceContainerLow = SessionColors.panel,
            surfaceContainerHigh = SessionColors.panel,
            onSurface = SessionColors.text,
            onSurfaceVariant = SessionColors.textSecondary,
        ),
        content = content,
    )
}
