@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package com.neon.pccontrol.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Audiotrack
import androidx.compose.material.icons.filled.Headphones
import androidx.compose.material.icons.filled.VolumeOff
import androidx.compose.material.icons.filled.VolumeUp
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.neon.pccontrol.data.AudioDevice
import com.neon.pccontrol.data.NeonRepository
import com.neon.pccontrol.ui.components.NeonButton
import com.neon.pccontrol.ui.components.NeonCard
import com.neon.pccontrol.ui.components.SectionTitle
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonGreen
import com.neon.pccontrol.ui.theme.NeonSurface
import com.neon.pccontrol.ui.theme.NeonSurfaceVariant
import com.neon.pccontrol.ui.theme.NeonText
import com.neon.pccontrol.ui.theme.NeonTextMuted
import com.neon.pccontrol.ui.util.isShortHeight
import com.neon.pccontrol.ui.util.isWide
import com.neon.pccontrol.ui.util.screenPadding
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

@Composable
fun AudioScreen(repository: NeonRepository) {
    val stats by repository.stats.collectAsStateWithLifecycle()
    val audio = stats?.audio
    val devices = audio?.devices.orEmpty()
    val scope = rememberCoroutineScope()
    val compactLandscape = isShortHeight() && isWide()

    var volume by remember { mutableFloatStateOf(audio?.volume?.toFloat() ?: 0f) }
    var lastSent by remember { mutableIntStateOf(-1) }

    LaunchedEffect(audio?.volume) {
        audio?.volume?.let { volume = it.toFloat() }
    }
    LaunchedEffect(volume) {
        val level = volume.toInt()
        delay(350)
        if (level != lastSent) {
            lastSent = level
            repository.setVolume(level)
        }
    }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = screenPadding()),
        contentPadding = PaddingValues(bottom = if (compactLandscape) 8.dp else 24.dp),
        verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 12.dp)
    ) {
        item { SectionTitle("Audio") }

        item {
            if (compactLandscape) {
                // Horizontal: todo en una fila (volumen + dispositivos), sin desplazamiento.
                FlowRow(
                    modifier = Modifier.fillMaxWidth(),
                    maxItemsInEachRow = 2,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    NeonCard(modifier = Modifier.weight(1f), accent = NeonBlue) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            Text(
                                text = "Volumen",
                                style = MaterialTheme.typography.labelMedium,
                                color = NeonText,
                                modifier = Modifier.weight(1f),
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            Text(
                                text = "${volume.toInt()}%${if (audio?.muted == true) " · MUTE" else ""}",
                                style = MaterialTheme.typography.labelSmall,
                                color = if (audio?.muted == true) NeonTextMuted else NeonBlue,
                                maxLines = 1
                            )
                        }
                        Slider(
                            value = volume,
                            onValueChange = { volume = it },
                            valueRange = 0f..100f,
                            steps = 19,
                            modifier = Modifier
                                .fillMaxWidth()
                                .heightIn(min = 32.dp),
                            colors = SliderDefaults.colors(
                                thumbColor = NeonBlue,
                                activeTrackColor = NeonBlue,
                                inactiveTrackColor = NeonSurfaceVariant
                            )
                        )
                        NeonButton(
                            text = if (audio?.muted == true) "Activar" else "Silenciar",
                            icon = if (audio?.muted == true) Icons.Filled.VolumeUp else Icons.Filled.VolumeOff,
                            onClick = { scope.launch { repository.setMute(audio?.muted != true) } },
                            modifier = Modifier.fillMaxWidth()
                        )
                    }

                    if (devices.isEmpty()) {
                        NeonCard(modifier = Modifier.weight(1f)) {
                            Text(
                                text = "Sin dispositivos de audio",
                                style = MaterialTheme.typography.labelSmall,
                                color = NeonTextMuted,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                    } else {
                        FlowRow(
                            modifier = Modifier.weight(1f),
                            maxItemsInEachRow = 4,
                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                            verticalArrangement = Arrangement.spacedBy(6.dp)
                        ) {
                            devices.forEach { device ->
                                val isCurrent = device.id != null && device.id == audio?.currentDeviceId
                                NeonCard(
                                    modifier = Modifier.weight(1f),
                                    accent = if (isCurrent) NeonBlue else NeonSurfaceVariant,
                                    glowing = isCurrent,
                                    onClick = {
                                        device.id?.takeIf { it.isNotBlank() }?.let { id ->
                                            scope.launch { repository.setAudioDevice(id) }
                                        }
                                    }
                                ) {
                                    Row(
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(4.dp)
                                    ) {
                                        Icon(
                                            imageVector = deviceIcon(device),
                                            contentDescription = null,
                                            tint = if (isCurrent) NeonBlue else NeonTextMuted,
                                            modifier = Modifier.size(16.dp)
                                        )
                                        Text(
                                            text = device.name ?: "Dispositivo",
                                            style = MaterialTheme.typography.labelSmall,
                                            color = NeonText,
                                            modifier = Modifier.weight(1f),
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis
                                        )
                                        if (isCurrent || device.isDefault == true) {
                                            Text(
                                                text = if (isCurrent) "En uso" else "Pred.",
                                                style = MaterialTheme.typography.labelSmall,
                                                color = NeonGreen,
                                                maxLines = 1,
                                                softWrap = false
                                            )
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            } else {
                NeonCard(modifier = Modifier.fillMaxWidth()) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween
                    ) {
                        Text(
                            text = "Volumen maestro",
                            style = MaterialTheme.typography.titleMedium,
                            color = NeonText,
                            modifier = Modifier.weight(1f),
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Text(
                            text = "${volume.toInt()}%",
                            style = MaterialTheme.typography.labelLarge,
                            color = NeonBlue,
                            maxLines = 1
                        )
                    }
                    Slider(
                        value = volume,
                        onValueChange = { volume = it },
                        valueRange = 0f..100f,
                        steps = 19,
                        modifier = Modifier
                            .fillMaxWidth()
                            .heightIn(min = 48.dp),
                        colors = SliderDefaults.colors(
                            thumbColor = NeonBlue,
                            activeTrackColor = NeonBlue,
                            inactiveTrackColor = NeonSurfaceVariant
                        )
                    )
                    NeonButton(
                        text = if (audio?.muted == true) "Activar sonido" else "Silenciar",
                        icon = if (audio?.muted == true) Icons.Filled.VolumeUp else Icons.Filled.VolumeOff,
                        onClick = { scope.launch { repository.setMute(audio?.muted != true) } },
                        modifier = Modifier.fillMaxWidth()
                    )
                }
            }
        }

        if (!compactLandscape) {
            item { SectionTitle("Dispositivos de salida") }

            if (devices.isEmpty()) {
                item {
                    NeonCard(modifier = Modifier.fillMaxWidth()) {
                        Text(
                            text = "No se han detectado dispositivos de audio",
                            style = MaterialTheme.typography.bodyMedium,
                            color = NeonTextMuted
                        )
                    }
                }
            } else {
                items(devices.size) { index ->
                    val device = devices[index]
                    val isCurrent = device.id != null && device.id == audio?.currentDeviceId
                    NeonCard(
                        modifier = Modifier.fillMaxWidth(),
                        accent = if (isCurrent) NeonBlue else NeonSurfaceVariant,
                        glowing = isCurrent,
                        onClick = {
                            device.id?.takeIf { it.isNotBlank() }?.let { id ->
                                scope.launch { repository.setAudioDevice(id) }
                            }
                        }
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(
                                imageVector = deviceIcon(device),
                                contentDescription = null,
                                tint = if (isCurrent) NeonBlue else NeonTextMuted,
                                modifier = Modifier.size(24.dp)
                            )
                            Spacer(Modifier.width(8.dp))
                            // El nombre cede espacio antes que el badge: nunca lo corta.
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = device.name ?: "Dispositivo sin nombre",
                                    style = MaterialTheme.typography.titleMedium,
                                    color = NeonText,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                                Text(
                                    text = device.type?.takeIf { it.isNotBlank() } ?: "Audio",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = NeonTextMuted,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                            }
                            if (isCurrent || device.isDefault == true) {
                                Spacer(Modifier.width(8.dp))
                                Text(
                                    text = if (isCurrent) "En uso" else "Predeterminado",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = NeonGreen,
                                    maxLines = 1,
                                    softWrap = false
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

private fun deviceIcon(device: AudioDevice): ImageVector {
    val text = "${device.type.orEmpty()} ${device.name.orEmpty()}"
    return when {
        text.contains("head", ignoreCase = true) ||
            text.contains("auricular", ignoreCase = true) -> Icons.Filled.Headphones
        text.contains("speaker", ignoreCase = true) ||
            text.contains("altavoz", ignoreCase = true) -> Icons.Filled.VolumeUp
        else -> Icons.Filled.Audiotrack
    }
}
