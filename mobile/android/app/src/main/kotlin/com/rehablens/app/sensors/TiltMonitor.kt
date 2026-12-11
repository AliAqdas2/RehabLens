package com.rehablens.app.sensors

import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import kotlin.math.acos
import kotlin.math.min
import kotlin.math.sqrt

/** Degrees from level-upright using the gravity vector vs the device Y axis. */
class TiltMonitor(
    private val sensorManager: SensorManager,
    private val thresholdDeg: Double = 10.0,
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
        val deg = Math.toDegrees(acos(min(1.0, kotlin.math.abs(aligned))))
        onUpdate(deg, deg > thresholdDeg)
    }

    override fun onAccuracyChanged(sensor: Sensor?, accuracy: Int) = Unit
}
