package com.rehablens.app.design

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

private val Inter = FontFamily(
    Font(R.font.inter_regular, FontWeight.Normal),
    Font(R.font.inter_medium, FontWeight.Medium),
    Font(R.font.inter_semibold, FontWeight.SemiBold),
    Font(R.font.inter_bold, FontWeight.Bold),
)

/** The app's text styles, already in the right colour for [p]. Numbers keep a fixed width. */
class TypeStyles internal constructor(p: Palette) {
    private val quiet = if (p.live) FontWeight.Medium else FontWeight.Normal // thin text gets lost over a camera

    val screenTitle = style(28, 34, FontWeight.Bold, p.text).copy(letterSpacing = (-0.01).em)
    val rowTitle = style(16, 22, FontWeight.SemiBold, p.text)
    val body = style(14, 20, quiet, p.text)
    val secondary = style(13, 18, quiet, p.textSecondary)
    val label = style(13, 18, FontWeight.SemiBold, p.text)
    val button = style(if (p.live) 15 else 16, 20, FontWeight.SemiBold, p.text)
    val tab = style(11, 14, FontWeight.Medium, p.textSecondary)
    val stat = style(36, 40, FontWeight.Bold, p.text)
    val statLarge = style(44, 48, FontWeight.Bold, p.text)

    // Live session
    val cue = style(18, 24, FontWeight.SemiBold, p.text)
    val reps = style(80, 80, FontWeight.Bold, p.text).copy(letterSpacing = (-0.02).em)
    val countdown = style(120, 120, FontWeight.Bold, p.text).copy(letterSpacing = (-0.02).em)

    private fun style(size: Int, line: Int, weight: FontWeight, color: Color) = TextStyle(
        fontFamily = Inter,
        fontSize = size.sp,
        lineHeight = line.sp,
        fontWeight = weight,
        color = color,
        fontFeatureSettings = "tnum",
        // Exactly the design's line height, also for a single line.
        lineHeightStyle = LineHeightStyle(LineHeightStyle.Alignment.Center, LineHeightStyle.Trim.None),
    )
}

val LightType = TypeStyles(LightPalette)
val LiveType = TypeStyles(LivePalette)

/** Keeps text readable over a bright camera picture. */
internal fun TextStyle.overCamera() =
    copy(shadow = Shadow(Color.Black.copy(alpha = 0.6f), blurRadius = 12f))
