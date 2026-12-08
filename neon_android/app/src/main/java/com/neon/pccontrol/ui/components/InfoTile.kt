package com.neon.pccontrol.ui.components

import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonText
import com.neon.pccontrol.ui.theme.NeonTextMuted

@Composable
fun InfoTile(
    label: String,
    value: String,
    modifier: Modifier = Modifier,
    accent: Color = NeonBlue,
    valueColor: Color = NeonText
) {
    NeonCard(modifier = modifier, accent = accent) {
        Text(text = label, style = MaterialTheme.typography.labelSmall, color = NeonTextMuted)
        Spacer(Modifier.height(4.dp))
        Text(
            text = value,
            style = MaterialTheme.typography.titleMedium,
            color = valueColor,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis
        )
    }
}
