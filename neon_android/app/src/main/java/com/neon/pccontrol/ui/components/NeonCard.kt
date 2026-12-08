package com.neon.pccontrol.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.unit.dp
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonSurface
import com.neon.pccontrol.ui.util.isCompact

/** Tarjeta con borde luminoso; `glowing` resalta el elemento activo/seleccionado. */
@Composable
fun NeonCard(
    modifier: Modifier = Modifier,
    accent: Color = NeonBlue,
    glowing: Boolean = false,
    onClick: (() -> Unit)? = null,
    content: @Composable ColumnScope.() -> Unit
) {
    val shape = RoundedCornerShape(16.dp)
    val compact = isCompact()
    val clickable = if (onClick != null) {
        Modifier.clickable(onClick = onClick, role = Role.Button)
    } else {
        Modifier
    }

    Column(
        modifier = modifier
            .then(clickable)
            .shadow(
                elevation = if (glowing) 14.dp else 4.dp,
                shape = shape,
                ambientColor = accent.copy(alpha = 0.30f),
                spotColor = accent.copy(alpha = 0.20f)
            )
            .background(NeonSurface, shape)
            .drawBehind {
                val s = 12.dp.toPx()
                val sw = 2.dp.toPx()
                val c = accent.copy(alpha = if (glowing) 0.95f else 0.7f)
                drawLine(c, Offset(0f, s), Offset(0f, 0f), strokeWidth = sw)
                drawLine(c, Offset(0f, 0f), Offset(s, 0f), strokeWidth = sw)
                drawLine(c, Offset(size.width, size.height - s), Offset(size.width, size.height), strokeWidth = sw)
                drawLine(c, Offset(size.width, size.height), Offset(size.width - s, size.height), strokeWidth = sw)
            }
            .border(
                width = 1.dp,
                color = accent.copy(alpha = if (glowing) 0.75f else 0.22f),
                shape = shape
            )
            .padding(if (compact) 12.dp else 16.dp)
            .defaultMinSize(minHeight = if (compact) 40.dp else 48.dp),
        content = content
    )
}
