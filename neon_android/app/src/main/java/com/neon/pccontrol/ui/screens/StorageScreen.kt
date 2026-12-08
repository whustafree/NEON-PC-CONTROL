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
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Storage
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.neon.pccontrol.data.DriveInfo
import com.neon.pccontrol.data.NeonRepository
import com.neon.pccontrol.ui.components.NeonCard
import com.neon.pccontrol.ui.components.NeonProgressBar
import com.neon.pccontrol.ui.components.SectionTitle
import com.neon.pccontrol.ui.theme.NeonAmber
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonPink
import com.neon.pccontrol.ui.theme.NeonRed
import com.neon.pccontrol.ui.theme.NeonText
import com.neon.pccontrol.ui.theme.NeonTextMuted
import com.neon.pccontrol.ui.util.fmt
import com.neon.pccontrol.ui.util.isShortHeight
import com.neon.pccontrol.ui.util.isWide
import com.neon.pccontrol.ui.util.screenPadding
import kotlinx.coroutines.launch

@Composable
fun StorageScreen(repository: NeonRepository, snackbarHostState: SnackbarHostState) {
    val stats by repository.stats.collectAsStateWithLifecycle()
    val drives = stats?.storage.orEmpty()
    val scope = rememberCoroutineScope()
    val compactLandscape = isShortHeight() && isWide()

    fun openDrive(drive: DriveInfo) {
        val path = "${driveLetter(drive)}:\\"
        scope.launch {
            val result = repository.openDrive(path)
            val message = if (result.isSuccess) {
                "Explorador abierto en $path"
            } else {
                "No se pudo abrir la unidad $path"
            }
            snackbarHostState.showSnackbar(message)
        }
    }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = screenPadding()),
        contentPadding = PaddingValues(bottom = if (compactLandscape) 8.dp else 24.dp),
        verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 12.dp)
    ) {
        item { SectionTitle("Unidades de almacenamiento") }

        if (drives.isEmpty()) {
            item {
                NeonCard(modifier = Modifier.fillMaxWidth()) {
                    Text(
                        text = "No se han detectado unidades en este equipo",
                        style = MaterialTheme.typography.bodyMedium,
                        color = NeonTextMuted
                    )
                }
            }
        } else if (compactLandscape) {
            // Horizontal: tarjetas compactas en rejilla, todas visibles sin scroll.
            item {
                FlowRow(
                    modifier = Modifier.fillMaxWidth(),
                    maxItemsInEachRow = 3,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    drives.forEach { drive ->
                        CompactDriveCard(
                            drive = drive,
                            onClick = { openDrive(drive) },
                            modifier = Modifier.weight(1f)
                        )
                    }
                }
            }
        } else {
            items(drives.size) { index ->
                val drive = drives[index]
                val letter = driveLetter(drive)
                NeonCard(
                    modifier = Modifier.fillMaxWidth(),
                    glowing = true,
                    onClick = { openDrive(drive) }
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(
                            imageVector = Icons.Filled.Storage,
                            contentDescription = null,
                            tint = NeonBlue,
                            modifier = Modifier.size(28.dp)
                        )
                        Spacer(Modifier.width(12.dp))
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = "$letter: · ${drive.label ?: "Unidad"}",
                                style = MaterialTheme.typography.titleMedium,
                                color = NeonText,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            Text(
                                text = listOfNotNull(
                                    drive.device,
                                    drive.busType,
                                    if (drive.removable == true) "Extraíble" else null
                                ).joinToString(" · "),
                                style = MaterialTheme.typography.labelSmall,
                                color = NeonTextMuted,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                        val type = drive.type?.takeIf { it.isNotBlank() }
                        if (type != null || drive.lowSpace == true) {
                            Spacer(Modifier.width(8.dp))
                            // FlowRow: los badges bajan a otra línea si no caben juntos.
                            FlowRow(
                                horizontalArrangement = Arrangement.spacedBy(6.dp),
                                verticalArrangement = Arrangement.spacedBy(6.dp)
                            ) {
                                if (type != null) {
                                    BadgeChip(text = type, color = NeonBlue, background = NeonBlue.copy(alpha = 0.12f))
                                }
                                if (drive.lowSpace == true) {
                                    BadgeChip(
                                        text = "POCO ESPACIO",
                                        color = NeonRed,
                                        background = NeonRed.copy(alpha = 0.16f)
                                    )
                                }
                            }
                        }
                    }

                    val smartParts = smartParts(drive)
                    if (smartParts.isNotEmpty()) {
                        Spacer(Modifier.height(8.dp))
                        FlowRow(
                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                            verticalArrangement = Arrangement.spacedBy(6.dp)
                        ) {
                            smartParts.forEach { part ->
                                BadgeChip(text = part.text, color = part.color, background = Color.Transparent)
                            }
                        }
                    }

                    Spacer(Modifier.height(14.dp))
                    Row(modifier = Modifier.fillMaxWidth()) {
                        Text(
                            text = "Total",
                            style = MaterialTheme.typography.labelSmall,
                            color = NeonTextMuted,
                            modifier = Modifier.weight(1f),
                            maxLines = 1
                        )
                        Text(
                            text = "Usado",
                            style = MaterialTheme.typography.labelSmall,
                            color = NeonTextMuted,
                            modifier = Modifier.weight(1f),
                            maxLines = 1
                        )
                        Text(
                            text = "Libre",
                            style = MaterialTheme.typography.labelSmall,
                            color = NeonTextMuted,
                            modifier = Modifier.weight(1f),
                            maxLines = 1
                        )
                    }
                    Row(modifier = Modifier.fillMaxWidth()) {
                        Text(
                            text = "${fmt(drive.totalGb)} GB",
                            style = MaterialTheme.typography.labelMedium,
                            color = NeonText,
                            modifier = Modifier.weight(1f),
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Text(
                            text = "${fmt(drive.usedGb)} GB",
                            style = MaterialTheme.typography.labelMedium,
                            color = NeonText,
                            modifier = Modifier.weight(1f),
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Text(
                            text = "${fmt(drive.freeGb)} GB",
                            style = MaterialTheme.typography.labelMedium,
                            color = NeonText,
                            modifier = Modifier.weight(1f),
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                    Spacer(Modifier.height(12.dp))
                    NeonProgressBar(
                        progress = drive.percent,
                        label = "Espacio usado · ${fmt(drive.percent, 1, "%")}"
                    )
                    Spacer(Modifier.height(8.dp))
                    Text(
                        text = "Toca la tarjeta para abrir la unidad en el explorador",
                        style = MaterialTheme.typography.labelSmall,
                        color = NeonTextMuted,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis
                    )
                }
            }
        }
    }
}

@Composable
private fun CompactDriveCard(drive: DriveInfo, onClick: () -> Unit, modifier: Modifier = Modifier) {
    val letter = driveLetter(drive)
    NeonCard(modifier = modifier, onClick = onClick) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Text(
                text = "$letter: · ${drive.label ?: "Unidad"}",
                style = MaterialTheme.typography.labelMedium,
                color = NeonText,
                modifier = Modifier.weight(1f),
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
            Text(
                text = "${fmt(drive.usedGb, 0)}/${fmt(drive.totalGb, 0)} GB",
                style = MaterialTheme.typography.labelSmall,
                color = NeonTextMuted,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
        }
        NeonProgressBar(progress = drive.percent, height = 6.dp)
        val smartParts = smartParts(drive)
        if (smartParts.isNotEmpty()) {
            Text(
                text = smartParts.joinToString(" · ") { it.text },
                style = MaterialTheme.typography.labelSmall,
                color = NeonBlue,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
        }
        if (drive.lowSpace == true) {
            BadgeChip(
                text = "POCO ESPACIO",
                color = NeonRed,
                background = NeonRed.copy(alpha = 0.16f)
            )
        }
    }
}

@Composable
private fun BadgeChip(text: String, color: Color, background: Color) {
    Surface(
        shape = RoundedCornerShape(20.dp),
        color = background
    ) {
        Text(
            text = text,
            style = MaterialTheme.typography.labelSmall,
            color = color,
            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
            maxLines = 1,
            softWrap = false
        )
    }
}

private data class SmartPart(val text: String, val color: Color)

/** Solo se incluyen los valores que el servidor ha podido leer realmente. */
private fun smartParts(drive: DriveInfo): List<SmartPart> {
    val parts = mutableListOf<SmartPart>()
    drive.health
        ?.takeIf { it.isNotBlank() && !it.equals("N/A", ignoreCase = true) }
        ?.let { parts += SmartPart("SALUD: $it", NeonBlue) }
    drive.temperatureC?.let { parts += SmartPart(fmt(it, 0, " °C"), NeonAmber) }
    drive.powerOnHours?.let { parts += SmartPart("$it h", NeonTextMuted) }
    drive.wear?.let { parts += SmartPart("DESGASTE ${fmt(it, 0, "%")}", NeonPink) }
    if (drive.readErrors != null || drive.writeErrors != null) {
        val reads = drive.readErrors?.toString() ?: "N/D"
        val writes = drive.writeErrors?.toString() ?: "N/D"
        parts += SmartPart("ERR L/E $reads/$writes", NeonTextMuted)
    }
    drive.startStopCycles?.let { parts += SmartPart("CICLOS: $it", NeonTextMuted) }
    return parts
}

private fun driveLetter(drive: DriveInfo): String =
    drive.letter?.takeIf { it.isNotBlank() }
        ?: drive.device?.substringBefore(":")?.takeIf { it.isNotBlank() }
        ?: "?"
