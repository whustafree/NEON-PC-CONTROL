package com.neon.pccontrol.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonPink
import com.neon.pccontrol.ui.theme.NeonSurfaceVariant

/** Marco HUD tecnológico: rieles laterales, esquinas y barras superior/inferior. */
@Composable
fun HudDecor(modifier: Modifier = Modifier) {
    Canvas(modifier = modifier) {
        val w = size.width
        val h = size.height
        val cyan = NeonBlue
        val pink = NeonPink
        val dim = NeonSurfaceVariant
        val barH = 4.dp.toPx()
        val bracket = 22.dp.toPx()
        val rail = 3.dp.toPx()

        // Barras superior e inferior con acento rosa central.
        drawRect(color = dim.copy(alpha = 0.55f), topLeft = Offset(0f, 0f), size = Size(w, barH))
        drawRect(color = pink, topLeft = Offset(w * 0.34f, 0f), size = Size(w * 0.32f, barH))
        drawRect(color = dim.copy(alpha = 0.55f), topLeft = Offset(0f, h - barH), size = Size(w, barH))
        drawRect(color = pink, topLeft = Offset(w * 0.34f, h - barH), size = Size(w * 0.32f, barH))

        // Rieles laterales con marcas periódicas.
        drawRect(color = cyan.copy(alpha = 0.35f), topLeft = Offset(0f, h * 0.22f), size = Size(rail, h * 0.56f))
        drawRect(color = cyan.copy(alpha = 0.35f), topLeft = Offset(w - rail, h * 0.22f), size = Size(rail, h * 0.56f))
        var y = h * 0.24f
        while (y < h * 0.76f) {
            drawRect(color = pink.copy(alpha = 0.5f), topLeft = Offset(0f, y), size = Size(9.dp.toPx(), 2.dp.toPx()))
            drawRect(
                color = pink.copy(alpha = 0.5f),
                topLeft = Offset(w - 9.dp.toPx(), y),
                size = Size(9.dp.toPx(), 2.dp.toPx())
            )
            y += 26.dp.toPx()
        }

        // Esquinas tecnológicas.
        val sw = 2.dp.toPx()
        fun corner(x: Float, y: Float, dx: Float, dy: Float, color: Color) {
            drawLine(color, Offset(x, y), Offset(x + dx, y), strokeWidth = sw)
            drawLine(color, Offset(x, y), Offset(x, y + dy), strokeWidth = sw)
        }
        val inset = 8.dp.toPx()
        corner(inset, inset + barH, bracket, 0f, cyan)
        corner(inset, inset + barH, 0f, bracket, cyan)
        corner(w - inset, inset + barH, -bracket, 0f, cyan)
        corner(w - inset, inset + barH, 0f, bracket, cyan)
        corner(inset, h - inset - barH, bracket, 0f, cyan)
        corner(inset, h - inset - barH, 0f, -bracket, cyan)
        corner(w - inset, h - inset - barH, -bracket, 0f, cyan)
        corner(w - inset, h - inset - barH, 0f, -bracket, cyan)
    }
}
