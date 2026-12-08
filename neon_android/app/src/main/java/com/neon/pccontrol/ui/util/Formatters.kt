package com.neon.pccontrol.ui.util

import java.util.Locale

/** Los valores no disponibles se muestran siempre como N/D. */
fun fmt(value: Double?, digits: Int = 1, suffix: String = ""): String {
    if (value == null || value.isNaN() || value.isInfinite()) return "N/D"
    return String.format(Locale.US, "%.${digits}f", value) + suffix
}

fun fmtInt(value: Int?, suffix: String = ""): String =
    if (value == null) "N/D" else "$value$suffix"

fun fmtLong(value: Long?, suffix: String = ""): String =
    if (value == null) "N/D" else "$value$suffix"

fun formatUptime(seconds: Long?): String {
    if (seconds == null || seconds < 0) return "N/D"
    val days = seconds / 86_400
    val hours = (seconds % 86_400) / 3_600
    val minutes = (seconds % 3_600) / 60
    val secs = seconds % 60
    return when {
        days > 0 -> "$days d $hours h $minutes min"
        hours > 0 -> "$hours h $minutes min"
        minutes > 0 -> "$minutes min $secs s"
        else -> "$secs s"
    }
}
