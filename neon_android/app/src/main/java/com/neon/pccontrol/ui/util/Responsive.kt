package com.neon.pccontrol.ui.util

import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

/**
 * Medidas reales de la ventana. Se suministran desde un [BoxWithConstraints], de modo que
 * reflejan también multi-window / split-screen (donde [LocalConfiguration] sigue describiendo
 * la pantalla completa del dispositivo). Se usa [LocalConfiguration] sólo como respaldo, por
 * ejemplo en previews o cuando aún no hay proveedor en el árbol.
 */
data class ResponsiveMetrics(val width: Dp, val height: Dp)

val LocalResponsiveMetrics = compositionLocalOf<ResponsiveMetrics?> { null }

/**
 * Envuelve la app y publica el ancho/alto reales de la ventana a todos los composables hijos.
 * Colocarlo en la raíz garantiza que nav rail, bottom nav y todas las pantallas compartan la
 * misma decisión de tamaño y reaccionen al redimensionado.
 */
@Composable
fun ResponsiveContainer(content: @Composable () -> Unit) {
    BoxWithConstraints {
        CompositionLocalProvider(
            LocalResponsiveMetrics provides ResponsiveMetrics(maxWidth, maxHeight)
        ) {
            content()
        }
    }
}

@Composable
private fun currentMetrics(): ResponsiveMetrics = LocalResponsiveMetrics.current ?: run {
    val configuration = LocalConfiguration.current
    ResponsiveMetrics(configuration.screenWidthDp.dp, configuration.screenHeightDp.dp)
}

/** Ancho real de la ventana (no de la pantalla física). */
@Composable
fun windowWidthDp(): Dp = currentMetrics().width

/** Alto real de la ventana (no de la pantalla física). */
@Composable
fun windowHeightDp(): Dp = currentMetrics().height

/** Ventana estrecha: una columna de tarjetas. */
@Composable
fun isCompact(): Boolean = windowWidthDp() < 420.dp

/** Tablet / ventana ancha: navegación lateral y medidor grande. */
@Composable
fun isWide(): Boolean = windowWidthDp() >= 600.dp

/** Poco alto (horizontal, split-screen): medidor y espaciados reducidos. */
@Composable
fun isShortHeight(): Boolean = windowHeightDp() < 520.dp

/** Columnas para tarjetas: 1 (<420 dp), 2 (<760 dp), 3 (>=760 dp). */
@Composable
fun cardColumns(): Int = when {
    windowWidthDp() < 420.dp -> 1
    windowWidthDp() < 760.dp -> 2
    else -> 3
}

/** Tamaño del medidor circular según alto y anchura disponibles. */
@Composable
fun gaugeSize(): Dp = when {
    isShortHeight() -> 120.dp
    isWide() -> 180.dp
    else -> 156.dp
}

/** Padding horizontal de pantalla, más ajustado en ventanas compactas. */
@Composable
fun screenPadding(): Dp = if (isCompact()) 12.dp else 16.dp
