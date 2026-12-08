package com.neon.pccontrol.ui.components

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonSurfaceVariant

/** Gráfico en tiempo real: interpola valores nuevos antes de dibujarlos en Canvas. */
@Composable
fun Sparkline(
    values: List<Double>,
    modifier: Modifier = Modifier,
    color: Color = NeonBlue,
    height: Dp = 80.dp
) {
    val target = remember(values) {
        values.takeLast(48).map { it.toFloat().coerceIn(0f, 100f) }
    }
    val animated = rememberAnimatedFloats(target)

    Canvas(modifier = modifier.fillMaxWidth().height(height)) {
        val baseline = size.height - 1.dp.toPx()
        drawLine(
            color = NeonSurfaceVariant,
            start = Offset(0f, baseline),
            end = Offset(size.width, baseline),
            strokeWidth = 1.dp.toPx()
        )
        if (animated.isEmpty()) return@Canvas

        val count = animated.size
        val stepX = if (count > 1) size.width / (count - 1) else 0f
        val topPadding = 4.dp.toPx()
        val usableHeight = size.height - topPadding * 2f
        fun yFor(value: Float) = size.height - topPadding - (value / 100f) * usableHeight

        val points = animated.mapIndexed { index, value -> Offset(index * stepX, yFor(value)) }
        val linePath = Path().apply {
            moveTo(points.first().x, points.first().y)
            points.drop(1).forEach { lineTo(it.x, it.y) }
        }
        val areaPath = Path().apply {
            moveTo(points.first().x, points.first().y)
            points.drop(1).forEach { lineTo(it.x, it.y) }
            lineTo(points.last().x, size.height)
            lineTo(points.first().x, size.height)
            close()
        }

        drawPath(areaPath, color = color.copy(alpha = 0.12f))
        drawPath(
            linePath,
            color = color,
            style = Stroke(width = 2.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round)
        )
        val last = points.last()
        drawCircle(color = color.copy(alpha = 0.18f), radius = 9.dp.toPx(), center = last)
        drawCircle(color = color, radius = 4.dp.toPx(), center = last)
    }
}

@Composable
private fun rememberAnimatedFloats(target: List<Float>): List<Float> {
    val current = remember { mutableStateOf(target) }
    LaunchedEffect(target) {
        if (target.isEmpty()) {
            current.value = emptyList()
            return@LaunchedEffect
        }
        val start = if (current.value.size == target.size) current.value else target
        val animatable = Animatable(0f)
        animatable.animateTo(1f, animationSpec = tween(350)) {
            current.value = target.indices.map { index ->
                start[index] + (target[index] - start[index]) * value
            }
        }
    }
    return current.value
}
