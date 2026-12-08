@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package com.neon.pccontrol.ui.screens

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TextFieldColors
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.neon.pccontrol.data.NeonRepository
import com.neon.pccontrol.ui.components.InfoTile
import com.neon.pccontrol.ui.components.NeonCard
import com.neon.pccontrol.ui.components.NeonProgressBar
import com.neon.pccontrol.ui.components.SectionTitle
import com.neon.pccontrol.ui.components.StatusBadge
import com.neon.pccontrol.ui.theme.NeonSurface
import com.neon.pccontrol.ui.theme.NeonSurfaceVariant
import com.neon.pccontrol.ui.theme.NeonPink
import com.neon.pccontrol.ui.theme.NeonRed
import com.neon.pccontrol.ui.theme.NeonText
import com.neon.pccontrol.ui.theme.NeonTextMuted
import com.neon.pccontrol.ui.util.cardColumns
import com.neon.pccontrol.ui.util.fmt
import com.neon.pccontrol.ui.util.fmtInt
import com.neon.pccontrol.ui.util.fmtLong
import com.neon.pccontrol.ui.util.formatUptime
import com.neon.pccontrol.ui.util.isShortHeight
import com.neon.pccontrol.ui.util.isWide
import com.neon.pccontrol.ui.util.screenPadding
import kotlinx.coroutines.launch

private data class PowerAction(val action: String, val label: String, val danger: Boolean)

private val POWER_ACTIONS = listOf(
    PowerAction("shutdown", "Apagar", true),
    PowerAction("restart", "Reiniciar", true),
    PowerAction("sleep", "Suspender", false),
    PowerAction("lock", "Bloquear", false)
)

@Composable
private fun powerColor(action: PowerAction): Color =
    if (action.danger) NeonRed else NeonPink

@Composable
fun SystemScreen(
    repository: NeonRepository,
    snackbarHostState: SnackbarHostState
) {
    val stats by repository.stats.collectAsStateWithLifecycle()
    val connection by repository.connectionState.collectAsStateWithLifecycle()
    val system = stats?.system
    val compactLandscape = isShortHeight() && isWide()

    var pending by remember { mutableStateOf<PowerAction?>(null) }
    var pin by remember { mutableStateOf("") }
    var sending by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()

    fun dismiss() {
        if (!sending) {
            pending = null
            pin = ""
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
            item { SectionTitle("Sistema") }
        }

        item {
            NeonCard(modifier = Modifier.fillMaxWidth(), glowing = true) {
                if (compactLandscape) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Text(
                            text = system?.pcName ?: "PC sin identificar",
                            style = MaterialTheme.typography.labelMedium,
                            color = NeonText,
                            modifier = Modifier.weight(1f),
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        StatusBadge(state = connection)
                    }
                    NeonProgressBar(progress = system?.ramPercent, height = 6.dp)
                } else {
                    Text(
                        text = system?.pcName ?: "PC sin identificar",
                        style = MaterialTheme.typography.titleLarge,
                        color = NeonText,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis
                    )
                    Spacer(Modifier.height(6.dp))
                    Text(
                        text = system?.os ?: "Sistema operativo no disponible",
                        style = MaterialTheme.typography.bodyMedium,
                        color = NeonTextMuted,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis
                    )
                    Spacer(Modifier.height(14.dp))
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(
                            text = "Estado de conexión",
                            style = MaterialTheme.typography.labelMedium,
                            color = NeonTextMuted,
                            modifier = Modifier.weight(1f),
                            maxLines = 1
                        )
                        StatusBadge(state = connection)
                    }
                }
            }
        }

        if (!compactLandscape) {
            item {
                NeonCard {
                    NeonProgressBar(
                        progress = system?.ramPercent,
                        label = "Memoria RAM · ${fmt(system?.ramPercent, 1, "%")}"
                    )
                    Spacer(Modifier.height(16.dp))
                    Row(modifier = Modifier.fillMaxWidth()) {
                        Text(
                            text = "Total",
                            style = MaterialTheme.typography.labelSmall,
                            color = NeonTextMuted,
                            modifier = Modifier.weight(1f),
                            maxLines = 1
                        )
                        Text(
                            text = "En uso",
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
                            text = "${fmt(system?.ramTotalGb)} GB",
                            style = MaterialTheme.typography.labelMedium,
                            color = NeonText,
                            modifier = Modifier.weight(1f),
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Text(
                            text = "${fmt(system?.ramUsedGb)} GB",
                            style = MaterialTheme.typography.labelMedium,
                            color = NeonText,
                            modifier = Modifier.weight(1f),
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Text(
                            text = "${fmt(system?.ramFreeGb)} GB",
                            style = MaterialTheme.typography.labelMedium,
                            color = NeonText,
                            modifier = Modifier.weight(1f),
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }
            }
        }

        item {
            FlowRow(
                modifier = Modifier.fillMaxWidth(),
                maxItemsInEachRow = if (compactLandscape) 5 else cardColumns(),
                horizontalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 12.dp),
                verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 12.dp)
            ) {
                if (compactLandscape) {
                    InfoTile(
                        label = "RAM",
                        value = "${fmt(system?.ramUsedGb, 0)}/${fmt(system?.ramTotalGb, 0)} GB",
                        modifier = Modifier.weight(1f)
                    )
                    InfoTile(
                        label = "Uptime",
                        value = formatUptime(system?.uptimeSeconds),
                        modifier = Modifier.weight(1f)
                    )
                    InfoTile(
                        label = "IP",
                        value = system?.ip ?: "N/D",
                        modifier = Modifier.weight(1f)
                    )
                    InfoTile(
                        label = "SO",
                        value = system?.os ?: "N/D",
                        modifier = Modifier.weight(1f)
                    )
                    InfoTile(
                        label = "Clientes",
                        value = fmtInt(system?.connectedClients),
                        modifier = Modifier.weight(1f)
                    )
                } else {
                    InfoTile(
                        label = "Tiempo encendido",
                        value = formatUptime(system?.uptimeSeconds),
                        modifier = Modifier.weight(1f)
                    )
                    InfoTile(
                        label = "Clientes conectados",
                        value = fmtInt(system?.connectedClients),
                        modifier = Modifier.weight(1f)
                    )
                    InfoTile(
                        label = "Dirección IP",
                        value = system?.ip ?: "N/D",
                        modifier = Modifier.weight(1f)
                    )
                    InfoTile(
                        label = "Versión del servidor",
                        value = stats?.connection?.serverVersion ?: "N/D",
                        modifier = Modifier.weight(1f)
                    )
                    InfoTile(
                        label = "Intervalo de actualización",
                        value = fmt(stats?.connection?.intervalSeconds?.toDouble(), 1, " s"),
                        modifier = Modifier.weight(1f)
                    )
                    InfoTile(
                        label = "Última marca de tiempo",
                        value = fmtLong(stats?.ts),
                        modifier = Modifier.weight(1f)
                    )
                }
            }
        }

        item {
            NeonCard(modifier = Modifier.fillMaxWidth(), accent = NeonRed) {
                if (!compactLandscape) {
                    SectionTitle("Control de energía")
                    Spacer(Modifier.height(8.dp))
                    Text(
                        text = "Todas las acciones requieren el PIN de 6 dígitos del PC.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = NeonTextMuted,
                        maxLines = 3,
                        overflow = TextOverflow.Ellipsis
                    )
                    Spacer(Modifier.height(14.dp))
                }
                // 4 por fila en horizontal / ventana ancha, 2 en móvil.
                FlowRow(
                    modifier = Modifier.fillMaxWidth(),
                    maxItemsInEachRow = if (compactLandscape || isWide()) 4 else 2,
                    horizontalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 10.dp),
                    verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 10.dp)
                ) {
                    POWER_ACTIONS.forEach { action ->
                        PowerButton(
                            label = action.label,
                            color = powerColor(action),
                            onClick = { pending = action },
                            modifier = Modifier.weight(1f),
                            minHeight = if (compactLandscape) 40.dp else 48.dp
                        )
                    }
                }
            }
        }
    }

    pending?.let { action ->
        AlertDialog(
            onDismissRequest = { dismiss() },
            title = {
                Text(
                    text = "Confirmar: ${action.label}",
                    style = MaterialTheme.typography.titleMedium,
                    color = powerColor(action),
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis
                )
            },
            text = {
                Column {
                    Text(
                        text = "Introduce el PIN de 6 dígitos para ${action.label.lowercase()} el PC. " +
                            "No se enviará ninguna orden sin el PIN.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = NeonTextMuted
                    )
                    Spacer(Modifier.height(12.dp))
                    OutlinedTextField(
                        value = pin,
                        onValueChange = { pin = it.filter { char -> char.isDigit() }.take(6) },
                        label = { Text("PIN de 6 dígitos") },
                        placeholder = { Text("123456") },
                        singleLine = true,
                        enabled = !sending,
                        visualTransformation = PasswordVisualTransformation(),
                        keyboardOptions = androidx.compose.foundation.text.KeyboardOptions(
                            keyboardType = KeyboardType.NumberPassword
                        ),
                        colors = powerFieldColors(),
                        modifier = Modifier.fillMaxWidth()
                    )
                }
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        sending = true
                        val enteredPin = pin
                        scope.launch {
                            val result = repository.power(action.action, enteredPin)
                            sending = false
                            pending = null
                            pin = ""
                            result.fold(
                                onSuccess = { response ->
                                    snackbarHostState.showSnackbar(
                                        if (response.ok == true) {
                                            "Orden enviada: ${action.label.lowercase()}"
                                        } else {
                                            "El PC rechazó la orden de ${action.label.lowercase()}"
                                        }
                                    )
                                },
                                onFailure = { error ->
                                    snackbarHostState.showSnackbar(
                                        error.message ?: "No se pudo enviar la orden al PC"
                                    )
                                }
                            )
                        }
                    },
                    enabled = pin.length == 6 && !sending
                ) {
                    Text(text = if (sending) "Enviando…" else "Confirmar", color = powerColor(action))
                }
            },
            dismissButton = {
                TextButton(onClick = { dismiss() }, enabled = !sending) {
                    Text("Cancelar", color = NeonTextMuted)
                }
            },
            containerColor = NeonSurface,
            titleContentColor = NeonText,
            textContentColor = NeonTextMuted
        )
    }
}

@Composable
private fun PowerButton(
    label: String,
    color: Color,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    minHeight: Dp = 48.dp
) {
    Button(
        onClick = onClick,
        modifier = modifier.heightIn(min = minHeight),
        shape = RoundedCornerShape(12.dp),
        colors = ButtonDefaults.buttonColors(
            containerColor = color.copy(alpha = 0.14f),
            contentColor = color,
            disabledContainerColor = NeonSurfaceVariant,
            disabledContentColor = NeonTextMuted
        ),
        border = BorderStroke(1.dp, color.copy(alpha = 0.65f))
    ) {
        Text(text = label, color = NeonText, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Composable
private fun powerFieldColors(): TextFieldColors = OutlinedTextFieldDefaults.colors(
    focusedTextColor = NeonText,
    unfocusedTextColor = NeonText,
    focusedContainerColor = NeonSurfaceVariant,
    unfocusedContainerColor = NeonSurfaceVariant,
    focusedBorderColor = NeonPink,
    unfocusedBorderColor = NeonTextMuted.copy(alpha = 0.45f),
    focusedLabelColor = NeonPink,
    unfocusedLabelColor = NeonTextMuted,
    cursorColor = NeonPink
)
