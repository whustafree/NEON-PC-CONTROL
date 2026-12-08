package com.neon.pccontrol.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonRed
import com.neon.pccontrol.ui.theme.NeonSurfaceVariant
import com.neon.pccontrol.ui.theme.NeonText
import com.neon.pccontrol.ui.theme.NeonTextMuted

@Composable
fun NeonButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
    icon: ImageVector? = null,
    danger: Boolean = false,
    loading: Boolean = false
) {
    val color = if (danger) NeonRed else NeonBlue
    Button(
        onClick = onClick,
        enabled = enabled && !loading,
        modifier = modifier.heightIn(min = 48.dp),
        shape = RoundedCornerShape(12.dp),
        colors = ButtonDefaults.buttonColors(
            containerColor = color.copy(alpha = 0.14f),
            contentColor = color,
            disabledContainerColor = NeonSurfaceVariant,
            disabledContentColor = NeonTextMuted
        ),
        border = BorderStroke(1.dp, color.copy(alpha = if (enabled) 0.65f else 0.25f))
    ) {
        if (loading) {
            CircularProgressIndicator(
                modifier = Modifier.size(18.dp),
                color = color,
                strokeWidth = 2.dp
            )
        } else {
            if (icon != null) {
                Icon(imageVector = icon, contentDescription = null, modifier = Modifier.size(18.dp))
                Spacer(Modifier.width(8.dp))
            }
            Text(text = text, color = if (enabled && !danger) NeonText else color)
        }
    }
}
