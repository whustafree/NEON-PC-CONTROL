package com.neon.pccontrol

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Computer
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.Icon
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationRail
import androidx.compose.material3.NavigationRailItem
import androidx.compose.material3.NavigationRailItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Snackbar
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.currentBackStackEntryAsState
import androidx.navigation.compose.rememberNavController
import com.neon.pccontrol.data.ConnectionStatus
import com.neon.pccontrol.data.NeonRepository
import com.neon.pccontrol.ui.components.HudDecor
import com.neon.pccontrol.ui.components.NeonButton
import com.neon.pccontrol.ui.components.StatusBadge
import com.neon.pccontrol.ui.navigation.NeonBottomNav
import com.neon.pccontrol.ui.navigation.NeonScreen
import com.neon.pccontrol.ui.screens.AudioScreen
import com.neon.pccontrol.ui.screens.CpuScreen
import com.neon.pccontrol.ui.screens.DashboardScreen
import com.neon.pccontrol.ui.screens.GpuScreen
import com.neon.pccontrol.ui.screens.RemoteScreen
import com.neon.pccontrol.ui.screens.SettingsScreen
import com.neon.pccontrol.ui.screens.StorageScreen
import com.neon.pccontrol.ui.screens.SystemScreen
import com.neon.pccontrol.ui.theme.NeonAmber
import com.neon.pccontrol.ui.theme.NeonBackground
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonRed
import com.neon.pccontrol.ui.theme.NeonSurface
import com.neon.pccontrol.ui.theme.NeonSurfaceVariant
import com.neon.pccontrol.ui.theme.NeonText
import com.neon.pccontrol.ui.theme.NeonTextMuted
import com.neon.pccontrol.ui.util.ResponsiveContainer
import com.neon.pccontrol.ui.util.isCompact
import com.neon.pccontrol.ui.util.isShortHeight
import com.neon.pccontrol.ui.util.isWide
import com.neon.pccontrol.ui.util.screenPadding
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AppNavigation(repository: NeonRepository = NeonRepository) {
    // La raíz publica el tamaño real de la ventana para toda la jerarquía (multi-window).
    ResponsiveContainer {
        AppNavigationContent(repository = repository)
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun AppNavigationContent(repository: NeonRepository) {
    val navController: NavHostController = rememberNavController()
    val snackbarHostState = remember { SnackbarHostState() }
    val scope = rememberCoroutineScope()

    val backStackEntry by navController.currentBackStackEntryAsState()
    val currentRoute = backStackEntry?.destination?.route ?: NeonScreen.Dashboard.route
    val currentScreen = NeonScreen.all.firstOrNull { it.route == currentRoute }
        ?: NeonScreen.Dashboard
    val compactLandscape = isShortHeight() && isWide()

    // Decisión con el ancho REAL de la ventana, no con la configuración de pantalla del equipo.
    val useNavigationRail = isWide()

    val paired by repository.paired.collectAsStateWithLifecycle()
    val connection by repository.connectionState.collectAsStateWithLifecycle()
    val transport by repository.activeTransport.collectAsStateWithLifecycle()
    val stats by repository.stats.collectAsStateWithLifecycle()
    val pcInfo = stats?.system?.ip?.let { "PC en $it" }
        ?: stats?.system?.pcName?.takeIf { it.isNotBlank() }

    LaunchedEffect(paired) {
        val target = if (paired) NeonScreen.Dashboard.route else NeonScreen.Settings.route
        if (currentRoute != target) {
            navController.navigate(target) {
                popUpTo(navController.graph.startDestinationId) { inclusive = true }
                launchSingleTop = true
            }
        }
    }

    Scaffold(
        containerColor = NeonBackground,
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text(
                            text = currentScreen.label,
                            style = MaterialTheme.typography.titleLarge,
                            color = NeonText,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        if (currentRoute == NeonScreen.Dashboard.route && !pcInfo.isNullOrBlank()) {
                            Text(
                                text = pcInfo,
                                style = MaterialTheme.typography.labelSmall,
                                color = NeonTextMuted,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                    }
                },
                actions = {
                    TransportBadge(transport = transport)
                    StatusBadge(state = connection)
                    IconButton(onClick = { scope.launch { repository.refresh() } }) {
                        Icon(
                            imageVector = Icons.Filled.Refresh,
                            contentDescription = "Actualizar datos",
                            tint = NeonText
                        )
                    }
                    IconButton(
                        onClick = { navController.navigate(NeonScreen.Remote.route) }
                    ) {
                        Icon(
                            imageVector = Icons.Filled.Computer,
                            contentDescription = "Remoto",
                            tint = NeonText
                        )
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = NeonBackground,
                    titleContentColor = NeonText,
                    actionIconContentColor = NeonText
                )
            )
        },
        bottomBar = {
            if (!useNavigationRail) {
                NeonBottomNav(navController = navController, currentRoute = currentRoute)
            }
        },
        snackbarHost = {
            SnackbarHost(hostState = snackbarHostState) { data ->
                Snackbar(
                    data,
                    containerColor = NeonSurfaceVariant,
                    contentColor = NeonText
                )
            }
        }
    ) { padding ->
        Box(modifier = Modifier.fillMaxSize().background(NeonBackground)) {
            HudDecor(modifier = Modifier.matchParentSize())
            Row(
                modifier = Modifier
                    .padding(padding)
                    .fillMaxSize()
            ) {
                if (useNavigationRail) {
                    NeonNavRail(navController = navController, currentRoute = currentRoute)
                }
                Column(
                    modifier = Modifier
                        .weight(1f)
                        .fillMaxHeight()
                ) {
                    when {
                        !paired -> StatusBanner(
                            text = "Empareja tu PC desde Ajustes para empezar.",
                            color = NeonAmber,
                            compact = compactLandscape
                        )

                        connection.status != ConnectionStatus.CONNECTED -> StatusBanner(
                            text = connection.message?.takeIf { it.isNotBlank() }
                                ?: "Sin conexión con el PC. Reintentando automáticamente…",
                            color = NeonRed,
                            compact = compactLandscape,
                            action = {
                                if (connection.status == ConnectionStatus.AUTH_ERROR) {
                                    NeonButton(
                                        text = "Reemparejar",
                                        onClick = {
                                            // No se borra el token: al introducir el PIN se sustituye.
                                            navController.navigate(NeonScreen.Settings.route)
                                        }
                                    )
                                } else {
                                    NeonButton(
                                        text = "Reconectar",
                                        onClick = { repository.connect() }
                                    )
                                }
                            }
                        )
                    }

                    NavHost(
                        navController = navController,
                        startDestination = if (paired) NeonScreen.Dashboard.route else NeonScreen.Settings.route,
                        modifier = Modifier.weight(1f)
                    ) {
                        composable(NeonScreen.Dashboard.route) {
                            DashboardScreen(repository, snackbarHostState)
                        }
                        composable(NeonScreen.Cpu.route) { CpuScreen(repository) }
                        composable(NeonScreen.Gpu.route) { GpuScreen(repository) }
                        composable(NeonScreen.Audio.route) { AudioScreen(repository) }
                        composable(NeonScreen.Storage.route) {
                            StorageScreen(repository, snackbarHostState)
                        }
                        composable(NeonScreen.System.route) {
                            SystemScreen(repository, snackbarHostState)
                        }
                        composable(NeonScreen.Remote.route) {
                            RemoteScreen(repository, snackbarHostState)
                        }
                        composable(NeonScreen.Settings.route) {
                            SettingsScreen(
                                repository = repository,
                                snackbarHostState = snackbarHostState,
                                firstRun = !paired
                            )
                        }
                    }
                }
            }
        }
    }
}

/** Transporte activo ("USB" / "Wi-Fi") junto al estado de conexión en la barra superior. */
@Composable
private fun TransportBadge(transport: String) {
    val color = if (transport == "Wi-Fi") NeonBlue else NeonTextMuted
    Surface(
        shape = RoundedCornerShape(50),
        color = color.copy(alpha = 0.12f),
        border = BorderStroke(1.dp, color.copy(alpha = 0.45f))
    ) {
        Text(
            text = transport,
            modifier = Modifier.padding(
                horizontal = if (isCompact()) 6.dp else 8.dp,
                vertical = if (isCompact()) 3.dp else 4.dp
            ),
            style = MaterialTheme.typography.labelSmall,
            color = color,
            maxLines = 1
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun NeonNavRail(navController: NavHostController, currentRoute: String?) {
    // Rail compacto propio: 8 iconos de 44 dp caben siempre, sin etiquetas ni scroll.
    Column(
        modifier = Modifier
            .width(56.dp)
            .fillMaxHeight()
            .background(NeonSurface),
        verticalArrangement = Arrangement.SpaceEvenly,
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        NeonScreen.all.forEach { screen ->
            val selected = currentRoute == screen.route
            Box(
                modifier = Modifier
                    .size(44.dp)
                    .clip(CircleShape)
                    .background(if (selected) NeonBlue.copy(alpha = 0.16f) else Color.Transparent)
                    .clickable {
                        if (!selected) {
                            navController.navigate(screen.route) {
                                popUpTo(navController.graph.startDestinationId) { saveState = true }
                                launchSingleTop = true
                                restoreState = true
                            }
                        }
                    },
                contentAlignment = Alignment.Center
            ) {
                Icon(
                    imageVector = screen.icon,
                    contentDescription = screen.label,
                    tint = if (selected) NeonBlue else NeonTextMuted,
                    modifier = Modifier.size(22.dp)
                )
            }
        }
    }
}

@Composable
private fun StatusBanner(
    text: String,
    color: Color,
    action: @Composable (() -> Unit)? = null,
    compact: Boolean = false
) {
    Surface(color = color.copy(alpha = 0.10f)) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = screenPadding(), vertical = if (compact) 3.dp else 8.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(if (compact) 6.dp else 10.dp)
        ) {
            Box(
                modifier = Modifier
                    .size(if (compact) 6.dp else 8.dp)
                    .clip(CircleShape)
                    .background(color)
            )
            Text(
                text = text,
                modifier = Modifier.weight(1f),
                style = if (compact) MaterialTheme.typography.labelSmall
                        else MaterialTheme.typography.labelMedium,
                color = color,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
            action?.invoke()
        }
    }
}
