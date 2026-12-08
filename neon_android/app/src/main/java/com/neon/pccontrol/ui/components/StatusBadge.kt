package com.neon.pccontrol.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import com.neon.pccontrol.data.ConnectionState
import com.neon.pccontrol.data.ConnectionStatus
import com.neon.pccontrol.ui.theme.NeonAmber
import com.neon.pccontrol.ui.theme.NeonGreen
import com.neon.pccontrol.ui.theme.NeonRed
import com.neon.pccontrol.ui.util.isCompact

@Composable
fun StatusBadge(state: ConnectionState, modifier: Modifier = Modifier) {
    val (text, color) = when (state.status) {
        ConnectionStatus.CONNECTED -> "Conectado" to NeonGreen
        ConnectionStatus.CONNECTING -> "Conectando" to NeonAmber
        ConnectionStatus.AUTH_ERROR -> "Sin autorizar" to NeonRed
        ConnectionStatus.DISCONNECTED -> "Desconectado" to NeonRed
    }

    Surface(
        modifier = modifier,
        shape = RoundedCornerShape(50),
        color = color.copy(alpha = 0.12f),
        border = BorderStroke(1.dp, color.copy(alpha = 0.55f))
    ) {
        Row(
            modifier = Modifier.padding(
                horizontal = if (isCompact()) 7.dp else 10.dp,
                vertical = if (isCompact()) 4.dp else 6.dp
            ),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Box(
                modifier = Modifier
                    .size(8.dp)
                    .clip(CircleShape)
                    .background(color)
            )
            Text(text = text, color = color, style = MaterialTheme.typography.labelMedium)
        }
    }
}
