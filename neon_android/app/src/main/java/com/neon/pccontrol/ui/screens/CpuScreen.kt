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
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.neon.pccontrol.data.CpuInfo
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
import com.neon.pccontrol.ui.theme.NeonText
import com.neon.pccontrol.ui.theme.NeonTextMuted
import com.neon.pccontrol.ui.util.cardColumns
import com.neon.pccontrol.ui.util.fmt
import com.neon.pccontrol.ui.util.fmtInt
import com.neon.pccontrol.ui.util.gaugeSize
import com.neon.pccontrol.ui.util.isShortHeight
import com.neon.pccontrol.ui.util.isWide
import com.neon.pccontrol.ui.util.screenPadding

@Composable
fun CpuScreen(repository: NeonRepository) {
    val stats by repository.stats.collectAsStateWithLifecycle()
    val cpu = stats?.cpu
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
        item { SectionTitle("Procesador") }

        item {
            if (compactLandscape) {
                // Horizontal: medidor a la izquierda y métricas en rejilla a la derecha.
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    NeonCard(modifier = Modifier.width(160.dp), glowing = true) {
                        Text(
                            text = cpu?.name ?: "CPU no detectada",
                            style = MaterialTheme.typography.labelMedium,
                            color = NeonText,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        NeonGauge(
                            value = cpu?.usage,
                            label = "USO DE CPU",
                            color = NeonBlue,
                            modifier = Modifier.fillMaxWidth(),
                            size = gaugeSize()
                        )
                    }
                    CpuInfoTiles(
                        cpu = cpu,
                        compactLandscape = true,
                        modifier = Modifier.weight(1f)
                    )
                }
            } else {
                NeonCard(modifier = Modifier.fillMaxWidth(), glowing = true) {
                    Text(
                        text = cpu?.name ?: "CPU no detectada",
                        style = MaterialTheme.typography.titleMedium,
                        color = NeonText,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis
                    )
                    Spacer(Modifier.height(12.dp))
                    NeonGauge(
                        value = cpu?.usage,
                        label = "USO DE CPU",
                        color = NeonBlue,
                        modifier = Modifier.fillMaxWidth(),
                        size = gaugeSize()
                    )
                }
            }
        }

        if (!compactLandscape) {
            item { CpuInfoTiles(cpu = cpu, compactLandscape = false) }
        }

        item {
            NeonCard {
                SectionTitle("Uso por núcleo")
                val perCore = cpu?.perCore.orEmpty()
                if (perCore.isEmpty()) {
                    if (!compactLandscape) Spacer(Modifier.height(12.dp))
                    Text(
                        text = "Datos por núcleo no disponibles en este equipo",
                        style = if (compactLandscape) {
                            MaterialTheme.typography.labelSmall
                        } else {
                            MaterialTheme.typography.bodyMedium
                        },
                        color = NeonTextMuted,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                } else if (compactLandscape) {
                    FlowRow(
                        modifier = Modifier.fillMaxWidth(),
                        maxItemsInEachRow = 6,
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp)
                    ) {
                        perCore.forEachIndexed { index, usage ->
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = "${index + 1} · ${fmt(usage, 0, "%")}",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = NeonText,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                                NeonProgressBar(progress = usage, height = 6.dp)
                            }
                        }
                    }
                } else {
                    Spacer(Modifier.height(12.dp))
                    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        perCore.forEachIndexed { index, usage ->
                            NeonProgressBar(
                                progress = usage,
                                label = "Núcleo ${index + 1} · ${fmt(usage, 0, "%")}"
                            )
                        }
                    }
                }
            }
        }

        // En horizontal se prioriza que todo quepa: los históricos ya están en la pestaña.
        if (!compactLandscape) {
            item {
                NeonCard {
                    SectionTitle("Historial de uso")
                    Spacer(Modifier.height(12.dp))
                    Sparkline(values = cpu?.history.orEmpty(), color = NeonBlue, height = 100.dp)
                }
            }

            item {
                NeonCard(modifier = Modifier.fillMaxWidth(), accent = NeonAmber) {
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
                                accent = if (selected) NeonBlue else NeonTextMuted,
                                glowing = selected,
                                onClick = { range = key }
                            ) {
                                Text(
                                    text = label,
                                    style = MaterialTheme.typography.labelMedium,
                                    color = if (selected) NeonBlue else NeonText,
                                    maxLines = 1
                                )
                            }
                        }
                    }
                    Spacer(Modifier.height(12.dp))
                    val points = history?.points.orEmpty()
                    val values = points.mapNotNull { it.cpu }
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
                            Sparkline(values = values, color = NeonBlue, height = 100.dp)
                            val temps = points.mapNotNull { it.cpuTemp }
                            if (temps.isNotEmpty()) {
                                Spacer(Modifier.height(8.dp))
                                Text(
                                    text = "Temperatura media · ${fmt(temps.average(), 1, " °C")}",
                                    style = MaterialTheme.typography.labelMedium,
                                    color = NeonAmber,
                                    maxLines = 2,
                                    overflow = TextOverflow.Ellipsis
                                )
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun CpuInfoTiles(
    cpu: CpuInfo?,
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
            value = fmt(cpu?.temperature, 1, " °C"),
            modifier = Modifier.weight(1f),
            accent = NeonAmber,
            valueColor = NeonAmber
        )
        InfoTile(
            label = "Frecuencia",
            value = fmt(cpu?.frequencyGhz, 2, " GHz"),
            modifier = Modifier.weight(1f)
        )
        InfoTile(
            label = if (compactLandscape) "Núcleos" else "Núcleos físicos",
            value = fmtInt(cpu?.coresPhysical),
            modifier = Modifier.weight(1f)
        )
        InfoTile(
            label = "Hilos",
            value = fmtInt(cpu?.threads),
            modifier = Modifier.weight(1f)
        )
        InfoTile(
            label = "Potencia",
            value = fmt(cpu?.powerWatts, 1, " W"),
            modifier = Modifier.weight(1f)
        )
    }
}
