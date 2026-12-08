package com.neon.pccontrol.ui.components

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.size
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.neon.pccontrol.ui.theme.NeonAmber
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonGaugeOff
import com.neon.pccontrol.ui.theme.NeonPink
import com.neon.pccontrol.ui.theme.NeonText
import com.neon.pccontrol.ui.theme.NeonTextMuted
import com.neon.pccontrol.ui.util.fmt

/**
 * Medidor circular segmentado estilo HUD: 40 segmentos, anillo interior rosa
 * y valor central. Admite N/D cuando el dato no está disponible.
 * El grosor del trazo y el tamaño de los textos escalan con [size] para no
 * recortarse en ventanas bajas (horizontal / split-screen).
 */
@Composable
fun NeonGauge(
    value: Double?,
    label: String,
    modifier: Modifier = Modifier,
    unit: String = "%",
    color: Color = NeonBlue,
    size: Dp = 150.dp,
    subtitle: String? = null
) {
    val target = (value ?: 0.0).coerceIn(0.0, 100.0).toFloat() / 100f
    val animated by animateFloatAsState(targetValue = target, animationSpec = tween(700), label = "gauge")
    val segments = 40
    val startAngle = 135f
    val sweep = 270f
    val activeColor = if (value == null) NeonTextMuted else color

    // Escalado proporcional con límites para tamaños muy pequeños o muy grandes.
    val valueFontSize = (size.value * 0.20f).coerceIn(18f, 34f).sp
    val auxFontSize = (size.value * 0.075f).coerceIn(9f, 12f).sp

    // El contenedor exterior acepta fillMaxWidth() y centra el medidor en él.
    Box(modifier = modifier, contentAlignment = Alignment.Center) {
        Box(modifier = Modifier.size(size), contentAlignment = Alignment.Center) {
            Canvas(modifier = Modifier.fillMaxSize()) {
                val stroke = (size.toPx() * 0.075f).coerceIn(5f, 14f)
                val accentStroke = (size.toPx() * 0.018f).coerceIn(1.5f, 3f)
                val radius = (this.size.minDimension - stroke) / 2f
                val topLeft = Offset(center.x - radius, center.y - radius)
                val arcSize = Size(radius * 2f, radius * 2f)
                val segmentSweep = sweep / segments - 2.2f

                for (i in 0 until segments) {
                    val fraction = i.toFloat() / segments
                    val angle = startAngle + sweep * fraction
                    val active = fraction < animated
                    drawArc(
                        color = if (active) activeColor else NeonGaugeOff,
                        startAngle = angle,
                        sweepAngle = segmentSweep,
                        useCenter = false,
                        topLeft = topLeft,
                        size = arcSize,
                        style = Stroke(width = stroke, cap = StrokeCap.Butt)
                    )
                }
                // Anillo interior de acento (rosa neón).
                drawArc(
                    color = NeonPink.copy(alpha = if (value == null) 0.15f else 0.75f),
                    startAngle = startAngle,
                    sweepAngle = sweep * animated,
                    useCenter = false,
                    topLeft = Offset(topLeft.x + stroke * 1.7f, topLeft.y + stroke * 1.7f),
                    size = Size(arcSize.width - stroke * 3.4f, arcSize.height - stroke * 3.4f),
                    style = Stroke(width = accentStroke, cap = StrokeCap.Round)
                )
            }
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text(
                    text = value?.let { fmt(it, 1) + unit } ?: "N/D",
                    style = MaterialTheme.typography.headlineMedium.copy(fontSize = valueFontSize),
                    color = if (value == null) NeonTextMuted else NeonAmber,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Text(
                    text = label,
                    style = MaterialTheme.typography.labelSmall.copy(fontSize = auxFontSize),
                    color = NeonText,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                if (!subtitle.isNullOrBlank()) {
                    Text(
                        text = subtitle,
                        style = MaterialTheme.typography.labelSmall.copy(fontSize = auxFontSize),
                        color = NeonPink,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                }
            }
        }
    }
}
