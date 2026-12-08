@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package com.neon.pccontrol.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.VolumeOff
import androidx.compose.material.icons.filled.VolumeUp
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.SnackbarHostState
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.neon.pccontrol.data.DriveInfo
import com.neon.pccontrol.data.NeonRepository
import com.neon.pccontrol.ui.components.NeonButton
import com.neon.pccontrol.ui.components.NeonCard
import com.neon.pccontrol.ui.components.NeonProgressBar
import com.neon.pccontrol.ui.components.SectionTitle
import com.neon.pccontrol.ui.components.Sparkline
import com.neon.pccontrol.ui.components.StatusBadge
import com.neon.pccontrol.ui.theme.NeonAmber
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonGreen
import com.neon.pccontrol.ui.theme.NeonPink
import com.neon.pccontrol.ui.theme.NeonRed
import com.neon.pccontrol.ui.theme.NeonSurfaceVariant
import com.neon.pccontrol.ui.theme.NeonText
import com.neon.pccontrol.ui.theme.NeonTextMuted
import com.neon.pccontrol.ui.util.cardColumns
import com.neon.pccontrol.ui.util.fmt
import com.neon.pccontrol.ui.util.isShortHeight
import com.neon.pccontrol.ui.util.isWide
import com.neon.pccontrol.ui.util.screenPadding
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

/** Porcentaje libre de una unidad, calculado desde los datos reales del servidor. */
private fun freePercent(drive: DriveInfo): Double? {
    val total = drive.totalGb ?: return null
    val free = drive.freeGb
    if (free != null && total > 0) return (free / total * 100.0).coerceIn(0.0, 100.0)
    val used = drive.percent ?: return null
    return (100.0 - used).coerceIn(0.0, 100.0)
}

/** Color de la unidad según el espacio libre: rojo <7 %, ámbar <15 %, verde normal. */
private fun freeColor(free: Double?): Color = when {
    free == null -> NeonTextMuted
    free <= 7.0 -> NeonRed
    free <= 15.0 -> NeonAmber
    else -> NeonGreen
}

@Composable
fun DashboardScreen(repository: NeonRepository, snackbarHostState: SnackbarHostState) {
    val stats by repository.stats.collectAsStateWithLifecycle()
    val alerts by repository.alerts.collectAsStateWithLifecycle()
    val connection by repository.connectionState.collectAsStateWithLifecycle()
    val scope = rememberCoroutineScope()

    val cpu = stats?.cpu
    val gpu = stats?.gpu
    val system = stats?.system
    val muted = stats?.audio?.muted ?: false
    val compactLandscape = isShortHeight() && isWide()

    val audioDevices = stats?.audio?.devices.orEmpty()
    val currentDeviceId = stats?.audio?.currentDeviceId
    val currentDevice = audioDevices.firstOrNull { it.id == currentDeviceId }
        ?: audioDevices.firstOrNull { it.isDefault == true }
    val otherDevice = audioDevices.firstOrNull { it.id != (currentDevice?.id ?: currentDeviceId) }

    fun switchAudioDevice() {
        val id = otherDevice?.id ?: return
        scope.launch { repository.setAudioDevice(id) }
    }

    var volume by remember { mutableFloatStateOf(stats?.audio?.volume?.toFloat() ?: 0f) }
    var lastSent by remember { mutableIntStateOf(-1) }

    LaunchedEffect(stats?.audio?.volume) {
        stats?.audio?.volume?.let { volume = it.toFloat() }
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
        if (!compactLandscape) {
            item { Spacer(Modifier.height(4.dp)) }
        }

        // El título del Panel vive en la barra superior; aquí no se repite para ahorrar alto.

        item { SectionTitle("Resumen") }

        item {
            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                maxItemsInEachRow = if (compactLandscape) 4 else cardColumns(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                NeonCard(modifier = Modifier.weight(1f), accent = NeonBlue) {
                    Text("CPU", style = MaterialTheme.typography.labelMedium, color = NeonTextMuted)
                    Text(text = fmt(cpu?.usage, 1, "%"), style = MaterialTheme.typography.titleLarge, color = NeonBlue)
                    Text(text = fmt(cpu?.temperature, 0, "°C"), style = MaterialTheme.typography.labelSmall, color = NeonAmber)
                    Spacer(Modifier.height(if (compactLandscape) 2.dp else 6.dp))
                    NeonProgressBar(progress = cpu?.usage, color = NeonBlue)
                }
                NeonCard(modifier = Modifier.weight(1f), accent = NeonPink) {
                    Text("GPU", style = MaterialTheme.typography.labelMedium, color = NeonTextMuted)
                    Text(text = fmt(gpu?.usage, 1, "%"), style = MaterialTheme.typography.titleLarge, color = NeonPink)
                    Text(text = fmt(gpu?.temperature, 0, "°C"), style = MaterialTheme.typography.labelSmall, color = NeonAmber)
                    Spacer(Modifier.height(if (compactLandscape) 2.dp else 6.dp))
                    NeonProgressBar(progress = gpu?.usage, color = NeonPink)
                }
                NeonCard(modifier = Modifier.weight(1f), accent = NeonGreen) {
                    Text("RAM", style = MaterialTheme.typography.labelMedium, color = NeonTextMuted)
                    Text(text = fmt(system?.ramPercent, 1, "%"), style = MaterialTheme.typography.titleLarge, color = NeonGreen)
                    Text(text = "en uso", style = MaterialTheme.typography.labelSmall, color = NeonGreen)
                    Spacer(Modifier.height(if (compactLandscape) 2.dp else 6.dp))
                    NeonProgressBar(progress = system?.ramPercent, color = NeonGreen)
                }
                if (compactLandscape) {
                    NeonCard(modifier = Modifier.weight(1f), accent = NeonBlue) {
                        Text("VOLUMEN", style = MaterialTheme.typography.labelMedium, color = NeonTextMuted)
                        Text(
                            text = "${volume.toInt()}%${if (muted) " · MUTE" else ""}",
                            style = MaterialTheme.typography.titleMedium,
                            color = if (muted) NeonTextMuted else NeonBlue,
                            maxLines = 1
                        )
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .clickable(enabled = otherDevice != null) { switchAudioDevice() },
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(4.dp)
                        ) {
                            Text(
                                text = currentDevice?.name ?: "Sin salida",
                                style = MaterialTheme.typography.labelSmall,
                                color = if (otherDevice != null) NeonBlue else NeonTextMuted,
                                modifier = Modifier.weight(1f),
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            if (otherDevice != null) {
                                Icon(
                                    imageVector = Icons.Filled.Refresh,
                                    contentDescription = "Cambiar salida de audio",
                                    tint = NeonBlue,
                                    modifier = Modifier.size(12.dp)
                                )
                            }
                        }
                        Spacer(Modifier.height(2.dp))
                        Slider(
                            value = volume,
                            onValueChange = { volume = it },
                            valueRange = 0f..100f,
                            steps = 19,
                            modifier = Modifier.fillMaxWidth().heightIn(min = 32.dp),
                            colors = SliderDefaults.colors(
                                thumbColor = NeonBlue,
                                activeTrackColor = NeonBlue,
                                inactiveTrackColor = NeonSurfaceVariant
                            )
                        )
                    }
                }
            }
        }

        // El aviso de poco espacio se muestra dentro de cada unidad, no como tarjeta suelta.
        val visibleAlerts = alerts.filterNot { it.id?.startsWith("disk-") == true }
        if (visibleAlerts.isNotEmpty()) {
            item {
                FlowRow(
                    modifier = Modifier.fillMaxWidth(),
                    maxItemsInEachRow = cardColumns(),
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    visibleAlerts.forEach { alert ->
                        val critical = alert.level.equals("critical", ignoreCase = true)
                        val alertColor = if (critical) NeonRed else NeonAmber
                        NeonCard(
                            modifier = Modifier.weight(1f),
                            accent = alertColor,
                            glowing = critical
                        ) {
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(10.dp)
                            ) {
                                Icon(
                                    imageVector = Icons.Filled.Warning,
                                    contentDescription = null,
                                    tint = alertColor
                                )
                                Column(modifier = Modifier.weight(1f)) {
                                    Text(
                                        text = alert.title ?: "Alerta del sistema",
                                        style = MaterialTheme.typography.titleSmall,
                                        color = alertColor,
                                        maxLines = 2,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                    Spacer(Modifier.height(4.dp))
                                    Text(
                                        text = alert.message.orEmpty(),
                                        style = MaterialTheme.typography.bodyMedium,
                                        color = NeonText,
                                        maxLines = 3,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        if (!compactLandscape) {
        item {
            NeonCard {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        if (!compactLandscape) {
                            Text("Conexión", style = MaterialTheme.typography.labelMedium, color = NeonTextMuted)
                            Spacer(Modifier.height(4.dp))
                        }
                        Text(
                            text = connection.message?.takeIf { it.isNotBlank() }
                                ?: system?.ip?.let { "PC en $it" }
                                ?: "Sin datos del PC",
                            style = MaterialTheme.typography.bodyMedium,
                            color = NeonText,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                    StatusBadge(state = connection)
                }
            }
        }
        }

        if (!compactLandscape) {
        item { SectionTitle("Control rápido") }

        item {
            NeonCard {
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
                        text = "${volume.toInt()}%${if (muted) " · Silenciado" else ""}",
                        style = MaterialTheme.typography.labelLarge,
                        color = if (muted) NeonTextMuted else NeonBlue,
                        maxLines = 1
                    )
                }
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable(enabled = otherDevice != null) { switchAudioDevice() },
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    Text("Salida:", style = MaterialTheme.typography.labelSmall, color = NeonTextMuted)
                    Text(
                        text = currentDevice?.name ?: "Sin salida",
                        style = MaterialTheme.typography.labelMedium,
                        color = if (otherDevice != null) NeonBlue else NeonTextMuted,
                        modifier = Modifier.weight(1f),
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                    if (otherDevice != null) {
                        Text(
                            text = "→ ${otherDevice.name ?: "otro"}",
                            style = MaterialTheme.typography.labelSmall,
                            color = NeonGreen,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }
                Spacer(Modifier.height(4.dp))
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
                    text = if (muted) "Activar sonido" else "Silenciar",
                    icon = if (muted) Icons.Filled.VolumeUp else Icons.Filled.VolumeOff,
                    onClick = { scope.launch { repository.setMute(!muted) } },
                    modifier = Modifier.fillMaxWidth()
                )
            }
        }
        }

        item { SectionTitle("Unidades") }

        item {
            val drives = stats?.storage.orEmpty()
            if (drives.isEmpty()) {
                NeonCard {
                    Text("No hay unidades disponibles", style = MaterialTheme.typography.bodyMedium, color = NeonTextMuted)
                }
            } else if (compactLandscape) {
                // Horizontal: tarjetas pequeñas en rejilla, todas caben sin scroll.
                FlowRow(
                    modifier = Modifier.fillMaxWidth(),
                    maxItemsInEachRow = 5,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    drives.forEach { drive ->
                        val freePct = freePercent(drive)
                        val driveColor = freeColor(freePct)
                        NeonCard(
                            modifier = Modifier
                                .weight(1f)
                                .clickable {
                                    val letter = drive.letter ?: return@clickable
                                    scope.launch { repository.openDrive("$letter:\\") }
                                },
                            accent = driveColor
                        ) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                Text(
                                    text = "${drive.letter ?: "?"}: ${drive.label ?: "Unidad"}",
                                    style = MaterialTheme.typography.labelMedium,
                                    color = driveColor,
                                    modifier = Modifier.weight(1f),
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                                Text(
                                    text = "${fmt(drive.usedGb, 0)}/${fmt(drive.totalGb, 0)} GB",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = NeonTextMuted,
                                    maxLines = 1
                                )
                            }
                            Spacer(Modifier.height(2.dp))
                            NeonProgressBar(progress = drive.percent, color = driveColor, height = 6.dp)
                            Spacer(Modifier.height(2.dp))
                            Text(
                                text = if (freePct == null) "Libre N/D"
                                       else "Libre ${freePct.toInt()}% · ${fmt(drive.freeGb, 0)} GB",
                                style = MaterialTheme.typography.labelSmall,
                                color = driveColor,
                                maxLines = 1
                            )
                        }
                    }
                }
            } else {
                NeonCard {
                    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        // Toques en cada unidad abren esa unidad en el Explorador del PC.
                        drives.forEach { drive ->
                            val freePct = freePercent(drive)
                            val driveColor = freeColor(freePct)
                            Column(
                                modifier = Modifier.clickable {
                                    val letter = drive.letter ?: return@clickable
                                    scope.launch { repository.openDrive("$letter:\\") }
                                }
                            ) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                                ) {
                                    Text(
                                        text = "${drive.letter ?: drive.device ?: "?"} · ${drive.label ?: "Unidad"}",
                                        style = MaterialTheme.typography.labelLarge,
                                        color = driveColor,
                                        modifier = Modifier.weight(1f),
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                    Text(
                                        text = "${fmt(drive.usedGb)} / ${fmt(drive.totalGb)} GB",
                                        style = MaterialTheme.typography.labelSmall,
                                        color = NeonTextMuted,
                                        maxLines = 1
                                    )
                                }
                                Spacer(Modifier.height(4.dp))
                                NeonProgressBar(progress = drive.percent, color = driveColor)
                                Spacer(Modifier.height(4.dp))
                                Text(
                                    text = if (freePct == null) "Libre N/D"
                                           else "Libre ${freePct.toInt()}% · ${fmt(drive.freeGb)} GB",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = driveColor,
                                    maxLines = 1
                                )
                            }
                        }
                    }
                }
            }
        }

        if (!compactLandscape) {
        item {
            NeonCard {
                SectionTitle(
                    text = "Actividad en vivo",
                    trailing = {
                        Text(
                            text = "Últimos 60 s",
                            style = MaterialTheme.typography.labelSmall,
                            color = NeonTextMuted,
                            maxLines = 1
                        )
                    }
                )
                Spacer(Modifier.height(12.dp))
                val history = cpu?.history?.takeIf { it.isNotEmpty() } ?: gpu?.history.orEmpty()
                Sparkline(values = history, color = NeonBlue, height = 96.dp)
            }
        }
        }

        item {
            Text(
                text = if (stats == null) "Esperando las primeras métricas del PC…" else "Datos actualizados automáticamente",
                style = MaterialTheme.typography.labelSmall,
                color = NeonTextMuted
            )
        }
    }
}
