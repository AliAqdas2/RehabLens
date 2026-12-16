package com.rehablens.app.design

import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.LocalTextStyle
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

/** Colours shared by every screen. Values come from the reference artboards in plans/New_UI. */
@Immutable
class Palette(
    val live: Boolean,
    val background: Color,
    val text: Color,
    val textSecondary: Color,
    val divider: Color,
    val outline: Color,
    /** Fill of the primary button. */
    val accent: Color,
    val onAccent: Color,
    /** Text buttons, the active tab and other accents drawn on [background]. */
    val accentText: Color,
    /** Only ever means "look at this". */
    val attention: Color,
)

/** Today, Exercises, Progress, Care team and Summary. */
val LightPalette = Palette(
    live = false,
    background = Color(0xFFF4F2EE),
    text = Color(0xFF16181A),
    textSecondary = Color(0xFF5B6168),
    divider = Color(0xFFDAD6CE),
    outline = Color(0xFFC9C4BA),
    accent = Color(0xFF0B6E5F),
    onAccent = Color.White,
    accentText = Color(0xFF0B6E5F),
    attention = Color(0xFF8A4F00),
)

/** What only the live session draws, also from inside a canvas. */
internal object LiveColors {
    val bg = Color(0xFF0F1416)
    val panel = Color(0xFF111719)
    val panelBorder = Color(0xFF232C2F)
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

/** The live session, which sits on a camera picture. */
val LivePalette = Palette(
    live = true,
    background = LiveColors.bg,
    text = Color.White,
    textSecondary = LiveColors.textSecondary,
    divider = LiveColors.panelBorder,
    outline = LiveColors.outline,
    accent = LiveColors.zone,
    onAccent = Color.White,
    accentText = LiveColors.skeleton,
    attention = LiveColors.warn,
)

private val LocalPalette = staticCompositionLocalOf { LightPalette }

object RehabTheme {
    val colors: Palette
        @Composable get() = LocalPalette.current
    val type: TypeStyles
        @Composable get() = if (colors.live) LiveType else LightType
}

/** Wrap every screen in this. [live] is for the camera session only. */
@Composable
fun RehabTheme(live: Boolean = false, content: @Composable () -> Unit) {
    val p = if (live) LivePalette else LightPalette
    val surface = if (live) LiveColors.panel else p.background
    // Material draws the dialogs, sheets, switches and text fields. Give it our colours.
    val base = if (live) darkColorScheme() else lightColorScheme()
    val scheme = base.copy(
        primary = p.accentText,
        onPrimary = if (live) p.background else p.onAccent,
        background = p.background,
        onBackground = p.text,
        surface = surface,
        surfaceContainerLow = surface,
        surfaceContainer = surface,
        surfaceContainerHigh = surface,
        surfaceContainerHighest = if (live) LiveColors.track else p.divider,
        onSurface = p.text,
        onSurfaceVariant = p.textSecondary,
        outline = if (live) p.textSecondary else p.outline,
    )
    MaterialTheme(colorScheme = scheme) {
        CompositionLocalProvider(
            LocalPalette provides p,
            LocalContentColor provides p.text,
            LocalTextStyle provides (if (live) LiveType else LightType).body,
            content = content,
        )
    }
}
