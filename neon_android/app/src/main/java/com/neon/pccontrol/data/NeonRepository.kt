package com.neon.pccontrol.data

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.SharedPreferences
import android.content.pm.PackageManager
import android.os.Build
import android.util.Log
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import com.google.gson.Gson
import com.neon.pccontrol.R
import com.neon.pccontrol.ui.theme.NeonPalette
import com.google.gson.JsonObject
import com.google.gson.JsonParser
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.TimeoutCancellationException
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlinx.coroutines.withTimeout
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetAddress
import java.net.SocketTimeoutException
import java.util.concurrent.atomic.AtomicInteger

/**
 * Único punto de acceso a los datos del PC: emparejamiento, descubrimiento UDP,
 * WebSocket en tiempo real con reconexión exponencial y respaldo REST.
 */
object NeonRepository {
    private const val PREFS_NAME = "neon_prefs"
    private const val KEY_HOST = "pc_host"
    private const val KEY_PORT = "pc_port"
    private const val KEY_TOKEN = "auth_token"
    private const val KEY_WIFI_HOST = "wifi_host"
    private const val KEY_WIFI_PORT = "wifi_port"
    private const val KEY_INTERVAL = "refresh_interval"
    private const val KEY_THEME = "theme"
    private const val ALERTS_CHANNEL_ID = "NEON alerts"

    private const val DEFAULT_WIFI_HOST = "192.168.1.8"
    private const val DEFAULT_WIFI_PORT = 8765

    private var preferences: SharedPreferences? = null
    private var appContext: Context? = null
    private val gson = Gson()
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    private val api = ApiClient.create({ _token.value }, { currentAddress() })
    private val webSocketClient = ApiClient.webSocketClient()

    private val _host = MutableStateFlow<String?>(null)
    val host: StateFlow<String?> = _host.asStateFlow()

    private val _port = MutableStateFlow(8765)
    val port: StateFlow<Int> = _port.asStateFlow()

    /** Dirección Wi-Fi de respaldo, independiente de la principal (USB o LAN). */
    private val _wifiHost = MutableStateFlow(DEFAULT_WIFI_HOST)
    val wifiHost: StateFlow<String> = _wifiHost.asStateFlow()

    private val _wifiPort = MutableStateFlow(DEFAULT_WIFI_PORT)
    val wifiPort: StateFlow<Int> = _wifiPort.asStateFlow()

    /** "USB" para 127.0.0.1/localhost, "Wi-Fi" para cualquier otra dirección activa. */
    val activeTransport: StateFlow<String> = _host
        .map { it.transportLabel() }
        .stateIn(scope, SharingStarted.Eagerly, "USB")

    private val _token = MutableStateFlow<String?>(null)
    val token: StateFlow<String?> = _token.asStateFlow()

    val paired: StateFlow<Boolean> = _token
        .map { !it.isNullOrBlank() }
        .stateIn(scope, SharingStarted.Eagerly, false)

    private val _connection = MutableStateFlow(ConnectionState())
    val connectionState: StateFlow<ConnectionState> = _connection.asStateFlow()

    private val _stats = MutableStateFlow<StatsFrame?>(null)
    val stats: StateFlow<StatsFrame?> = _stats.asStateFlow()

    private val _alerts = MutableStateFlow<List<AlertInfo>>(emptyList())
    /** Alertas activas del servidor, sincronizadas con la última trama `stats`. */
    val alerts: StateFlow<List<AlertInfo>> = _alerts.asStateFlow()

    private val _alertsSettings = MutableStateFlow<AlertsSettings?>(null)
    val alertsSettings: StateFlow<AlertsSettings?> = _alertsSettings.asStateFlow()

    /** Ids ya notificados; se liberan cuando la alerta desaparece para poder avisar de nuevo. */
    private val notifiedAlertIds = mutableSetOf<String>()

    private val _interval = MutableStateFlow(1.0f)
    val interval: StateFlow<Float> = _interval.asStateFlow()

    private val _theme = MutableStateFlow(0)
    val theme: StateFlow<Int> = _theme.asStateFlow()

    private val _lastError = MutableStateFlow<String?>(null)
    val lastError: StateFlow<String?> = _lastError.asStateFlow()

    private var reconnectJob: Job? = null
    private var fallbackJob: Job? = null
    private var activeSocket: WebSocket? = null

    /**
     * Dirección elegida por el usuario. Se mantiene aunque el respaldo Wi-Fi pase a ser el
     * transporte activo para que la reconexión siempre pueda volver a intentar la principal.
     */
    private var preferredAddress: ServerAddress? = null

    /** Generación de intentos: invalida los callbacks de un WebSocket ya abandonado. */
    private val attemptCounter = AtomicInteger(0)

    fun initialize(context: Context) {
        if (preferences != null) return
        appContext = context.applicationContext
        preferences = appContext?.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val stored = preferences ?: return
        _host.value = stored.getString(KEY_HOST, null)?.takeIf { it.isNotBlank() }
        _port.value = stored.getInt(KEY_PORT, 8765)
        _wifiHost.value = stored.getString(KEY_WIFI_HOST, DEFAULT_WIFI_HOST)
            ?.trim()?.removeSuffix("/")?.takeIf { it.isNotBlank() } ?: DEFAULT_WIFI_HOST
        _wifiPort.value = stored.getInt(KEY_WIFI_PORT, DEFAULT_WIFI_PORT).coerceIn(1, 65535)
        _token.value = stored.getString(KEY_TOKEN, null)?.takeIf { it.isNotBlank() }
        preferredAddress = currentAddress()
        _interval.value = stored.getFloat(KEY_INTERVAL, 1.0f)
        // Se aplica antes de que se componga la interfaz para evitar un parpadeo.
        _theme.value = stored.getInt(KEY_THEME, 0).coerceIn(0, 2)
        NeonPalette.apply(_theme.value)
        // `paired` se deriva con stateIn y puede no haberse actualizado todavía;
        // usar el valor directo evita que la primera conexión no se inicie.
        if (!_token.value.isNullOrBlank() && currentAddress() != null) startBackgroundWork()
        refreshAlertsSettings()
    }

    fun isInitialized(): Boolean = preferences != null

    /** Carga los umbrales en segundo plano; mientras tanto la interfaz usa valores por defecto. */
    private fun refreshAlertsSettings() {
        scope.launch {
            runCatching { _alertsSettings.value = api.alertsSettings() }
                .onFailure { Log.w("NEON_ALERTS", "No se pudieron cargar los umbrales", it) }
        }
    }

    /**
     * Punto único de actualización de métricas: publica las alertas activas y lanza
     * una notificación sólo para los ids que aún no se han avisado.
     */
    private fun updateStats(frame: StatsFrame?) {
        val current = frame?.alerts.orEmpty()
        _stats.value = frame
        synchronized(notifiedAlertIds) {
            val activeIds = current.mapNotNull { it.id }.toSet()
            notifiedAlertIds.retainAll { it in activeIds }
            current.forEach { alert ->
                val id = alert.id
                if (id != null && notifiedAlertIds.add(id)) notifyAlert(alert)
            }
        }
        _alerts.value = current
    }

    private fun notifyAlert(alert: AlertInfo) {
        val context = appContext ?: return
        try {
            val manager = NotificationManagerCompat.from(context)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                val channel = NotificationChannel(
                    ALERTS_CHANNEL_ID,
                    ALERTS_CHANNEL_ID,
                    NotificationManager.IMPORTANCE_HIGH
                )
                manager.createNotificationChannel(channel)
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
                ContextCompat.checkSelfPermission(
                    context,
                    Manifest.permission.POST_NOTIFICATIONS
                ) != PackageManager.PERMISSION_GRANTED
            ) {
                return
            }
            val notification = NotificationCompat.Builder(context, ALERTS_CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_launcher)
                .setContentTitle(alert.title?.takeIf { it.isNotBlank() } ?: "Alerta NEON")
                .setContentText(alert.message.orEmpty())
                .setPriority(NotificationCompat.PRIORITY_HIGH)
                .setCategory(Notification.CATEGORY_ALARM)
                .setAutoCancel(true)
                .build()
            @Suppress("MissingPermission")
            val notificationId = (alert.id ?: alert.title ?: alert.message ?: "alert").hashCode()
            manager.notify(notificationId, notification)
        } catch (error: Exception) {
            // Nunca se interrumpe el flujo de métricas por un fallo de notificación.
            Log.w("NEON_ALERTS", "No se pudo publicar la notificación: ${error.message}", error)
        }
    }

    private fun currentAddress(): ServerAddress? =
        _host.value?.takeIf { it.isNotBlank() }?.let { ServerAddress(it, _port.value) }

    /** Cambia el PC objetivo. Si la dirección cambia, la sesión anterior deja de ser válida. */
    fun setServer(ip: String, port: Int, keepToken: Boolean = false) {
        val normalized = ip.trim().removeSuffix("/")
        val changed = normalized != _host.value || port != _port.value
        _host.value = normalized.ifBlank { null }
        _port.value = port.coerceIn(1, 65535)
        preferredAddress = currentAddress()
        preferences?.edit()
            ?.putString(KEY_HOST, _host.value)
            ?.putInt(KEY_PORT, _port.value)
            ?.apply()

        if (changed) {
            if (!keepToken) {
                preferences?.edit()?.remove(KEY_TOKEN)?.apply()
                _token.value = null
                updateStats(null)
            }
            disconnect()
        }
    }

    /**
     * Guarda la dirección Wi-Fi de respaldo. Normaliza la IP y conserva el token: el
     * emparejamiento pertenece al mismo PC, se alcance por USB o por Wi-Fi.
     */
    fun setWifiHost(ip: String, port: Int) {
        val previousWifi = ServerAddress(_wifiHost.value, _wifiPort.value)
        val normalized = ip.trim().removeSuffix("/")
        val host = normalized.ifBlank { DEFAULT_WIFI_HOST }
        val validPort = port.coerceIn(1, 65535)
        _wifiHost.value = host
        _wifiPort.value = validPort
        preferences?.edit()
            ?.putString(KEY_WIFI_HOST, host)
            ?.putInt(KEY_WIFI_PORT, validPort)
            ?.apply()

        // Si el respaldo era el transporte activo (o no hay conexión), se reevalúan candidatas.
        val wifiWasActive = currentAddress() == previousWifi
        if (!_token.value.isNullOrBlank() &&
            (_connection.value.status != ConnectionStatus.CONNECTED || wifiWasActive)
        ) {
            connect()
        }
    }

    /**
     * Direcciones a probar en orden: la principal (USB o la elegida al emparejar) y la Wi-Fi
     * de respaldo si es distinta. [preferredAddress] se conserva cuando el respaldo toma el
     * control, de modo que la reconexión nunca quede atrapada en una sola dirección.
     */
    fun candidates(): List<ServerAddress> {
        val primary = preferredAddress ?: currentAddress()
        val wifi = ServerAddress(_wifiHost.value, _wifiPort.value)
        return listOfNotNull(primary, wifi).distinct()
    }

    /** Fija la dirección que responde como activa (REST y badge), sin tocar el token. */
    private fun activate(address: ServerAddress) {
        _host.value = address.host
        _port.value = address.port
        preferences?.edit()
            ?.putString(KEY_HOST, address.host)
            ?.putInt(KEY_PORT, address.port)
            ?.apply()
    }

    /**
     * Transporte USB: con `adb reverse tcp:8765 tcp:8765` ejecutado en el PC,
     * el móvil alcanza el servidor en 127.0.0.1 aunque no haya Wi-Fi.
     * El token se conserva porque el servidor es el mismo.
     */
    fun useUsb() {
        setServer("127.0.0.1", 8765, keepToken = true)
        if (_token.value != null && currentAddress() != null) connect()
    }

    suspend fun pair(
        ip: String,
        port: Int,
        pin: String,
        deviceName: String
    ): Result<PairResponse> = withContext(Dispatchers.IO) {
        runCatching {
            _lastError.value = null
            setServer(ip, port)
            val response = api.pair(PairRequest(pin, deviceName))
            val newToken = response.token?.takeIf { it.isNotBlank() }
                ?: error("El servidor no devolvió un token válido")
            preferences?.edit()?.putString(KEY_TOKEN, newToken)?.apply()
            _token.value = newToken
            startBackgroundWork()
            runCatching { refresh() }
            response
        }.onFailure { error ->
            _lastError.value = error.message ?: "No se pudo emparejar con el PC"
        }
    }

    fun unpair() {
        disconnect()
        preferences?.edit()?.remove(KEY_TOKEN)?.apply()
        _token.value = null
        updateStats(null)
        _lastError.value = null
        _connection.value = ConnectionState()
    }

    private fun startBackgroundWork() {
        if (fallbackJob?.isActive != true) {
            fallbackJob = scope.launch {
                while (isActive) {
                    if (paired.value && currentAddress() != null &&
                        _connection.value.status != ConnectionStatus.CONNECTED
                    ) {
                        refresh()
                    }
                    delay((_interval.value.coerceAtLeast(0.5f) * 1000f).toLong().coerceAtLeast(1000L))
                }
            }
        }
        refreshAlertsSettings()
        connect()
    }

    /**
     * Abre (o reabre) el WebSocket probando [candidates] en orden. Si una dirección abre,
     * pasa a ser la activa (REST incluido); si todas fallan, espera el backoff exponencial y
     * vuelve a empezar por la principal para no quedar atrapado en un solo host.
     */
    fun connect() {
        val accessToken = _token.value ?: return
        if (candidates().isEmpty()) return

        reconnectJob?.cancel()
        activeSocket?.cancel()
        activeSocket = null
        attemptCounter.incrementAndGet()

        reconnectJob = scope.launch {
            var retryMs = 1_000L
            while (isActive) {
                val addresses = candidates()
                if (addresses.isEmpty()) break
                var openedAny = false

                for (address in addresses) {
                    if (!isActive) return@launch
                    if (_connection.value.status == ConnectionStatus.AUTH_ERROR) return@launch

                    _connection.value = ConnectionState(
                        ConnectionStatus.CONNECTING,
                        "Conectando con ${address.host}…"
                    )
                    val opened = CompletableDeferred<Boolean>()
                    val closed = CompletableDeferred<Unit>()
                    val attemptId = attemptCounter.incrementAndGet()
                    val webSocket: WebSocket

                    try {
                        val url = "ws://${address.host}:${address.port}/ws?token=$accessToken"
                        webSocket = webSocketClient.newWebSocket(
                            Request.Builder().url(url).build(),
                            SocketListener(address, attemptId, opened, closed, ::activate)
                        )
                    } catch (error: Exception) {
                        Log.e("NEON_WS", "Error al crear WebSocket para ${address.host}", error)
                        attemptCounter.incrementAndGet()
                        _connection.value = ConnectionState(
                            ConnectionStatus.DISCONNECTED,
                            error.message ?: "No se pudo abrir la conexión"
                        )
                        continue
                    }

                    activeSocket = webSocket
                    val didOpen = try {
                        withTimeout(8_000L) { opened.await() }
                    } catch (_: TimeoutCancellationException) {
                        false
                    }

                    if (!didOpen) {
                        // Se libera la candidata fallida y se pasa a la siguiente.
                        attemptCounter.incrementAndGet()
                        webSocket.cancel()
                        closed.complete(Unit)
                        activeSocket = null
                        continue
                    }

                    openedAny = true
                    val pingJob = launch {
                        while (isActive && !closed.isCompleted) {
                            delay(20_000L)
                            if (!closed.isCompleted) webSocket.send("{\"type\":\"ping\"}")
                        }
                    }
                    closed.await()
                    pingJob.cancel()
                    attemptCounter.incrementAndGet()
                    activeSocket = null
                    break
                }

                if (_connection.value.status == ConnectionStatus.AUTH_ERROR) break
                _connection.value = ConnectionState(
                    ConnectionStatus.DISCONNECTED,
                    if (openedAny) "Reconectando en ${retryMs / 1000} s…"
                    else "Sin conexión. Reintentando en ${retryMs / 1000} s…"
                )
                delay(retryMs)
                retryMs = (retryMs * 2).coerceAtMost(30_000L)
            }
        }
    }

    fun disconnect() {
        attemptCounter.incrementAndGet()
        reconnectJob?.cancel()
        reconnectJob = null
        activeSocket?.close(1000, "Desconectado por el usuario")
        activeSocket?.cancel()
        activeSocket = null
        _connection.value = ConnectionState(ConnectionStatus.DISCONNECTED, "Desconectado")
    }

    suspend fun refresh(): Result<StatsFrame> = withContext(Dispatchers.IO) {
        runCatching {
            val frame = api.overview()
            updateStats(frame)
            frame
        }
    }

    /** Envía una orden de energía al PC; el PIN nunca se envía sin confirmación previa en la UI. */
    suspend fun power(action: String, pin: String): Result<OkResponse> =
        runCommand { api.power(PowerRequest(action, pin)) }

    suspend fun history(range: String): Result<HistoryResponse> = withContext(Dispatchers.IO) {
        runCatching { api.history(range) }
            .onFailure { error ->
                _lastError.value = error.message ?: "No se pudo cargar el histórico"
            }
    }

    /** Guarda los umbrales de alertas y mantiene la configuración local actualizada. */
    suspend fun setAlertsSettings(
        enabled: Boolean,
        cpuTemp: Double,
        diskFreePercent: Double
    ): Result<AlertsSettings> = withContext(Dispatchers.IO) {
        runCatching {
            val request = AlertsSettings(
                enabled = enabled,
                cpuTemp = cpuTemp.coerceIn(0.0, 200.0),
                diskFreePercent = diskFreePercent.coerceIn(0.0, 100.0)
            )
            val saved = api.saveAlertsSettings(request)
            _alertsSettings.value = saved
            saved
        }.onFailure { error ->
            _lastError.value = error.message ?: "No se pudieron guardar las alertas"
        }
    }

    suspend fun setAudioDevice(deviceId: String): Result<OkResponse> =
        runCommand { api.setAudioDevice(DeviceRequest(deviceId)) }

    suspend fun setVolume(level: Int): Result<OkResponse> =
        runCommand { api.setVolume(VolumeRequest(level.coerceIn(0, 100))) }

    suspend fun setMute(mute: Boolean): Result<OkResponse> =
        runCommand { api.setMute(MuteRequest(mute)) }

    suspend fun openDrive(path: String): Result<OkResponse> =
        runCommand { api.openDrive(OpenDriveRequest(path)) }

    suspend fun setInterval(seconds: Float): Result<OkResponse> {
        val value = seconds.coerceIn(0.5f, 10f)
        val result = runCommand { api.setInterval(IntervalRequest(value.toDouble())) }
        if (result.isSuccess) {
            _interval.value = value
            preferences?.edit()?.putFloat(KEY_INTERVAL, value)?.apply()
        }
        return result
    }

    /** Cambia la paleta visual (0 = HUD cian, 1 = rojo neón, 2 = verde matrix). */
    fun setTheme(index: Int) {
        val value = index.coerceIn(0, 2)
        _theme.value = value
        preferences?.edit()?.putInt(KEY_THEME, value)?.apply()
        NeonPalette.apply(value)
    }

    private suspend fun runCommand(call: suspend () -> OkResponse): Result<OkResponse> =
        withContext(Dispatchers.IO) {
            runCatching {
                val response = call()
                runCatching { refresh() }
                response
            }.onFailure { error ->
                _lastError.value = error.message ?: "No se pudo enviar el comando al PC"
            }
        }

    /** Descubrimiento UDP: emite NEON_DISCOVER y escucha respuestas durante ~2 s. */
    suspend fun discover(timeoutMs: Long = 2_500L): List<DiscoveredDevice> =
        withContext(Dispatchers.IO) {
            val socket = DatagramSocket().apply {
                broadcast = true
                soTimeout = 350
            }
            val found = LinkedHashMap<String, DiscoveredDevice>()
            try {
                val payload = "NEON_DISCOVER".toByteArray(Charsets.US_ASCII)
                socket.send(
                    DatagramPacket(
                        payload,
                        payload.size,
                        InetAddress.getByName("255.255.255.255"),
                        8766
                    )
                )
                val deadline = System.currentTimeMillis() + timeoutMs
                while (System.currentTimeMillis() < deadline) {
                    try {
                        val buffer = ByteArray(2048)
                        val packet = DatagramPacket(buffer, buffer.size)
                        socket.receive(packet)
                        val text = String(packet.data, packet.offset, packet.length, Charsets.UTF_8)
                        val json = JsonParser.parseString(text).asJsonObject
                        val ip = json.stringField("ip").ifBlank {
                            packet.address?.hostAddress.orEmpty()
                        }
                        if (ip.isNotBlank()) {
                            found[ip] = DiscoveredDevice(
                                name = json.stringField("name").ifBlank { "PC NEON" },
                                ip = ip,
                                port = json.intField("port") ?: 8765,
                                version = json.stringField("version").ifBlank { null },
                                pinRequired = json.boolField("pinRequired") ?: true
                            )
                        }
                    } catch (_: SocketTimeoutException) {
                        // Se sigue escuchando hasta agotar el tiempo de búsqueda.
                    } catch (_: Exception) {
                        // Se descartan datagramas que no son JSON de descubrimiento.
                    }
                }
            } finally {
                socket.close()
            }
            found.values.toList()
        }

    private class SocketListener(
        private val address: ServerAddress,
        private val attemptId: Int,
        private val opened: CompletableDeferred<Boolean>,
        private val closed: CompletableDeferred<Unit>,
        private val onActivate: (ServerAddress) -> Unit
    ) : WebSocketListener() {
        /** Un intento ya abandonado no debe alterar el estado del intento siguiente. */
        private fun isCurrent(): Boolean = attemptId == attemptCounter.get()

        override fun onOpen(webSocket: WebSocket, response: Response) {
            if (isCurrent()) {
                // Se fija antes del refresh REST para que use la dirección que ha abierto.
                onActivate(address)
                _connection.value = ConnectionState(ConnectionStatus.CONNECTED)
                _lastError.value = null
                webSocket.send("{\"type\":\"ping\"}")
                scope.launch { refresh() }
            }
            opened.complete(true)
        }

        override fun onMessage(webSocket: WebSocket, text: String) {
            if (!isCurrent()) return
            try {
                val frame = JsonParser.parseString(text).asJsonObject
                when (frame.get("type")?.asString) {
                    "stats" -> updateStats(gson.fromJson(text, StatsFrame::class.java))
                    "error" -> _lastError.value =
                        frame.get("message")?.asString ?: "Error enviado por el servidor"
                    "pong", "ack" -> Unit
                }
            } catch (_: Exception) {
                // Trama desconocida o malformada: se ignora sin romper la conexión.
            }
        }

        override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
            webSocket.close(1000, null)
        }

        override fun onClosed(webSocket: WebSocket, code: Int, reason: String) {
            if (isCurrent()) {
                activeSocket = null
                if (code == 4401) {
                    // El servidor rotó el token (por ejemplo al volver a emparejar o tras una prueba).
                    // Insistir sólo produce el bucle "Reconectando": hay que dejar de reintentar.
                    _connection.value = ConnectionState(
                        ConnectionStatus.AUTH_ERROR,
                        "Sesión caducada. Vuelve a emparejar el PC."
                    )
                    reconnectJob?.cancel()
                } else {
                    _connection.value = ConnectionState(
                        ConnectionStatus.DISCONNECTED,
                        reason.ifBlank { "Conexión cerrada por el servidor" }
                    )
                }
            }
            opened.complete(false)
            closed.complete(Unit)
        }

        override fun onFailure(webSocket: WebSocket, throwable: Throwable, response: Response?) {
            Log.e(
                "NEON_WS",
                "Fallo WebSocket con ${address.host}: ${throwable.message} (HTTP ${response?.code})",
                throwable
            )
            if (isCurrent()) {
                activeSocket = null
                val unauthorized = response?.code == 4401 ||
                    throwable.message?.contains("4401", ignoreCase = true) == true
                if (unauthorized) {
                    _connection.value = ConnectionState(
                        ConnectionStatus.AUTH_ERROR,
                        "Sesión caducada. Vuelve a emparejar el PC."
                    )
                    reconnectJob?.cancel()
                } else {
                    _connection.value = ConnectionState(
                        ConnectionStatus.DISCONNECTED,
                        throwable.message ?: "Error de conexión con el PC"
                    )
                }
            }
            opened.complete(false)
            closed.complete(Unit)
        }
    }
}

private fun String?.transportLabel(): String = when {
    this == null -> "USB"
    this == "127.0.0.1" -> "USB"
    this?.equals("localhost", ignoreCase = true) == true -> "USB"
    else -> "Wi-Fi"
}

private fun JsonObject.stringField(key: String): String {
    val element = get(key) ?: return ""
    return if (element.isJsonNull) "" else element.asString
}

private fun JsonObject.intField(key: String): Int? {
    val element = get(key) ?: return null
    return if (element.isJsonNull) null else element.asInt
}

private fun JsonObject.boolField(key: String): Boolean? {
    val element = get(key) ?: return null
    return if (element.isJsonNull) null else element.asBoolean
}
