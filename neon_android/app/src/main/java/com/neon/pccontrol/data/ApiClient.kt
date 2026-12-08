package com.neon.pccontrol.data

import com.google.gson.GsonBuilder
import okhttp3.Interceptor
import okhttp3.OkHttpClient
import okhttp3.Response
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Query
import java.util.concurrent.TimeUnit

private val UNAUTHENTICATED_PATHS = setOf("/", "/api/status", "/api/pair", "/api/discover")

/** Dirección del PC seleccionado por el usuario. */
data class ServerAddress(val host: String, val port: Int)

interface NeonApi {
    @GET("/api/status")
    suspend fun status(): StatusResponse

    @POST("/api/pair")
    suspend fun pair(@Body body: PairRequest): PairResponse

    @GET("/api/overview")
    suspend fun overview(): StatsFrame

    @GET("/api/cpu")
    suspend fun cpu(): CpuInfo

    @GET("/api/gpu")
    suspend fun gpu(): GpuInfo

    @GET("/api/audio")
    suspend fun audio(): AudioInfo

    @GET("/api/storage")
    suspend fun storage(): List<DriveInfo>

    @GET("/api/system")
    suspend fun system(): SystemInfo

    @POST("/api/audio/device")
    suspend fun setAudioDevice(@Body body: DeviceRequest): OkResponse

    @POST("/api/audio/volume")
    suspend fun setVolume(@Body body: VolumeRequest): OkResponse

    @POST("/api/audio/mute")
    suspend fun setMute(@Body body: MuteRequest): OkResponse

    @POST("/api/storage/open")
    suspend fun openDrive(@Body body: OpenDriveRequest): OkResponse

    @POST("/api/settings/interval")
    suspend fun setInterval(@Body body: IntervalRequest): OkResponse

    @POST("/api/system/power")
    suspend fun power(@Body body: PowerRequest): OkResponse

    @GET("/api/settings/alerts")
    suspend fun alertsSettings(): AlertsSettings

    @POST("/api/settings/alerts")
    suspend fun saveAlertsSettings(@Body body: AlertsSettings): AlertsSettings

    @GET("/api/history")
    suspend fun history(@Query("range") range: String): HistoryResponse

    @GET("/api/discover")
    suspend fun discoverHint(): DiscoverHint
}

object ApiClient {
    // La URL base es un marcador: ServerUrlInterceptor la reescribe con la IP/puerto guardados.
    private const val PLACEHOLDER_BASE_URL = "http://127.0.0.1:8765/"

    fun create(
        tokenProvider: () -> String?,
        serverProvider: () -> ServerAddress?
    ): NeonApi {
        val client = OkHttpClient.Builder()
            .connectTimeout(6, TimeUnit.SECONDS)
            .readTimeout(6, TimeUnit.SECONDS)
            .writeTimeout(6, TimeUnit.SECONDS)
            .addInterceptor(NeonInterceptor(tokenProvider, serverProvider))
            .build()

        val gson = GsonBuilder().setLenient().create()
        return Retrofit.Builder()
            .baseUrl(PLACEHOLDER_BASE_URL)
            .client(client)
            .addConverterFactory(GsonConverterFactory.create(gson))
            .build()
            .create(NeonApi::class.java)
    }

    /** Cliente dedicado al WebSocket; OkHttp gestiona los pings del protocolo. */
    fun webSocketClient(): OkHttpClient = OkHttpClient.Builder()
        .connectTimeout(6, TimeUnit.SECONDS)
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .pingInterval(15, TimeUnit.SECONDS)
        .build()
}

private class NeonInterceptor(
    private val tokenProvider: () -> String?,
    private val serverProvider: () -> ServerAddress?
) : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        var request = chain.request()

        serverProvider()?.let { server ->
            val url = request.url.newBuilder()
                .host(server.host)
                .port(server.port)
                .build()
            request = request.newBuilder().url(url).build()
        }

        if (request.url.encodedPath !in UNAUTHENTICATED_PATHS) {
            tokenProvider()?.takeIf { it.isNotBlank() }?.let { token ->
                request = request.newBuilder()
                    .header("Authorization", "Bearer $token")
                    .build()
            }
        }

        return chain.proceed(request)
    }
}
