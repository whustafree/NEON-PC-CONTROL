package com.neon.pccontrol.ui.theme

import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.graphics.Color

/**
 * Colores activos de la interfaz. Se mantienen como estados para que cualquier
 * composable que lea [NeonBlue], [NeonBackground], etc. se recompose al cambiar
 * de paleta desde Ajustes.
 */
object NeonPalette {
    val blue = mutableStateOf(Color(0xFF00E5FF))
    val red = mutableStateOf(Color(0xFFFF1744))
    val pink = mutableStateOf(Color(0xFFFF2D95))
    val green = mutableStateOf(Color(0xFF39FF14))
    val amber = mutableStateOf(Color(0xFFFFE800))
    val background = mutableStateOf(Color(0xFF070B12))
    val surface = mutableStateOf(Color(0xFF0E1624))
    val surfaceVariant = mutableStateOf(Color(0xFF162134))
    val text = mutableStateOf(Color(0xFFE6F1F5))
    val textMuted = mutableStateOf(Color(0xFF8FA3B0))
    val border = mutableStateOf(Color(0x3300E5FF))
    val gaugeOff = mutableStateOf(Color(0xFF1B2A3A))

    /** Aplica una de las tres paletas disponibles: 0 = HUD, 1 = rojo, 2 = matrix. */
    fun apply(index: Int) {
        when (index.coerceIn(0, 2)) {
            0 -> {
                blue.value = Color(0xFF00E5FF)
                red.value = Color(0xFFFF1744)
                pink.value = Color(0xFFFF2D95)
                green.value = Color(0xFF39FF14)
                amber.value = Color(0xFFFFE800)
                background.value = Color(0xFF070B12)
                surface.value = Color(0xFF0E1624)
                surfaceVariant.value = Color(0xFF162134)
                text.value = Color(0xFFE6F1F5)
                textMuted.value = Color(0xFF8FA3B0)
                border.value = Color(0x3300E5FF)
                gaugeOff.value = Color(0xFF1B2A3A)
            }
            1 -> {
                blue.value = Color(0xFFFF1744)
                red.value = Color(0xFFFF1744)
                pink.value = Color(0xFFFF2D95)
                green.value = Color(0xFF00E676)
                amber.value = Color(0xFFFFB300)
                background.value = Color(0xFF0A0508)
                surface.value = Color(0xFF1A0A10)
                surfaceVariant.value = Color(0xFF2A1018)
                text.value = Color(0xFFFFF0F3)
                textMuted.value = Color(0xFFB8949E)
                border.value = Color(0x33FF1744)
                gaugeOff.value = Color(0xFF2C121A)
            }
            2 -> {
                blue.value = Color(0xFF39FF14)
                red.value = Color(0xFFFF1744)
                pink.value = Color(0xFF00E676)
                green.value = Color(0xFF39FF14)
                amber.value = Color(0xFFE8FF00)
                background.value = Color(0xFF040A06)
                surface.value = Color(0xFF08170D)
                surfaceVariant.value = Color(0xFF0E2415)
                text.value = Color(0xFFE6FFEE)
                textMuted.value = Color(0xFF8FB79E)
                border.value = Color(0x3339FF14)
                gaugeOff.value = Color(0xFF12281A)
            }
        }
    }
}

// Se preservan los nombres públicos existentes: leerlos desde un composable
// registra la lectura del estado y provoca la recomposición al cambiar de tema.
val NeonBlue: Color get() = NeonPalette.blue.value
val NeonRed: Color get() = NeonPalette.red.value
val NeonPink: Color get() = NeonPalette.pink.value
val NeonGreen: Color get() = NeonPalette.green.value
val NeonAmber: Color get() = NeonPalette.amber.value
val NeonBackground: Color get() = NeonPalette.background.value
val NeonSurface: Color get() = NeonPalette.surface.value
val NeonSurfaceVariant: Color get() = NeonPalette.surfaceVariant.value
val NeonText: Color get() = NeonPalette.text.value
val NeonTextMuted: Color get() = NeonPalette.textMuted.value
val NeonBorder: Color get() = NeonPalette.border.value
val NeonGaugeOff: Color get() = NeonPalette.gaugeOff.value
