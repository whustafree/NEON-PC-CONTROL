package com.neon.pccontrol.ui.navigation

import androidx.compose.foundation.layout.heightIn
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Computer
import androidx.compose.material.icons.filled.Dashboard
import androidx.compose.material.icons.filled.Memory
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Storage
import androidx.compose.material.icons.filled.VideogameAsset
import androidx.compose.material.icons.filled.VolumeUp
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavHostController
import com.neon.pccontrol.ui.theme.NeonBlue
import com.neon.pccontrol.ui.theme.NeonSurface
import com.neon.pccontrol.ui.theme.NeonTextMuted
import com.neon.pccontrol.ui.util.windowWidthDp

class NeonScreen(val route: String, val label: String, val icon: ImageVector) {
    companion object {
        val Dashboard = NeonScreen("dashboard", "Panel", Icons.Filled.Dashboard)
        val Cpu = NeonScreen("cpu", "CPU", Icons.Filled.Memory)
        val Gpu = NeonScreen("gpu", "GPU", Icons.Filled.VideogameAsset)
        val Audio = NeonScreen("audio", "Audio", Icons.Filled.VolumeUp)
        val Storage = NeonScreen("storage", "Almacenamiento", Icons.Filled.Storage)
        val System = NeonScreen("system", "Sistema", Icons.Filled.Computer)
        val Remote = NeonScreen("remote", "Remoto", Icons.Filled.Computer)
        val Settings = NeonScreen("settings", "Ajustes", Icons.Filled.Settings)

        val all = listOf(Dashboard, Cpu, Gpu, Audio, Storage, System, Remote, Settings)
    }
}

@Composable
fun NeonBottomNav(navController: NavHostController, currentRoute: String?) {
    // En ventanas muy estrechas las 8 pestañas no caben con etiqueta siempre visible.
    val narrow = windowWidthDp() < 360.dp
    NavigationBar(containerColor = NeonSurface, tonalElevation = 0.dp) {
        NeonScreen.all.forEach { screen ->
            val selected = currentRoute == screen.route
            NavigationBarItem(
                selected = selected,
                modifier = Modifier.heightIn(min = 48.dp),
                alwaysShowLabel = !narrow,
                onClick = {
                    if (!selected) {
                        navController.navigate(screen.route) {
                            popUpTo(navController.graph.startDestinationId) { saveState = true }
                            launchSingleTop = true
                            restoreState = true
                        }
                    }
                },
                icon = { Icon(imageVector = screen.icon, contentDescription = null) },
                label = {
                    Text(
                        text = screen.label,
                        style = if (narrow) {
                            MaterialTheme.typography.labelSmall.copy(fontSize = 9.sp)
                        } else {
                            MaterialTheme.typography.labelSmall
                        },
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                },
                colors = NavigationBarItemDefaults.colors(
                    selectedIconColor = NeonBlue,
                    selectedTextColor = NeonBlue,
                    unselectedIconColor = NeonTextMuted,
                    unselectedTextColor = NeonTextMuted,
                    indicatorColor = NeonBlue.copy(alpha = 0.10f)
                )
            )
        }
    }
}
