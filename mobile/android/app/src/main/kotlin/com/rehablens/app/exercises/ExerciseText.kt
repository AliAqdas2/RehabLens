package com.rehablens.app.exercises

import androidx.compose.runtime.Composable
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import com.rehablens.app.R
import com.rehablens.core.program.PlanItem

// The catalog's terms in the patient's words.

@Composable
internal fun postureName(id: String): String = when (id) {
    "seated" -> stringResource(R.string.posture_seated)
    "supine" -> stringResource(R.string.posture_supine)
    "standing" -> stringResource(R.string.posture_standing)
    else -> id
}

@Composable
internal fun sideName(id: String): String =
    stringResource(if (id == "left") R.string.session_left else R.string.session_right)

/** "3 sets × 12 reps" */
@Composable
internal fun dose(item: PlanItem): String = stringResource(
    R.string.today_sets_reps,
    pluralStringResource(R.plurals.sets, item.sets, item.sets),
    pluralStringResource(R.plurals.reps, item.reps, item.reps),
)
