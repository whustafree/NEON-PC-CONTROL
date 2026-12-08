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
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.neon.pccontrol.data.GpuInfo
import com.neon.pccontrol.data.HistoryResponse
import com.neon.pccontrol.data.NeonRepository
import com.neon.pccontrol.ui.components.InfoTile
import com.neon.pccontrol.ui.components.NeonCard
import com.neon.pccontrol.ui.components.NeonGauge
import com.neon.pccontrol.ui.components.NeonProgressBar
import com.neon.pccontrol.ui.components.SectionTitle
import com.neon.pccontrol.ui.components.Sparkline
import com.neon.pccontrol.ui.theme.NeonAmber
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonPink
import com.neon.pccontrol.ui.theme.NeonRed
import com.neon.pccontrol.ui.theme.NeonText
import com.neon.pccontrol.ui.theme.NeonTextMuted
import com.neon.pccontrol.ui.util.cardColumns
import com.neon.pccontrol.ui.util.fmt
import com.neon.pccontrol.ui.util.gaugeSize
import com.neon.pccontrol.ui.util.isShortHeight
import com.neon.pccontrol.ui.util.isWide
import com.neon.pccontrol.ui.util.screenPadding

@Composable
fun GpuScreen(repository: NeonRepository) {
    val stats by repository.stats.collectAsStateWithLifecycle()
    val gpu = stats?.gpu?.takeIf { it.available != false && !it.name.isNullOrBlank() }
    val note = stats?.gpu?.note
    val compactLandscape = isShortHeight() && isWide()

    var range by remember { mutableStateOf("1h") }
    var history by remember { mutableStateOf<HistoryResponse?>(null) }
    var loading by remember { mutableStateOf(true) }

    LaunchedEffect(range) {
        loading = true
        history = repository.history(range).getOrNull()
        loading = false
    }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = screenPadding()),
        contentPadding = PaddingValues(bottom = if (compactLandscape) 8.dp else 24.dp),
        verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 12.dp)
    ) {
        item { SectionTitle("Tarjeta gráfica") }

        if (gpu == null) {
            item {
                NeonCard(modifier = Modifier.fillMaxWidth(), accent = NeonRed, glowing = true) {
                    Row(horizontalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 12.dp)) {
                        Icon(
                            imageVector = Icons.Filled.Warning,
                            contentDescription = null,
                            tint = NeonAmber,
                            modifier = Modifier.size(if (compactLandscape) 20.dp else 28.dp)
                        )
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = "GPU no detectable",
                                style = if (compactLandscape) {
                                    MaterialTheme.typography.labelMedium
                                } else {
                                    MaterialTheme.typography.titleLarge
                                },
                                color = NeonText,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            if (!compactLandscape) Spacer(Modifier.height(8.dp))
                            Text(
                                text = note?.takeIf { it.isNotBlank() }
                                    ?: "No se encontró una GPU compatible o el fabricante no expone sus métricas.",
                                style = if (compactLandscape) {
                                    MaterialTheme.typography.labelSmall
                                } else {
                                    MaterialTheme.typography.bodyMedium
                                },
                                color = NeonTextMuted,
                                maxLines = if (compactLandscape) 2 else 4,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                    }
                }
            }
        } else {
            item {
                if (compactLandscape) {
                    // Horizontal: medidor + VRAM en una tarjeta, métricas en rejilla.
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        NeonCard(modifier = Modifier.width(160.dp), glowing = true) {
                            Text(
                                text = gpu.name.orEmpty(),
                                style = MaterialTheme.typography.labelMedium,
                                color = NeonText,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            val vendor = gpu.vendor?.takeIf { it.isNotBlank() }
                            if (vendor != null) {
                                Text(
                                    text = vendor,
                                    style = MaterialTheme.typography.labelSmall,
                                    color = NeonBlue,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                            }
                            NeonGauge(
                                value = gpu.usage,
                                label = "USO DE GPU",
                                color = NeonPink,
                                modifier = Modifier.fillMaxWidth(),
                                size = gaugeSize()
                            )
                            val used = gpu.vramUsedMb
                            val total = gpu.vramTotalMb
                            val vramPercent = if (used != null && total != null && total > 0) {
                                (used / total) * 100.0
                            } else null
                            Text(
                                text = "VRAM ${fmt(used, 0, " MB")}/${fmt(total, 0, " MB")}",
                                style = MaterialTheme.typography.labelSmall,
                                color = NeonTextMuted,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            NeonProgressBar(progress = vramPercent, color = NeonPink, height = 6.dp)
                        }
                        GpuInfoTiles(
                            gpu = gpu,
                            compactLandscape = true,
                            modifier = Modifier.weight(1f)
                        )
                    }
                } else {
                    NeonCard(modifier = Modifier.fillMaxWidth(), glowing = true) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            Text(
                                text = gpu.name.orEmpty(),
                                style = MaterialTheme.typography.titleMedium,
                                color = NeonText,
                                modifier = Modifier.weight(1f),
                                maxLines = 2,
                                overflow = TextOverflow.Ellipsis
                            )
                            val vendor = gpu.vendor?.takeIf { it.isNotBlank() }
                            if (vendor != null) {
                                Surface(
                                    color = NeonBlue.copy(alpha = 0.12f),
                                    shape = RoundedCornerShape(20.dp)
                                ) {
                                    Text(
                                        text = vendor,
                                        style = MaterialTheme.typography.labelSmall,
                                        color = NeonBlue,
                                        modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                }
                            }
                        }
                        Spacer(Modifier.height(12.dp))
                        NeonGauge(
                            value = gpu.usage,
                            label = "USO DE GPU",
                            color = NeonPink,
                            modifier = Modifier.fillMaxWidth(),
                            size = gaugeSize()
                        )
                    }
                }
            }

            if (!compactLandscape) {
                item {
                    NeonCard {
                        val used = gpu.vramUsedMb
                        val total = gpu.vramTotalMb
                        val vramPercent = if (used != null && total != null && total > 0) {
                            (used / total) * 100.0
                        } else null
                        NeonProgressBar(
                            progress = vramPercent,
                            label = "VRAM · ${fmt(used, 0, " MB")} / ${fmt(total, 0, " MB")}"
                        )
                    }
                }

                item { GpuInfoTiles(gpu = gpu, compactLandscape = false) }

                item {
                    NeonCard {
                        SectionTitle("Historial de uso")
                        Spacer(Modifier.height(12.dp))
                        Sparkline(values = gpu.history.orEmpty(), color = NeonBlue, height = 100.dp)
                    }
                }
            }
        }

        if (!compactLandscape) {
            item {
                NeonCard(modifier = Modifier.fillMaxWidth(), accent = NeonPink) {
                    SectionTitle(
                        text = "Histórico",
                        trailing = {
                            Text(
                                text = "Datos persistentes",
                                style = MaterialTheme.typography.labelSmall,
                                color = NeonTextMuted,
                                maxLines = 1
                            )
                        }
                    )
                    Spacer(Modifier.height(12.dp))
                    FlowRow(
                        modifier = Modifier.fillMaxWidth(),
                        maxItemsInEachRow = 3,
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        listOf("1 h" to "1h", "24 h" to "24h", "7 d" to "7d").forEach { (label, key) ->
                            val selected = range == key
                            NeonCard(
                                modifier = Modifier.weight(1f),
                                accent = if (selected) NeonPink else NeonTextMuted,
                                glowing = selected,
                                onClick = { range = key }
                            ) {
                                Text(
                                    text = label,
                                    style = MaterialTheme.typography.labelMedium,
                                    color = if (selected) NeonPink else NeonText,
                                    maxLines = 1
                                )
                            }
                        }
                    }
                    Spacer(Modifier.height(12.dp))
                    val points = history?.points.orEmpty()
                    val values = points.mapNotNull { it.gpu }
                    when {
                        loading -> Text(
                            text = "Cargando…",
                            style = MaterialTheme.typography.bodyMedium,
                            color = NeonTextMuted
                        )

                        values.isEmpty() -> Text(
                            text = "Sin datos",
                            style = MaterialTheme.typography.bodyMedium,
                            color = NeonTextMuted
                        )

                        else -> {
                            Sparkline(values = values, color = NeonPink, height = 100.dp)
                            Spacer(Modifier.height(8.dp))
                            Text(
                                text = "Uso medio · ${fmt(values.average(), 1, " %")}",
                                style = MaterialTheme.typography.labelMedium,
                                color = NeonPink,
                                maxLines = 2,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                    }
                }
            }

            item {
                Text(
                    text = note?.takeIf { it.isNotBlank() }?.let { "Nota: $it" } ?: "",
                    style = MaterialTheme.typography.labelSmall,
                    color = Color.Gray,
                    maxLines = 3,
                    overflow = TextOverflow.Ellipsis
                )
            }
        }
    }
}

@Composable
private fun GpuInfoTiles(
    gpu: GpuInfo,
    compactLandscape: Boolean,
    modifier: Modifier = Modifier
) {
    FlowRow(
        modifier = if (compactLandscape) modifier else modifier.fillMaxWidth(),
        maxItemsInEachRow = if (compactLandscape) 3 else cardColumns(),
        horizontalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 12.dp),
        verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 12.dp)
    ) {
        InfoTile(
            label = "Temperatura",
            value = fmt(gpu.temperature, 1, " °C"),
            modifier = Modifier.weight(1f),
            accent = NeonAmber,
            valueColor = NeonAmber
        )
        InfoTile(
            label = "Frecuencia",
            value = fmt(gpu.frequencyMhz, 0, " MHz"),
            modifier = Modifier.weight(1f)
        )
        InfoTile(
            label = "Ventilador",
            value = fmt(gpu.fanPercent, 0, "%"),
            modifier = Modifier.weight(1f)
        )
        InfoTile(
            label = "Potencia",
            value = fmt(gpu.powerWatts, 1, " W"),
            modifier = Modifier.weight(1f)
        )
        InfoTile(
            label = if (compactLandscape) "VRAM total" else "Memoria disponible",
            value = fmt(gpu.vramTotalMb, 0, " MB"),
            modifier = Modifier.weight(1f)
        )
    }
}
