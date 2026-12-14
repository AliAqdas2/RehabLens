package com.rehablens.app.sensors

import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import kotlin.math.acos
import kotlin.math.min
import kotlin.math.sqrt

/** Max tilt from upright portrait before angles are hidden (owner decision, 2026-12-14). */
const val TILT_LIMIT_DEG: Double = 30.0

/**
 * Degrees from upright portrait: angle between gravity and the device Y axis (long edge).
 * 0 = phone standing upright, screen vertical; any lean (forward, back or sideways) increases it.
 */
class TiltMonitor(
    private val sensorManager: SensorManager,
    private val thresholdDeg: Double = TILT_LIMIT_DEG,
    private val onUpdate: (deg: Double, over: Boolean) -> Unit,
) : SensorEventListener {
    private val gravity = sensorManager.getDefaultSensor(Sensor.TYPE_GRAVITY)
        ?: sensorManager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)

    fun start() {
        gravity?.let { sensorManager.registerListener(this, it, SensorManager.SENSOR_DELAY_GAME) }
    }

    fun stop() {
        sensorManager.unregisterListener(this)
    }

    override fun onSensorChanged(event: SensorEvent) {
        val x = event.values[0].toDouble()
        val y = event.values[1].toDouble()
        val z = event.values[2].toDouble()
        val n = sqrt(x * x + y * y + z * z)
        if (n < 1e-6) return
        val aligned = (y / n).coerceIn(-1.0, 1.0)
        // Upright portrait: gravity reads +Y. Upside down counts as fully tilted.
        val deg = Math.toDegrees(acos(min(1.0, aligned)))
        onUpdate(deg, deg > thresholdDeg)
    }

    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) = Unit
}
