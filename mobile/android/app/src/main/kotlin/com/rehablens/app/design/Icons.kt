package com.rehablens.app.design

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.addPathNodes
import androidx.compose.ui.unit.dp

/** The reference's line icons: a 20 by 20 grid with 1.6 wide lines. */
internal object Icons {
    val Today = line("Today", "M3 10a7 7 0 1 0 14 0a7 7 0 1 0 -14 0M10 6v4l3 2")
    val Exercises = line("Exercises", "M4 6h12M4 10h12M4 14h8")
    val Progress = line("Progress", "M3 15l4-5 3 3 6-8")
    val CareTeam = line("CareTeam", "M7 7a3 3 0 1 0 6 0a3 3 0 1 0 -6 0M4 17c1-4 11-4 12 0")
    val Back = line("Back", "M12 4l-6 6 6 6")

    private fun line(name: String, path: String) =
        ImageVector.Builder(name, 20.dp, 20.dp, 20f, 20f).addPath(
            addPathNodes(path), stroke = SolidColor(Color.Black), strokeLineWidth = 1.6f,
            strokeLineCap = StrokeCap.Round, strokeLineJoin = StrokeJoin.Round,
        ).build()
}
