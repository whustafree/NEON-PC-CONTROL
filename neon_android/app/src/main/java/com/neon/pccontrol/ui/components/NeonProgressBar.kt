package com.neon.pccontrol.ui.components

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonSurfaceVariant
import com.neon.pccontrol.ui.theme.NeonTextMuted

/** Barra horizontal animada. El valor se interpreta como porcentaje 0-100. */
@Composable
fun NeonProgressBar(
    progress: Double?,
    modifier: Modifier = Modifier,
    color: Color = NeonBlue,
    label: String? = null,
    height: Dp = 8.dp
) {
    val target = ((progress ?: 0.0).coerceIn(0.0, 100.0) / 100.0).toFloat()
    val animated by animateFloatAsState(
        targetValue = target,
        animationSpec = tween(600),
        label = "progress"
    )
    val shape = RoundedCornerShape(height / 2f)

    Column(modifier = modifier) {
        if (!label.isNullOrBlank()) {
            Text(
                text = label,
                style = MaterialTheme.typography.labelMedium,
                color = NeonTextMuted
            )
        }
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(height)
                .clip(shape)
                .background(NeonSurfaceVariant)
        ) {
            Box(
                modifier = Modifier
                    .fillMaxHeight()
                    .fillMaxWidth(animated.coerceIn(0f, 1f))
                    .background(
                        brush = Brush.horizontalGradient(
                            listOf(color.copy(alpha = 0.45f), color)
                        ),
                        shape = shape
                    )
            )
        }
    }
}
