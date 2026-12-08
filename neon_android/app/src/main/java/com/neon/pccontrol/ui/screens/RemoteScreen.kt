@file:OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)

package com.neon.pccontrol.ui.screens

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.painter.BitmapPainter
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.google.gson.Gson
import com.google.gson.JsonParser
import com.neon.pccontrol.data.NeonRepository
import com.neon.pccontrol.ui.components.NeonButton
import com.neon.pccontrol.ui.components.NeonCard
import com.neon.pccontrol.ui.components.SectionTitle
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonRed
import com.neon.pccontrol.ui.theme.NeonSurfaceVariant
import com.neon.pccontrol.ui.theme.NeonText
import com.neon.pccontrol.ui.theme.NeonTextMuted
import com.neon.pccontrol.ui.util.isCompact
import com.neon.pccontrol.ui.util.isShortHeight
import com.neon.pccontrol.ui.util.isWide
import com.neon.pccontrol.ui.util.screenPadding
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response

private val remoteHttpClient = OkHttpClient()
private val remoteGson = Gson()
private val JSON_MEDIA_TYPE = "application/json; charset=utf-8".toMediaType()

private data class InputEvent(
    val type: String,
    val x: Double? = null,
    val y: Double? = null,
    val button: String? = null,
    val key: String? = null
)

private data class RemoteTarget(val host: String, val port: Int, val token: String)

private val QUALITY_LEVELS = listOf(80, 50, 100)

private val KEY_BUTTONS = listOf(
    "up" to "↑",
    "down" to "↓",
    "left" to "←",
    "right" to "→",
    "space" to "Espacio",
    "escape" to "Esc",
    "pageup" to "AvPág",
    "pagedown" to "RePág",
    "home" to "Inicio",
    "end" to "Fin",
    "enter" to "Enter"
)

/** Pantalla del PC + pad táctil y teclado, contra la API REST autenticada del servidor. */
@Composable
fun RemoteScreen(
    repository: NeonRepository,
    snackbarHostState: SnackbarHostState
) {
    val token by repository.token.collectAsStateWithLifecycle()
    val host by repository.host.collectAsStateWithLifecycle()
    val scope = rememberCoroutineScope()
    val compactLandscape = isShortHeight() && isWide()

    var screenshot by remember { mutableStateOf<Bitmap?>(null) }
    var errorText by remember { mutableStateOf<String?>(null) }
    var loading by remember { mutableStateOf(false) }
    var cursor by remember { mutableStateOf(Offset(0.5f, 0.5f)) }
    var expanded by remember { mutableStateOf(false) }
    var zoom by remember { mutableStateOf(1f) }
    var rotation by remember { mutableStateOf(0f) }
    var quality by remember { mutableStateOf(QUALITY_LEVELS.first()) }

    fun cycleQuality() {
        quality = QUALITY_LEVELS[(QUALITY_LEVELS.indexOf(quality) + 1) % QUALITY_LEVELS.size]
    }

    fun remoteTarget(): RemoteTarget {
        val address = host ?: repository.host.value
        val accessToken = token ?: repository.token.value
        if (address.isNullOrBlank()) {
            error("No hay PC configurado. Empareja desde Ajustes.")
        }
        if (accessToken.isNullOrBlank()) {
            error("Sin token de acceso. Vuelve a emparejar el PC.")
        }
        return RemoteTarget(address, repository.port.value, accessToken)
    }

    suspend fun loadScreenshot() {
        val target = try {
            remoteTarget()
        } catch (e: IllegalStateException) {
            errorText = e.message
            snackbarHostState.showSnackbar(e.message ?: "Sin conexión con el PC")
            return
        }
        loading = true
        errorText = null
        try {
            // La red siempre en IO; las actualizaciones de estado ocurren de vuelta en Main.
            screenshot = withContext(Dispatchers.IO) {
                downloadScreenshot(target, quality)
            }
        } catch (e: Exception) {
            val message = "No se pudo cargar la captura: ${e.message ?: "error desconocido"}"
            errorText = message
            snackbarHostState.showSnackbar(message)
        } finally {
            loading = false
        }
    }

    suspend fun sendInput(event: InputEvent) {
        val target = try {
            remoteTarget()
        } catch (e: IllegalStateException) {
            snackbarHostState.showSnackbar(e.message ?: "Sin conexión con el PC")
            return
        }
        try {
            withContext(Dispatchers.IO) {
                postRemoteInput(target, event)
            }
        } catch (e: Exception) {
            snackbarHostState.showSnackbar(
                "No se pudo enviar la orden: ${e.message ?: "error desconocido"}"
            )
        }
    }

    suspend fun sendMove(position: Offset) {
        sendInput(
            InputEvent(
                type = "move",
                x = position.x.toDouble(),
                y = position.y.toDouble()
            )
        )
    }

    // La calidad forma parte de la URL de la captura: al cambiar se recarga automáticamente.
    LaunchedEffect(quality) { loadScreenshot() }

    if (expanded) {
        ExpandedRemoteViewer(
            host = host ?: repository.host.value,
            bitmap = screenshot,
            errorText = errorText,
            loading = loading,
            quality = quality,
            zoom = zoom,
            rotation = rotation,
            compactLandscape = compactLandscape,
            onRefresh = { scope.launch { loadScreenshot() } },
            onRightClick = {
                scope.launch { sendInput(InputEvent(type = "click", button = "right")) }
            },
            onToggleExpanded = { expanded = false },
            onCycleQuality = { cycleQuality() },
            onZoomIn = { zoom = (zoom + 0.25f).coerceAtMost(3f) },
            onZoomOut = { zoom = (zoom - 0.25f).coerceAtLeast(0.5f) },
            onRotate = { rotation = (rotation + 90f) % 360f }
        )
    } else {
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(horizontal = screenPadding()),
            contentPadding = androidx.compose.foundation.layout.PaddingValues(
                bottom = if (compactLandscape) 8.dp else 24.dp
            ),
            verticalArrangement = Arrangement.spacedBy(if (compactLandscape) 6.dp else 12.dp)
        ) {
            item { SectionTitle("Control remoto") }
    
            item {
                NeonCard(modifier = Modifier.fillMaxWidth(), glowing = true) {
                    Text(
                        text = "PC: ${host ?: repository.host.value ?: "sin configurar"}",
                        style = MaterialTheme.typography.labelSmall,
                        color = NeonTextMuted,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                    val bitmap = screenshot
                    if (bitmap != null) {
                        androidx.compose.foundation.Image(
                            painter = BitmapPainter(bitmap.asImageBitmap()),
                            contentDescription = "Pantalla del PC",
                            modifier = Modifier
                                .fillMaxWidth()
                                .heightIn(max = 260.dp)
                                .clip(RoundedCornerShape(8.dp))
                        )
                    } else {
                        Box(
                            modifier = Modifier
                                .fillMaxWidth()
                                .height(if (compactLandscape) 100.dp else 180.dp)
                                .clip(RoundedCornerShape(8.dp))
                                .background(NeonSurfaceVariant),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(
                                text = errorText ?: "Sin captura. Pulsa Actualizar.",
                                style = MaterialTheme.typography.bodySmall,
                                color = if (errorText == null) NeonTextMuted else NeonRed
                            )
                        }
                    }
                    errorText?.let {
                        Text(text = it, style = MaterialTheme.typography.labelSmall, color = NeonRed)
                    }
                    RemoteControlButtons(
                        expanded = false,
                        loading = loading,
                        quality = quality,
                        onRefresh = { scope.launch { loadScreenshot() } },
                        onRightClick = {
                            scope.launch { sendInput(InputEvent(type = "click", button = "right")) }
                        },
                        onToggleExpanded = { expanded = true },
                        onCycleQuality = { cycleQuality() }
                    )
                }
            }
    
            item { SectionTitle("Pad táctil") }
    
            item {
                NeonCard(modifier = Modifier.fillMaxWidth()) {
                    BoxWithConstraints(
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(if (compactLandscape) 140.dp else 220.dp)
                            .clip(RoundedCornerShape(12.dp))
                            .background(NeonSurfaceVariant)
                            .pointerInput(Unit) {
                                detectDragGestures(
                                    onDragStart = { start ->
                                        cursor = normalizePosition(start, size)
                                        scope.launch { sendMove(cursor) }
                                    },
                                    onDrag = { change, _ ->
                                        change.consume()
                                        cursor = normalizePosition(change.position, size)
                                        scope.launch { sendMove(cursor) }
                                    }
                                )
                            }
                            .clickable {
                                scope.launch {
                                    sendInput(InputEvent(type = "click", button = "left"))
                                }
                            },
                        contentAlignment = Alignment.TopStart
                    ) {
                        val indicator = 22.dp
                        Box(
                            modifier = Modifier
                                .offset(
                                    x = (maxWidth - indicator) * cursor.x,
                                    y = (maxHeight - indicator) * cursor.y
                                )
                                .size(indicator)
                                .clip(CircleShape)
                                .background(NeonBlue.copy(alpha = 0.25f))
                                .border(1.dp, NeonBlue, CircleShape)
                        )
                    }
                    Text(
                        text = "Arrastra para mover · toca para clic izquierdo",
                        style = MaterialTheme.typography.labelSmall,
                        color = NeonTextMuted
                    )
                }
            }
    
            item { SectionTitle("Teclado") }
    
            item {
                NeonCard(modifier = Modifier.fillMaxWidth()) {
                    FlowRow(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(if (isCompact()) 6.dp else 8.dp),
                        verticalArrangement = Arrangement.spacedBy(if (isCompact()) 6.dp else 8.dp)
                    ) {
                        KEY_BUTTONS.forEach { (key, label) ->
                            NeonButton(
                                text = label,
                                onClick = {
                                    scope.launch { sendInput(InputEvent(type = "key", key = key)) }
                                }
                            )
                        }
                    }
                    Text(
                        text = "Flechas, espacio, Esc, AvPág/RePág, Inicio/Fin y Enter",
                        style = MaterialTheme.typography.labelSmall,
                        color = NeonTextMuted
                    )
                }
            }
        }
    }
}

/** Botones comunes al visor normal y al ampliado. */
@Composable
private fun RemoteControlButtons(
    expanded: Boolean,
    loading: Boolean,
    quality: Int,
    onRefresh: () -> Unit,
    onRightClick: () -> Unit,
    onToggleExpanded: () -> Unit,
    onCycleQuality: () -> Unit
) {
    FlowRow(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        NeonButton(
            text = "Actualizar",
            icon = Icons.Filled.Refresh,
            loading = loading,
            onClick = onRefresh
        )
        NeonButton(text = "Clic derecho", onClick = onRightClick)
        NeonButton(
            text = if (expanded) "Cerrar ampliado" else "Ampliar",
            onClick = onToggleExpanded
        )
        NeonButton(text = "Calidad $quality", onClick = onCycleQuality)
    }
}

/** Visor a pantalla completa: la imagen toma todo el espacio restante y admite zoom/rotación. */
@Composable
private fun ExpandedRemoteViewer(
    host: String?,
    bitmap: Bitmap?,
    errorText: String?,
    loading: Boolean,
    quality: Int,
    zoom: Float,
    rotation: Float,
    compactLandscape: Boolean,
    onRefresh: () -> Unit,
    onRightClick: () -> Unit,
    onToggleExpanded: () -> Unit,
    onCycleQuality: () -> Unit,
    onZoomIn: () -> Unit,
    onZoomOut: () -> Unit,
    onRotate: () -> Unit
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(
                horizontal = screenPadding(),
                vertical = if (compactLandscape) 4.dp else 12.dp
            )
    ) {
        Text(
            text = "PC: ${host ?: "sin configurar"}",
            style = MaterialTheme.typography.labelSmall,
            color = NeonTextMuted,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis
        )
        val imageModifier = Modifier
            .fillMaxWidth()
            .weight(1f)
            .clip(RoundedCornerShape(8.dp))
            .graphicsLayer(
                scaleX = zoom,
                scaleY = zoom,
                rotationZ = rotation
            )
        if (bitmap != null) {
            androidx.compose.foundation.Image(
                painter = BitmapPainter(bitmap.asImageBitmap()),
                contentDescription = "Pantalla del PC",
                modifier = imageModifier
            )
        } else {
            Box(
                modifier = imageModifier.background(NeonSurfaceVariant),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    text = errorText ?: "Sin captura. Pulsa Actualizar.",
                    style = MaterialTheme.typography.bodySmall,
                    color = if (errorText == null) NeonTextMuted else NeonRed
                )
            }
        }
        errorText?.let {
            Text(text = it, style = MaterialTheme.typography.labelSmall, color = NeonRed)
        }
        RemoteControlButtons(
            expanded = true,
            loading = loading,
            quality = quality,
            onRefresh = onRefresh,
            onRightClick = onRightClick,
            onToggleExpanded = onToggleExpanded,
            onCycleQuality = onCycleQuality
        )
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            NeonButton(text = "-", onClick = onZoomOut)
            NeonButton(text = "+", onClick = onZoomIn)
            NeonButton(text = "Girar", onClick = onRotate)
        }
    }
}

/** Normaliza la posición del puntero al rango 0..1 exigido por `/api/input`. */
private fun normalizePosition(position: Offset, size: IntSize): Offset = Offset(
    x = (position.x / size.width.coerceAtLeast(1)).coerceIn(0f, 1f),
    y = (position.y / size.height.coerceAtLeast(1)).coerceIn(0f, 1f)
)

private suspend fun downloadScreenshot(target: RemoteTarget, quality: Int): Bitmap =
    withContext(Dispatchers.IO) {
        val request = authorizedRequest(target, "/api/screenshot?quality=$quality").build()
        remoteHttpClient.newCall(request).execute().use { response ->
            if (response.code != 200) {
                error(httpErrorMessage(response))
            }
            val stream = response.body?.byteStream() ?: error("El servidor no devolvió imagen")
            stream.use { BitmapFactory.decodeStream(it) ?: error("La imagen recibida no es válida") }
        }
    }

private suspend fun postRemoteInput(target: RemoteTarget, event: InputEvent) =
    withContext(Dispatchers.IO) {
        val body = remoteGson.toJson(event).toRequestBody(JSON_MEDIA_TYPE)
        val request = authorizedRequest(target, "/api/input")
            .post(body)
            .build()
        remoteHttpClient.newCall(request).execute().use { response ->
            if (!response.isSuccessful) {
                error(httpErrorMessage(response))
            }
        }
    }

private fun authorizedRequest(target: RemoteTarget, path: String): Request.Builder =
    Request.Builder()
        .url("http://${target.host}:${target.port}$path")
        .header("Authorization", "Bearer ${target.token}")

/** Extrae un mensaje legible de errores 401/400/500 devueltos como JSON. */
private fun httpErrorMessage(response: Response): String {
    val raw = try {
        response.body?.string()?.take(400)
    } catch (_: Exception) {
        null
    }
    val detail = raw?.let { body ->
        try {
            val json = JsonParser.parseString(body).asJsonObject
            listOf("error", "message", "detail").firstNotNullOfOrNull { key ->
                json.get(key)?.takeIf { it.isJsonPrimitive }?.asString?.takeIf { it.isNotBlank() }
            }
        } catch (_: Exception) {
            null
        }
    }
    return listOfNotNull("HTTP ${response.code}", detail).joinToString(": ")
}