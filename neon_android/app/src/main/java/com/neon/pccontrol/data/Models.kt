package com.neon.pccontrol.data

/**
 * Modelos que reflejan exactamente el contrato v1 de NEON PC CONTROL.
 * Los campos que el servidor puede enviar como null son nullable: la interfaz
 * muestra "N/D" en lugar de inventar valores.
 */

data class StatusResponse(
    val app: String? = null,
    val version: String? = null,
    val pcName: String? = null,
    val port: Int? = null,
    val requiresPairing: Boolean? = null,
    val paired: Boolean? = null,
    val timestamp: Long? = null
)

data class PairRequest(
    val pin: String,
    val deviceName: String
)

data class PairResponse(
    val token: String? = null,
    val pcName: String? = null
)

data class CpuInfo(
    val name: String? = null,
    val usage: Double? = null,
    val temperature: Double? = null,
    val frequencyGhz: Double? = null,
    val coresPhysical: Int? = null,
    val threads: Int? = null,
    val powerWatts: Double? = null,
    val perCore: List<Double>? = null,
    val history: List<Double>? = null
)

data class GpuInfo(
    val name: String? = null,
    val vendor: String? = null,
    val usage: Double? = null,
    val temperature: Double? = null,
    val vramUsedMb: Double? = null,
    val vramTotalMb: Double? = null,
    val frequencyMhz: Double? = null,
    val fanPercent: Double? = null,
    val powerWatts: Double? = null,
    val available: Boolean? = null,
    val note: String? = null,
    val history: List<Double>? = null
)

data class AudioDevice(
    val id: String? = null,
    val name: String? = null,
    val type: String? = null,
    val isDefault: Boolean? = null
)

data class AudioInfo(
    val devices: List<AudioDevice>? = null,
    val currentDeviceId: String? = null,
    val volume: Int? = null,
    val muted: Boolean? = null
)

data class DriveInfo(
    val device: String? = null,
    val letter: String? = null,
    val label: String? = null,
    val totalGb: Double? = null,
    val usedGb: Double? = null,
    val freeGb: Double? = null,
    val percent: Double? = null,
    val type: String? = null,
    val removable: Boolean? = null,
    val busType: String? = null,
    val health: String? = null,
    val temperatureC: Double? = null,
    val powerOnHours: Long? = null,
    val wear: Double? = null,
    val readErrors: Long? = null,
    val writeErrors: Long? = null,
    val startStopCycles: Long? = null,
    val lowSpace: Boolean? = null
)

data class SystemInfo(
    val pcName: String? = null,
    val os: String? = null,
    val ramTotalGb: Double? = null,
    val ramUsedGb: Double? = null,
    val ramFreeGb: Double? = null,
    val ramPercent: Double? = null,
    val uptimeSeconds: Long? = null,
    val ip: String? = null,
    val connectedClients: Int? = null
)

data class ConnectionInfo(
    val serverVersion: String? = null,
    val intervalSeconds: Double? = null
)

/** Trama `stats` del WebSocket y respuesta de GET /api/overview. */
data class StatsFrame(
    val type: String? = null,
    val ts: Long? = null,
    val cpu: CpuInfo? = null,
    val gpu: GpuInfo? = null,
    val audio: AudioInfo? = null,
    val storage: List<DriveInfo>? = null,
    val system: SystemInfo? = null,
    val connection: ConnectionInfo? = null,
    val alerts: List<AlertInfo>? = null
)

data class OkResponse(
    val ok: Boolean? = null,
    val level: Int? = null,
    val mute: Boolean? = null,
    val currentDeviceId: String? = null,
    val path: String? = null,
    val intervalSeconds: Double? = null
)

data class DeviceRequest(val deviceId: String)
data class VolumeRequest(val level: Int)
data class MuteRequest(val mute: Boolean)
data class OpenDriveRequest(val path: String)
data class IntervalRequest(val intervalSeconds: Double)
data class PowerRequest(val action: String, val pin: String)

/** Alerta activa enviada por el servidor dentro de la trama `stats`. */
data class AlertInfo(
    val id: String? = null,
    val level: String? = null,
    val title: String? = null,
    val message: String? = null
)

/** Umbrales de las alertas de CPU y disco. */
data class AlertsSettings(
    val enabled: Boolean,
    val cpuTemp: Double,
    val diskFreePercent: Double
)

/** Punto muestreado del histórico persistente del servidor. */
data class HistoryPoint(
    val ts: Long? = null,
    val cpu: Double? = null,
    val gpu: Double? = null,
    val cpuTemp: Double? = null,
    val ram: Double? = null
)

data class HistoryResponse(
    val range: String? = null,
    val points: List<HistoryPoint>? = null,
    val count: Int? = null
)

data class DiscoverHint(
    val pcName: String? = null,
    val port: Int? = null,
    val version: String? = null
)

data class DiscoveredDevice(
    val name: String,
    val ip: String,
    val port: Int,
    val version: String?,
    val pinRequired: Boolean
)

enum class ConnectionStatus { DISCONNECTED, CONNECTING, CONNECTED, AUTH_ERROR }

data class ConnectionState(
    val status: ConnectionStatus = ConnectionStatus.DISCONNECTED,
    val message: String? = null
)
