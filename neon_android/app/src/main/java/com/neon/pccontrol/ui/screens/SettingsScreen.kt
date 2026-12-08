@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package com.neon.pccontrol.ui.screens

import android.os.Build
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.FlowRowScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.LinkOff
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TextFieldColors
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.neon.pccontrol.data.DiscoveredDevice
import com.neon.pccontrol.data.NeonRepository
import com.neon.pccontrol.ui.components.NeonButton
import com.neon.pccontrol.ui.components.NeonCard
import com.neon.pccontrol.ui.components.SectionTitle
import com.neon.pccontrol.ui.components.StatusBadge
import com.neon.pccontrol.ui.theme.NeonAmber
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonRed
import com.neon.pccontrol.ui.theme.NeonSurface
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
import kotlin.math.abs

private val themeLabels = listOf("HUD cian", "Rojo neón", "Verde matrix")

@Composable
fun SettingsScreen(
    repository: NeonRepository,
    snackbarHostState: SnackbarHostState,
    firstRun: Boolean = false
) {
    val host by repository.host.collectAsStateWithLifecycle()
    val port by repository.port.collectAsStateWithLifecycle()
    val token by repository.token.collectAsStateWithLifecycle()
    val connection by repository.connectionState.collectAsStateWithLifecycle()
    val interval by repository.interval.collectAsStateWithLifecycle()
    val theme by repository.theme.collectAsStateWithLifecycle()
    val alertsSettings by repository.alertsSettings.collectAsStateWithLifecycle()
    val wifiHost by repository.wifiHost.collectAsStateWithLifecycle()
    val wifiPort by repository.wifiPort.collectAsStateWithLifecycle()
    val compactLandscape = isShortHeight() && isWide()

    var ipText by remember { mutableStateOf(host.orEmpty()) }
    var wifiIpText by remember { mutableStateOf(wifiHost) }
    var portText by remember { mutableStateOf(port.toString()) }
    var pin by remember { mutableStateOf("") }
    var error by remember { mutableStateOf<String?>(null) }
    var searching by remember { mutableStateOf(false) }
    var pairing by remember { mutableStateOf(false) }
    var showUnpairConfirm by remember { mutableStateOf(false) }
    var discovered by remember { mutableStateOf<List<DiscoveredDevice>>(emptyList()) }
    var intervalValue by remember { mutableFloatStateOf(interval) }
    var alertsEnabled by remember { mutableStateOf(alertsSettings?.enabled ?: true) }
    var cpuTempValue by remember {
        mutableFloatStateOf((alertsSettings?.cpuTemp ?: 80.0).toFloat().coerceIn(60f, 100f))
    }
    var diskFreeValue by remember {
        mutableFloatStateOf((alertsSettings?.diskFreePercent ?: 15.0).toFloat().coerceIn(5f, 40f))
    }

    val scope = rememberCoroutineScope()
    val deviceName = remember {
        Build.MODEL?.takeIf { it.isNotBlank() } ?: "Dispositivo Android"
    }

    fun saveAlerts(
        enabled: Boolean = alertsEnabled,
        cpuTemp: Float = cpuTempValue,
        diskFree: Float = diskFreeValue
    ) {
        scope.launch {
            val result = repository.setAlertsSettings(
                enabled = enabled,
                cpuTemp = cpuTemp.toDouble(),
                diskFreePercent = diskFree.toDouble()
            )
            snackbarHostState.showSnackbar(
                if (result.isSuccess) "Preferencias de alertas guardadas"
                else "No se pudieron guardar las alertas"
            )
        }
    }

    // Acciones compartidas por la vista vertical y por la rejilla compacta.
    val onSearch: () -> Unit = {
        error = null
        searching = true
        scope.launch {
            val result = repository.discover()
            discovered = result
            searching = false
            if (result.isEmpty()) {
                error = "No se encontraron equipos. Comprueba la red y que NEON esté en ejecución."
            } else {
                snackbarHostState.showSnackbar("${result.size} equipo(s) encontrado(s)")
            }
        }
    }
    val onUsb: () -> Unit = {
        repository.useUsb()
        ipText = "127.0.0.1"
        portText = "8765"
        error = null
        scope.launch {
            snackbarHostState.showSnackbar(
                "Modo USB activado. Si no conecta, ejecuta conectar_usb.bat en el PC."
            )
        }
    }
    val onSaveWifi: () -> Unit = {
        val backupPort = wifiPort.coerceIn(1, 65535)
        repository.setWifiHost(wifiIpText.trim(), backupPort)
        error = null
        scope.launch {
            snackbarHostState.showSnackbar("Respaldo Wi-Fi guardado: ${wifiIpText.trim()}:$backupPort")
        }
    }
    val onPair: () -> Unit = {
        val parsedPort = portText.trim().toIntOrNull()
        if (ipText.isBlank() || parsedPort == null || parsedPort !in 1..65535) {
            error = "Introduce una dirección IP y un puerto válidos."
        } else {
            val validPort = parsedPort
            pairing = true
            scope.launch {
                val result = repository.pair(
                    ip = ipText.trim(),
                    port = validPort,
                    pin = pin,
                    deviceName = deviceName
                )
                pairing = false
                result.fold(
                    onSuccess = { response ->
                        error = null
                        snackbarHostState.showSnackbar(
                            "Emparejado con ${response.pcName ?: "el PC"}"
                        )
                    },
                    onFailure = { failure ->
                        error = when {
                            failure.message?.contains("401") == true -> "PIN incorrecto. Comprueba el PIN mostrado en el PC."
                            else -> failure.message ?: "No se pudo emparejar. Comprueba la IP y el PIN."
                        }
                    }
                )
            }
        }
    }

    LaunchedEffect(host, port) {
        if (!host.isNullOrBlank()) {
            ipText = host.orEmpty()
            portText = port.toString()
        }
    }
    LaunchedEffect(wifiHost) {
        wifiIpText = wifiHost
    }
    LaunchedEffect(interval) {
        intervalValue = interval
    }
    LaunchedEffect(intervalValue) {
        delay(450)
        if (abs(intervalValue - interval) > 0.01f) {
            repository.setInterval(intervalValue)
        }
    }
    LaunchedEffect(alertsSettings) {
        alertsSettings?.let { settings ->
            alertsEnabled = settings.enabled
            cpuTempValue = settings.cpuTemp.toFloat().coerceIn(60f, 100f)
            diskFreeValue = settings.diskFreePercent.toFloat().coerceIn(5f, 40f)
        }
    }

    LazyColumn(
        modifier = Modifier
            .fillMaxSize()
            .padding(horizontal = screenPadding()),
        contentPadding = PaddingValues(bottom = if (compactLandscape) 8.dp else 24.dp),
        verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 12.dp)
    ) {
        if (firstRun && !compactLandscape) {
            item {
                NeonCard(modifier = Modifier.fillMaxWidth(), accent = NeonAmber, glowing = true) {
                    Text(
                        text = "Configuración inicial",
                        style = MaterialTheme.typography.titleLarge,
                        color = NeonText
                    )
                    Spacer(Modifier.height(6.dp))
                    Text(
                        text = "Busca tu PC en la red o introduce su IP y empareja el PIN que aparece en pantalla.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = NeonTextMuted
                    )
                }
            }
        }

        item { SectionTitle("Conexión", trailing = { StatusBadge(state = connection) }) }

        item {
            NeonCard(modifier = Modifier.fillMaxWidth()) {
                FlowRow(
                    modifier = Modifier.fillMaxWidth(),
                    maxItemsInEachRow = if (compactLandscape) 2 else 1,
                    horizontalArrangement = Arrangement.spacedBy(if (compactLandscape) 8.dp else 10.dp),
                    verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 10.dp)
                ) {
                    OutlinedTextField(
                        value = ipText,
                        onValueChange = { ipText = it },
                        label = { Text(if (compactLandscape) "IP" else "Dirección IP del PC") },
                        placeholder = { Text("192.168.1.10") },
                        singleLine = true,
                        keyboardOptions = androidx.compose.foundation.text.KeyboardOptions(
                            keyboardType = KeyboardType.Uri
                        ),
                        colors = fieldColors(),
                        modifier = Modifier
                            .weight(1f)
                            .heightIn(min = if (compactLandscape) 48.dp else 56.dp)
                    )
                    OutlinedTextField(
                        value = portText,
                        onValueChange = { portText = it },
                        label = { Text("Puerto") },
                        placeholder = { Text("8765") },
                        singleLine = true,
                        keyboardOptions = androidx.compose.foundation.text.KeyboardOptions(
                            keyboardType = KeyboardType.Number
                        ),
                        colors = fieldColors(),
                        modifier = Modifier
                            .weight(1f)
                            .heightIn(min = if (compactLandscape) 48.dp else 56.dp)
                    )
                }
                Spacer(Modifier.height(if (compactLandscape) 6.dp else 12.dp))
                FlowRow(
                    modifier = Modifier.fillMaxWidth(),
                    maxItemsInEachRow = if (compactLandscape) 3 else 1,
                    horizontalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 10.dp),
                    verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 10.dp)
                ) {
                    NeonButton(
                        text = if (compactLandscape) "Buscar" else "Buscar en la red",
                        icon = Icons.Filled.Search,
                        loading = searching,
                        modifier = Modifier.weight(1f),
                        onClick = onSearch
                    )
                    if (compactLandscape) {
                        NeonButton(
                            text = "USB",
                            modifier = Modifier.weight(1f),
                            onClick = onUsb
                        )
                        NeonButton(
                            text = "Emparejar",
                            modifier = Modifier.weight(1f),
                            loading = pairing,
                            enabled = pin.length == 6,
                            onClick = onPair
                        )
                        // En horizontal el respaldo Wi-Fi comparte este FlowRow: sin tarjeta extra.
                        WifiBackupItems(
                            ip = wifiIpText,
                            onIpChange = { wifiIpText = it },
                            onSave = onSaveWifi,
                            compact = true
                        )
                    }
                }
            }
        }

        if (!compactLandscape) {
            item {
                NeonCard(modifier = Modifier.fillMaxWidth(), accent = NeonBlue) {
                    Text(
                        text = "Conexión por USB",
                        style = MaterialTheme.typography.titleMedium,
                        color = NeonText
                    )
                    Spacer(Modifier.height(6.dp))
                    Text(
                        text = "Con el móvil conectado por cable y la depuración USB activada, ejecuta " +
                            "usb\\conectar_usb.bat en el PC y pulsa el botón. Funciona sin Wi-Fi.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = NeonTextMuted
                    )
                    Spacer(Modifier.height(10.dp))
                    FlowRow(
                        modifier = Modifier.fillMaxWidth(),
                        maxItemsInEachRow = 1,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        NeonButton(
                            text = "Usar USB (127.0.0.1)",
                            modifier = Modifier.weight(1f),
                            onClick = onUsb
                        )
                    }
                }
            }
        }

        if (!compactLandscape) {
            item {
                NeonCard(modifier = Modifier.fillMaxWidth(), accent = NeonBlue) {
                    Text(
                        text = "Respaldo Wi-Fi",
                        style = MaterialTheme.typography.titleMedium,
                        color = NeonText
                    )
                    Spacer(Modifier.height(6.dp))
                    FlowRow(
                        modifier = Modifier.fillMaxWidth(),
                        maxItemsInEachRow = 1,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        WifiBackupItems(
                            ip = wifiIpText,
                            onIpChange = { wifiIpText = it },
                            onSave = onSaveWifi,
                            compact = false
                        )
                    }
                    Spacer(Modifier.height(8.dp))
                    Text(
                        text = "Si falla el USB, la app usa esta IP automáticamente.",
                        style = MaterialTheme.typography.labelSmall,
                        color = NeonTextMuted
                    )
                }
            }
        }

        if (discovered.isNotEmpty()) {
            item { SectionTitle("Equipos encontrados") }
            items(discovered.size) { index ->
                val device = discovered[index]
                NeonCard(
                    modifier = Modifier.fillMaxWidth(),
                    glowing = device.ip == host,
                    onClick = {
                        repository.setServer(device.ip, device.port)
                        ipText = device.ip
                        portText = device.port.toString()
                        error = null
                        scope.launch {
                            snackbarHostState.showSnackbar("PC seleccionado: ${device.name}")
                        }
                    }
                ) {
                    Text(
                        text = device.name,
                        style = if (compactLandscape) {
                            MaterialTheme.typography.labelMedium
                        } else {
                            MaterialTheme.typography.titleMedium
                        },
                        color = NeonText,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        text = "${device.ip}:${device.port}" +
                            (device.version?.let { " · v$it" } ?: "") +
                            (if (device.pinRequired) " · Requiere PIN" else ""),
                        style = MaterialTheme.typography.labelSmall,
                        color = NeonTextMuted,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                }
            }
        }

        item { SectionTitle("Emparejamiento") }

        item {
            NeonCard(modifier = Modifier.fillMaxWidth()) {
                OutlinedTextField(
                    value = pin,
                    onValueChange = { value ->
                        pin = value.filter { it.isDigit() }.take(6)
                        error = null
                    },
                    label = { Text("PIN de 6 dígitos") },
                    placeholder = { Text("123456") },
                    singleLine = true,
                    visualTransformation = PasswordVisualTransformation(),
                    keyboardOptions = androidx.compose.foundation.text.KeyboardOptions(
                        keyboardType = KeyboardType.NumberPassword
                    ),
                    colors = fieldColors(),
                    modifier = Modifier
                        .fillMaxWidth()
                        .heightIn(min = if (compactLandscape) 48.dp else 56.dp)
                )
                if (!compactLandscape) {
                    Spacer(Modifier.height(12.dp))
                    FlowRow(
                        modifier = Modifier.fillMaxWidth(),
                        maxItemsInEachRow = 1,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        NeonButton(
                            text = "Emparejar",
                            modifier = Modifier.weight(1f),
                            loading = pairing,
                            enabled = pin.length == 6,
                            onClick = onPair
                        )
                    }
                }

                if (token != null) {
                    Spacer(Modifier.height(if (compactLandscape) 6.dp else 16.dp))
                    Text(
                        text = "Sesión activa · ${token.orEmpty().take(6)}••••••",
                        style = MaterialTheme.typography.labelMedium,
                        color = NeonBlue,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                    Spacer(Modifier.height(if (compactLandscape) 6.dp else 10.dp))
                    SessionActions(
                        onReconnect = {
                            repository.connect()
                            scope.launch { snackbarHostState.showSnackbar("Reconectando con el PC…") }
                        },
                        onUnpair = { showUnpairConfirm = true }
                    )
                }

                error?.let { message ->
                    Spacer(Modifier.height(if (compactLandscape) 6.dp else 12.dp))
                    Text(
                        text = message,
                        style = if (compactLandscape) {
                            MaterialTheme.typography.labelSmall
                        } else {
                            MaterialTheme.typography.bodyMedium
                        },
                        color = NeonRed,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis
                    )
                }
            }
        }

        item { SectionTitle("Actualización") }

        item {
            NeonCard(modifier = Modifier.fillMaxWidth()) {
                Text(
                    text = "Intervalo · ${fmtInterval(intervalValue)}",
                    style = if (compactLandscape) {
                        MaterialTheme.typography.labelMedium
                    } else {
                        MaterialTheme.typography.titleMedium
                    },
                    color = NeonText,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                Slider(
                    value = intervalValue,
                    onValueChange = { intervalValue = it },
                    valueRange = 0.5f..10f,
                    steps = 18,
                    modifier = Modifier
                        .fillMaxWidth()
                        .heightIn(min = if (compactLandscape) 32.dp else 48.dp),
                    colors = SliderDefaults.colors(
                        thumbColor = NeonBlue,
                        activeTrackColor = NeonBlue,
                        inactiveTrackColor = NeonSurfaceVariant
                    )
                )
                if (!compactLandscape) {
                    Text(
                        text = "El cambio se envía al servidor automáticamente.",
                        style = MaterialTheme.typography.labelSmall,
                        color = NeonTextMuted
                    )
                }
            }
        }

        item { SectionTitle("Alertas") }

        item {
            NeonCard(modifier = Modifier.fillMaxWidth(), accent = NeonAmber) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = if (compactLandscape) "Alertas" else "Alertas en el móvil",
                            style = if (compactLandscape) {
                                MaterialTheme.typography.labelMedium
                            } else {
                                MaterialTheme.typography.titleMedium
                            },
                            color = NeonText,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Spacer(Modifier.height(4.dp))
                        Text(
                            text = if (alertsEnabled) "Avisos activados" else "Avisos desactivados",
                            style = MaterialTheme.typography.labelSmall,
                            color = if (alertsEnabled) NeonAmber else NeonTextMuted,
                            maxLines = 1
                        )
                    }
                    Spacer(Modifier.width(10.dp))
                    Switch(
                        checked = alertsEnabled,
                        onCheckedChange = { enabled ->
                            alertsEnabled = enabled
                            saveAlerts(enabled = enabled)
                        },
                        colors = SwitchDefaults.colors(
                            checkedThumbColor = NeonAmber,
                            checkedTrackColor = NeonAmber.copy(alpha = 0.45f),
                            uncheckedThumbColor = NeonTextMuted,
                            uncheckedTrackColor = NeonSurfaceVariant
                        )
                    )
                }
                Spacer(Modifier.height(if (compactLandscape) 8.dp else 16.dp))
                FlowRow(
                    modifier = Modifier.fillMaxWidth(),
                    maxItemsInEachRow = if (compactLandscape || isWide()) 2 else 1,
                    horizontalArrangement = Arrangement.spacedBy(if (compactLandscape) 8.dp else 12.dp),
                    verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 12.dp)
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = if (compactLandscape) {
                                "CPU ${fmt(cpuTempValue.toDouble(), 0, " °C")}"
                            } else {
                                "Temperatura CPU · ${fmt(cpuTempValue.toDouble(), 0, " °C")}"
                            },
                            style = if (compactLandscape) {
                                MaterialTheme.typography.labelSmall
                            } else {
                                MaterialTheme.typography.labelLarge
                            },
                            color = NeonAmber,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Slider(
                            value = cpuTempValue,
                            onValueChange = { cpuTempValue = it },
                            onValueChangeFinished = { saveAlerts() },
                            valueRange = 60f..100f,
                            steps = 39,
                            modifier = Modifier
                                .fillMaxWidth()
                                .heightIn(min = if (compactLandscape) 32.dp else 48.dp),
                            colors = SliderDefaults.colors(
                                thumbColor = NeonAmber,
                                activeTrackColor = NeonAmber,
                                inactiveTrackColor = NeonSurfaceVariant
                            )
                        )
                    }
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = if (compactLandscape) {
                                "Libre ${fmt(diskFreeValue.toDouble(), 0, " %")}"
                            } else {
                                "Espacio libre · ${fmt(diskFreeValue.toDouble(), 0, " %")}"
                            },
                            style = if (compactLandscape) {
                                MaterialTheme.typography.labelSmall
                            } else {
                                MaterialTheme.typography.labelLarge
                            },
                            color = NeonAmber,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Slider(
                            value = diskFreeValue,
                            onValueChange = { diskFreeValue = it },
                            onValueChangeFinished = { saveAlerts() },
                            valueRange = 5f..40f,
                            steps = 34,
                            modifier = Modifier
                                .fillMaxWidth()
                                .heightIn(min = if (compactLandscape) 32.dp else 48.dp),
                            colors = SliderDefaults.colors(
                                thumbColor = NeonAmber,
                                activeTrackColor = NeonAmber,
                                inactiveTrackColor = NeonSurfaceVariant
                            )
                        )
                    }
                }
                if (!compactLandscape) {
                    Spacer(Modifier.height(8.dp))
                    Text(
                        text = "Los cambios se guardan al soltar cada control.",
                        style = MaterialTheme.typography.labelSmall,
                        color = NeonTextMuted
                    )
                }
            }
        }

        item { SectionTitle("Tema visual") }

        item {
            Column(modifier = Modifier.fillMaxWidth()) {
                FlowRow(
                    modifier = Modifier.fillMaxWidth(),
                    maxItemsInEachRow = if (compactLandscape) 3 else cardColumns(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 8.dp)
                ) {
                    themeLabels.forEachIndexed { index, label ->
                        val selected = theme == index
                        NeonCard(
                            modifier = Modifier.weight(1f),
                            accent = if (selected) NeonBlue else NeonTextMuted,
                            glowing = selected,
                            onClick = {
                                repository.setTheme(index)
                                scope.launch {
                                    snackbarHostState.showSnackbar("Tema aplicado: $label")
                                }
                            }
                        ) {
                            Text(
                                text = label,
                                style = MaterialTheme.typography.labelMedium,
                                color = if (selected) NeonBlue else NeonText,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            if (!compactLandscape) {
                                Spacer(Modifier.height(4.dp))
                                Text(
                                    text = if (selected) "Activo" else "Seleccionar",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = if (selected) NeonBlue else NeonTextMuted,
                                    maxLines = 1
                                )
                            }
                        }
                    }
                }
                if (!compactLandscape) {
                    Spacer(Modifier.height(8.dp))
                    Text(
                        text = "El tema se aplica al instante y se conserva al reiniciar la app.",
                        style = MaterialTheme.typography.labelSmall,
                        color = NeonTextMuted
                    )
                }
            }
        }

        if (!compactLandscape) {
            item { SectionTitle("Acerca de") }

            item {
                NeonCard(modifier = Modifier.fillMaxWidth()) {
                    Text("NEON PC CONTROL", style = MaterialTheme.typography.titleMedium, color = NeonText)
                    Spacer(Modifier.height(4.dp))
                    Text(
                        text = "Cliente Android 1.0 · API v1 · Control en tiempo real mediante WebSocket y REST.",
                        style = MaterialTheme.typography.bodyMedium,
                        color = NeonTextMuted
                    )
                    Spacer(Modifier.height(8.dp))
                    Surface(
                        shape = RoundedCornerShape(20.dp),
                        color = NeonBlue.copy(alpha = 0.10f)
                    ) {
                        Text(
                            text = "Dispositivo: $deviceName",
                            style = MaterialTheme.typography.labelSmall,
                            color = NeonBlue,
                            modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp),
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }
            }
        }
    }

    if (showUnpairConfirm) {
        AlertDialog(
            onDismissRequest = { showUnpairConfirm = false },
            title = { Text("Desvincular PC") },
            text = { Text("Se borrará el emparejamiento guardado. Tendrás que introducir el PIN de nuevo.") },
            confirmButton = {
                TextButton(onClick = {
                    repository.unpair()
                    pin = ""
                    showUnpairConfirm = false
                    scope.launch { snackbarHostState.showSnackbar("PC desvinculado") }
                }) { Text("Desvincular") }
            },
            dismissButton = {
                TextButton(onClick = { showUnpairConfirm = false }) { Text("Cancelar") }
            }
        )
    }
}

@Composable
private fun SessionActions(onReconnect: () -> Unit, onUnpair: () -> Unit) {
    FlowRow(
        modifier = Modifier.fillMaxWidth(),
        maxItemsInEachRow = 2,
        horizontalArrangement = Arrangement.spacedBy(10.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        NeonButton(
            text = "Reconectar",
            icon = Icons.Filled.Refresh,
            modifier = Modifier.weight(1f),
            onClick = onReconnect
        )
        NeonButton(
            text = "Desvincular",
            icon = Icons.Filled.LinkOff,
            danger = true,
            modifier = Modifier.weight(1f),
            onClick = onUnpair
        )
    }
}

/** Controles del respaldo Wi-Fi; se insertan en el FlowRow de conexión o en su propia tarjeta. */
@Composable
private fun FlowRowScope.WifiBackupItems(
    ip: String,
    onIpChange: (String) -> Unit,
    onSave: () -> Unit,
    compact: Boolean
) {
    OutlinedTextField(
        value = ip,
        onValueChange = onIpChange,
        label = { Text(if (compact) "IP respaldo" else "IP Wi-Fi de respaldo") },
        placeholder = { Text("192.168.1.8") },
        singleLine = true,
        keyboardOptions = androidx.compose.foundation.text.KeyboardOptions(
            keyboardType = KeyboardType.Uri
        ),
        colors = fieldColors(),
        modifier = Modifier
            .weight(1f)
            .heightIn(min = if (compact) 48.dp else 56.dp)
    )
    NeonButton(
        text = if (compact) "Guardar" else "Guardar respaldo",
        modifier = Modifier.weight(1f),
        onClick = onSave
    )
}

@Composable
private fun fieldColors(): TextFieldColors = OutlinedTextFieldDefaults.colors(
    focusedTextColor = NeonText,
    unfocusedTextColor = NeonText,
    focusedContainerColor = NeonSurface,
    unfocusedContainerColor = NeonSurface,
    focusedBorderColor = NeonBlue,
    unfocusedBorderColor = NeonTextMuted.copy(alpha = 0.45f),
    focusedLabelColor = NeonBlue,
    unfocusedLabelColor = NeonTextMuted,
    cursorColor = NeonBlue
)

private fun fmtInterval(value: Float): String = String.format(java.util.Locale.US, "%.1f", value) + " s"
