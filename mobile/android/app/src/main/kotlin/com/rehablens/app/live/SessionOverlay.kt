package com.rehablens.app.live

import com.rehablens.app.design.LiveColors
import com.rehablens.app.design.LiveType
import com.rehablens.app.design.overCamera
import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.rehablens.core.live.GuidePose
import com.rehablens.core.live.LandmarkName
import com.rehablens.core.live.LandmarkName.LEFT_ANKLE
import com.rehablens.core.live.LandmarkName.LEFT_ELBOW
import com.rehablens.core.live.LandmarkName.LEFT_HIP
import com.rehablens.core.live.LandmarkName.LEFT_KNEE
import com.rehablens.core.live.LandmarkName.LEFT_SHOULDER
import com.rehablens.core.live.LandmarkName.LEFT_WRIST
import com.rehablens.core.live.LandmarkName.NOSE
import com.rehablens.core.live.LandmarkName.RIGHT_ANKLE
import com.rehablens.core.live.LandmarkName.RIGHT_ELBOW
import com.rehablens.core.live.LandmarkName.RIGHT_HIP
import com.rehablens.core.live.LandmarkName.RIGHT_KNEE
import com.rehablens.core.live.LandmarkName.RIGHT_SHOULDER
import com.rehablens.core.live.LandmarkName.RIGHT_WRIST
import com.rehablens.core.live.OverlayFrame
import com.rehablens.core.live.Point
import com.rehablens.core.live.SmoothedPose
import com.rehablens.core.live.uprightToView
import kotlin.math.hypot
import kotlin.math.roundToInt

private val BONES = listOf(
    LEFT_SHOULDER to RIGHT_SHOULDER, LEFT_SHOULDER to LEFT_HIP, RIGHT_SHOULDER to RIGHT_HIP, LEFT_HIP to RIGHT_HIP,
    LEFT_SHOULDER to LEFT_ELBOW, LEFT_ELBOW to LEFT_WRIST, RIGHT_SHOULDER to RIGHT_ELBOW, RIGHT_ELBOW to RIGHT_WRIST,
    LEFT_HIP to LEFT_KNEE, LEFT_KNEE to LEFT_ANKLE, RIGHT_HIP to RIGHT_KNEE, RIGHT_KNEE to RIGHT_ANKLE,
)

/** Draws the "virtual physio". A 3D renderer can replace [SkeletonGuideFigure] behind this interface. */
interface GuideFigure {
    /** [toView] maps the points of [guide] to canvas pixels. */
    fun DrawScope.draw(guide: GuidePose, toView: (Point) -> Offset)
}

object SkeletonGuideFigure : GuideFigure {
    override fun DrawScope.draw(guide: GuidePose, toView: (Point) -> Offset) {
        val at = guide.points.mapValues { (_, p) -> toView(p) }
        // One path, so overlapping limbs don't add up to a brighter white.
        val limbs = Path()
        for ((a, b) in BONES) {
            val from = at[a] ?: continue
            val to = at[b] ?: continue
            limbs.moveTo(from.x, from.y)
            limbs.lineTo(to.x, to.y)
        }
        drawPath(
            limbs, LiveColors.ghost,
            style = Stroke(16.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round),
        )
        at[NOSE]?.let { drawCircle(LiveColors.ghost, headRadius(at::get) + 2.dp.toPx(), it) }
        val dashes = Stroke(
            1.5.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(3.dp.toPx(), 4.dp.toPx())),
        )
        for (joint in guide.moved) at[joint]?.let { drawCircle(Color.White, 11.dp.toPx(), it, style = dashes) }
        if (guide.path.isNotEmpty()) {
            val loop = Path()
            guide.path.map(toView).forEachIndexed { i, p -> if (i == 0) loop.moveTo(p.x, p.y) else loop.lineTo(p.x, p.y) }
            loop.close()
            drawPath(loop, Color.White, style = dashes)
        }
    }
}

/** Guide and patient skeleton in one canvas, the same size as the camera preview. */
@Composable
internal fun SessionOverlay(
    overlay: () -> OverlayFrame,
    guide: GuideFigure,
    mirrored: Boolean,
    modifier: Modifier = Modifier,
) {
    val text = rememberTextMeasurer()
    Canvas(modifier) {
        val o = overlay() // read while drawing, so a new pose redraws without recomposing
        val aspect = o.pose?.aspect ?: return@Canvas
        val toView = { p: Point ->
            val v = uprightToView(
                Point(p.x / aspect, p.y), aspect, size.width.toDouble(), size.height.toDouble(), mirrored,
            )
            Offset(v.x.toFloat(), v.y.toFloat())
        }
        o.guide?.let { with(guide) { draw(it, toView) } }
        o.pose?.let { drawPatient(it, o, text, toView) }
    }
}

private fun DrawScope.drawPatient(pose: SmoothedPose, o: OverlayFrame, text: TextMeasurer, toView: (Point) -> Offset) {
    val alpha = if (o.dimmed) 0.4f else 1f
    val at = LandmarkName.entries.mapNotNull { n -> pose[n]?.let { n to toView(it) } }.toMap()
    val line = LiveColors.skeleton.copy(alpha = alpha)
    val width = 4.dp.toPx()
    for ((a, b) in BONES) {
        drawLine(line, at[a] ?: continue, at[b] ?: continue, width, StrokeCap.Round)
    }
    val nose = at[NOSE]
    if (nose != null) {
        val r = headRadius(at::get)
        drawCircle(line, r, nose, style = Stroke(width))
        val left = at[LEFT_SHOULDER]
        val right = at[RIGHT_SHOULDER]
        if (left != null && right != null) {
            val neck = (left + right) / 2f
            val d = neck - nose
            val length = hypot(d.x, d.y)
            if (length > r) drawLine(line, nose + d * (r / length), neck, width, StrokeCap.Round)
        }
    }
    for ((name, p) in at) {
        if (name != NOSE && name != o.problemJoint) drawCircle(line, 6.dp.toPx(), p)
    }
    val problem = o.problemJoint?.let { at[it] } ?: return
    drawCircle(LiveColors.warn, 8.dp.toPx(), problem)
    drawCircle(LiveColors.warn, 18.dp.toPx(), problem, style = Stroke(2.dp.toPx()))
    val value = o.angle ?: return
    val label = text.measure(
        "${value.roundToInt()}°",
        LiveType.label.copy(fontSize = 15.sp, color = LiveColors.warn).overCamera(),
    )
    // Beside the ring, on the outer side of the body.
    val hips = listOfNotNull(at[LEFT_HIP], at[RIGHT_HIP])
    val outward = if (hips.isNotEmpty() && problem.x > hips.map { it.x }.average()) 1 else -1
    val gap = 30.dp.toPx()
    val x = if (outward > 0) problem.x + gap else problem.x - gap - label.size.width
    drawText(label, topLeft = Offset(x.coerceIn(0f, (size.width - label.size.width).coerceAtLeast(0f)), problem.y - label.size.height / 2f))
}

/** Sized from the trunk, so it suits any distance and both views. */
private fun DrawScope.headRadius(at: (LandmarkName) -> Offset?): Float {
    val trunk = listOf(LEFT_SHOULDER to LEFT_HIP, RIGHT_SHOULDER to RIGHT_HIP).mapNotNull { (s, h) ->
        val a = at(s)
        val b = at(h)
        if (a == null || b == null) null else hypot(a.x - b.x, a.y - b.y)
    }
    return if (trunk.isEmpty()) 18.dp.toPx() else (trunk.max() * 0.156f).coerceAtLeast(6.dp.toPx())
}
