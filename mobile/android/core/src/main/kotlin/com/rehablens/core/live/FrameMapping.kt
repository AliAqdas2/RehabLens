package com.rehablens.core.live

import kotlin.math.max

data class Point(val x: Double, val y: Double)

/** Rotate a normalized point from the camera frame's orientation to upright. */
fun toUpright(p: Point, rotation: Int): Point = when (rotation) {
    0 -> p
    90 -> Point(1 - p.y, p.x)
    180 -> Point(1 - p.x, 1 - p.y)
    270 -> Point(p.y, 1 - p.x)
    else -> error("Unsupported rotation $rotation")
}

/**
 * Upright normalized point to view pixels, with the same centred aspect-fill crop as the preview.
 * [mirrored] flips horizontally, as the preview does for the front camera.
 */
fun uprightToView(p: Point, uprightAspect: Double, viewW: Double, viewH: Double, mirrored: Boolean): Point {
    val scale = max(viewW / uprightAspect, viewH) // pixels per upright frame height
    val shownW = uprightAspect * scale
    val x = if (mirrored) 1 - p.x else p.x
    return Point(x * shownW - (shownW - viewW) / 2, p.y * scale - (scale - viewH) / 2)
}

/** Camera-frame landmark to view pixels: rotation, aspect-fill crop, then mirroring. */
fun frameToView(p: Point, frame: FrameSize, viewW: Double, viewH: Double, mirrored: Boolean): Point =
    uprightToView(
        toUpright(p, frame.rotation),
        frame.uprightW.toDouble() / frame.uprightH,
        viewW,
        viewH,
        mirrored,
    )
