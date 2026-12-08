package com.neon.pccontrol.ui.theme

import androidx.compose.material3.ColorScheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

@Composable
private fun neonColorScheme(): ColorScheme = darkColorScheme(
    primary = NeonBlue,
    onPrimary = NeonBackground,
    primaryContainer = NeonBlue.copy(alpha = 0.18f),
    onPrimaryContainer = NeonText,
    secondary = NeonRed,
    onSecondary = NeonBackground,
    error = NeonRed,
    onError = Color.White,
    background = NeonBackground,
    onBackground = NeonText,
    surface = NeonSurface,
    onSurface = NeonText,
    surfaceVariant = NeonSurfaceVariant,
    onSurfaceVariant = NeonTextMuted,
    outline = NeonBorder,
    inverseSurface = NeonText,
    inverseOnSurface = NeonBackground
)

@Composable
fun NeonPcControlTheme(content: @Composable () -> Unit) {
    // La identidad visual neón siempre es oscura, independientemente del sistema.
    MaterialTheme(
        colorScheme = neonColorScheme(),
        typography = Typography,
        content = content
    )
}
