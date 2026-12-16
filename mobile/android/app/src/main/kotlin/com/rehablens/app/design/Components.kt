package com.rehablens.app.design

import androidx.annotation.StringRes
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.rehablens.app.R
import java.time.DayOfWeek
import java.time.format.TextStyle as DayStyle
import java.util.Locale

private val ButtonShape = RoundedCornerShape(10.dp)

/** The one main action of a screen. */
@Composable
fun PrimaryButton(label: String, onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true) =
    WideButton(label, onClick, modifier, enabled, RehabTheme.colors.accent, RehabTheme.colors.onAccent, null)

@Composable
fun SecondaryButton(label: String, onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true) =
    WideButton(
        label, onClick, modifier, enabled, Color.Transparent, RehabTheme.colors.text,
        BorderStroke(1.dp, RehabTheme.colors.outline),
    )

@Composable
private fun WideButton(
    label: String, onClick: () -> Unit, modifier: Modifier, enabled: Boolean,
    fill: Color, text: Color, border: BorderStroke?,
) {
    TextButton(
        onClick = onClick,
        enabled = enabled,
        shape = ButtonShape,
        border = border,
        colors = ButtonDefaults.textButtonColors(
            containerColor = fill, disabledContainerColor = fill.copy(alpha = fill.alpha * 0.4f),
        ),
        modifier = modifier.fillMaxWidth().heightIn(min = if (RehabTheme.colors.live) 48.dp else 52.dp),
    ) {
        Text(
            label, textAlign = TextAlign.Center,
            style = RehabTheme.type.button.copy(color = if (enabled) text else text.copy(alpha = 0.6f)),
        )
    }
}

/** A thin line. Rows and sections are separated by these, not by cards. */
@Composable
fun Divider(modifier: Modifier = Modifier) =
    Box(modifier.fillMaxWidth().height(1.dp).background(RehabTheme.colors.divider))

@Composable
fun ScreenTitle(text: String) =
    Text(text, style = RehabTheme.type.screenTitle, modifier = Modifier.padding(vertical = 4.dp).semantics { heading() })

/** A short heading with its content, and optionally a remark on the right. */
@Composable
fun Section(title: String, aside: String? = null, content: @Composable ColumnScope.() -> Unit) {
    Column(Modifier.padding(top = 28.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(title, style = RehabTheme.type.label)
            aside?.let { Text(it, style = RehabTheme.type.secondary) }
        }
        content()
    }
}

/** Instead of a screen that needs the model bundle or the database and can't open them. */
@Composable
fun FilesError(modifier: Modifier = Modifier) {
    Column(modifier.fillMaxSize().padding(horizontal = 24.dp, vertical = 16.dp)) {
        ScreenTitle(stringResource(R.string.files_error))
        Text(stringResource(R.string.files_error_text), style = RehabTheme.type.body)
    }
}

/** A line of a list, with its divider on top. */
@Composable
fun ListRow(
    title: String,
    modifier: Modifier = Modifier,
    subtitle: String? = null,
    onClick: (() -> Unit)? = null,
    trailing: @Composable RowScope.() -> Unit = {},
) {
    Column(modifier.fillMaxWidth()) {
        Divider()
        Row(
            Modifier
                .fillMaxWidth()
                .then(if (onClick != null) Modifier.clickable(role = Role.Button, onClick = onClick) else Modifier)
                .heightIn(min = 48.dp)
                .padding(vertical = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            Column(Modifier.weight(1f)) {
                Text(title, style = RehabTheme.type.rowTitle)
                subtitle?.let { Text(it, style = RehabTheme.type.secondary) }
            }
            trailing()
        }
    }
}

/** The way back from a screen without tabs. */
@Composable
fun BackButton(onClick: () -> Unit, modifier: Modifier = Modifier) {
    val label = stringResource(R.string.back)
    Box(
        modifier.size(48.dp).clip(CircleShape)
            .clickable(role = Role.Button, onClick = onClick).semantics { contentDescription = label },
        contentAlignment = Alignment.Center,
    ) { Icon(Icons.Back, contentDescription = null, tint = RehabTheme.colors.text, modifier = Modifier.size(24.dp)) }
}

/** Pick one of a few short answers. Nothing is picked while [selected] is null. */
@Composable
fun Segmented(options: List<String>, selected: Int?, onSelect: (Int) -> Unit, modifier: Modifier = Modifier) {
    val c = RehabTheme.colors
    val largeText = LocalDensity.current.fontScale > 1.1f
    Row(
        modifier.fillMaxWidth().clip(ButtonShape).border(1.dp, c.outline, ButtonShape).selectableGroup(),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        options.forEachIndexed { i, label ->
            val on = i == selected
            if (i > 0) Box(Modifier.size(1.dp, 48.dp).background(c.outline))
            Box(
                Modifier
                    .weight(if (largeText) label.length + 4f else 1f) // longer words need more room then
                    .heightIn(min = 48.dp)
                    .background(if (on) c.text else Color.Transparent)
                    .selectable(on, role = Role.RadioButton) { onSelect(i) },
                contentAlignment = Alignment.Center,
            ) {
                Text(
                    label, textAlign = TextAlign.Center, maxLines = 1, softWrap = false,
                    style = RehabTheme.type.body.copy(
                        fontWeight = FontWeight.Medium, color = if (on) c.background else c.text,
                    ),
                )
            }
        }
    }
}

enum class Tab(@StringRes val label: Int, internal val icon: ImageVector) {
    TODAY(R.string.tab_today, Icons.Today),
    EXERCISES(R.string.tab_exercises, Icons.Exercises),
    PROGRESS(R.string.tab_progress, Icons.Progress),
    CARE_TEAM(R.string.tab_care_team, Icons.CareTeam),
}

@Composable
fun BottomTabs(selected: Tab, onSelect: (Tab) -> Unit, modifier: Modifier = Modifier) {
    val c = RehabTheme.colors
    Column(modifier.fillMaxWidth().background(c.background)) {
        Divider()
        Row(Modifier.navigationBarsPadding().padding(horizontal = 8.dp).selectableGroup()) {
            for (tab in Tab.entries) {
                val on = tab == selected
                val color = if (on) c.accentText else c.textSecondary
                Column(
                    Modifier
                        .weight(1f)
                        .heightIn(min = 60.dp)
                        .selectable(on, role = Role.Tab) { onSelect(tab) }
                        .padding(top = 10.dp, bottom = 8.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(4.dp),
                ) {
                    Icon(tab.icon, contentDescription = null, tint = color, modifier = Modifier.size(20.dp))
                    Text(
                        stringResource(tab.label), maxLines = 1,
                        style = RehabTheme.type.tab.copy(
                            color = color, fontWeight = if (on) FontWeight.SemiBold else FontWeight.Medium,
                        ),
                    )
                }
            }
        }
    }
}

/** A big number with what it means below, for example "84 of 86" and "Reps counted". */
@Composable
fun Stat(value: String, caption: String, modifier: Modifier = Modifier, suffix: String? = null) {
    val small = RehabTheme.type.secondary
    Column(modifier.semantics(mergeDescendants = true) {}) {
        Text(
            buildAnnotatedString {
                append(value)
                if (suffix != null) withStyle(
                    SpanStyle(color = small.color, fontSize = 16.sp, fontWeight = FontWeight.Medium),
                ) { append(" $suffix") }
            },
            style = RehabTheme.type.stat,
        )
        Text(caption, style = small)
    }
}

enum class DayMark(@StringRes internal val label: Int) {
    DONE(R.string.day_done), TODAY(R.string.day_today), PLANNED(R.string.day_planned), REST(R.string.day_rest)
}

/** One mark per day of the week, in the given order. */
@Composable
fun WeekDots(days: List<Pair<DayOfWeek, DayMark>>, modifier: Modifier = Modifier) {
    val c = RehabTheme.colors
    Row(modifier.fillMaxWidth().padding(horizontal = 4.dp), horizontalArrangement = Arrangement.SpaceBetween) {
        for ((day, mark) in days) {
            val spoken = day.getDisplayName(DayStyle.FULL, Locale.getDefault()) + ", " + stringResource(mark.label)
            Column(
                Modifier.widthIn(min = 28.dp).clearAndSetSemantics { contentDescription = spoken },
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Text(day.getDisplayName(DayStyle.NARROW, Locale.getDefault()), style = RehabTheme.type.secondary)
                Box(
                    when (mark) {
                        DayMark.DONE -> Modifier.size(28.dp).background(c.accent, CircleShape)
                        DayMark.TODAY -> Modifier.size(28.dp).border(2.dp, c.accentText, CircleShape)
                        DayMark.PLANNED -> Modifier.size(28.dp).border(1.5.dp, c.outline, CircleShape)
                        DayMark.REST -> Modifier.padding(12.dp).size(4.dp).background(c.outline, CircleShape)
                    },
                    contentAlignment = Alignment.Center,
                ) {
                    if (mark == DayMark.DONE) Canvas(Modifier.size(14.dp)) {
                        val u = size.width / 14
                        val turn = Offset(5.5f * u, 10f * u)
                        drawLine(c.onAccent, Offset(3f * u, 7.5f * u), turn, 2f * u, StrokeCap.Round)
                        drawLine(c.onAccent, turn, Offset(11f * u, 4f * u), 2f * u, StrokeCap.Round)
                    }
                }
            }
        }
    }
}

/** A question or a notice. Without [dismiss] it has one button and can't be closed any other way. */
@Composable
fun AppDialog(
    title: String,
    text: String,
    confirm: String,
    onConfirm: () -> Unit,
    dismiss: String? = null,
    onDismiss: () -> Unit = {},
) {
    val button = RehabTheme.type.button.copy(color = RehabTheme.colors.accentText)
    AlertDialog(
        onDismissRequest = onDismiss,
        confirmButton = { TextButton(onClick = onConfirm) { Text(confirm, style = button) } },
        dismissButton = dismiss?.let { { TextButton(onClick = onDismiss) { Text(it, style = button) } } },
        title = { Text(title, style = RehabTheme.type.cue) },
        text = { Text(text, style = RehabTheme.type.body.copy(color = RehabTheme.colors.textSecondary)) },
        shape = RoundedCornerShape(14.dp),
    )
}
