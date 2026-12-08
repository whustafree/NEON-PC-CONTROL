# NEON PC CONTROL — cliente Android

Cliente Android nativo (Kotlin + Jetpack Compose / Material 3) para el servidor de escritorio
NEON PC CONTROL. Consume la API REST v1 y el WebSocket de métricas en tiempo real descritos en
`../CONTRACT.md`.

## Requisitos

- JDK 17
- Android SDK con API 35 instalada
- Android Studio Ladybug o superior (AGP 8.7 / Gradle 8.7)

## Compilación

Abre esta carpeta (`neon_android`) como proyecto en Android Studio y pulsa **Run**, o usa
Gradle 8.7 instalado desde terminal:

```powershell
gradle assembleDebug
gradle installDebug
```

> Se incluye `gradle/wrapper/gradle-wrapper.properties` apuntando a Gradle 8.7. Si quieres
> usar el wrapper en terminal, genera los scripts una vez con
> `gradle wrapper --gradle-version 8.7` (añade `gradlew`, `gradlew.bat` y el `.jar`).

## Primer uso

1. Inicia el servidor NEON en el PC y anota el PIN mostrado en su página principal.
2. Abre la app; se iniciará en **Ajustes** porque aún no hay sesión guardada.
3. Pulsa **Buscar en la red** (descubrimiento UDP en `255.255.255.255:8766`) o introduce la IP
   y el puerto manualmente (por defecto `8765`).
4. Escribe el PIN de 6 dígitos y pulsa **Emparejar**. El token se guarda de forma local.
5. La app se conecta por WebSocket a `ws://IP:PUERTO/ws?token=...`, reconecta con backoff
   exponencial y usa REST como respaldo mientras no haya WebSocket activo.

## Estructura

- `app/src/main/java/com/neon/pccontrol/MainActivity.kt` — punto de entrada.
- `AppNavigation.kt` — barra superior, banner de conexión, navegación inferior y `NavHost`.
- `data/` — modelos Gson, cliente Retrofit/OkHttp y repositorio (descubrimiento, emparejamiento,
  WebSocket, reconexión, comandos REST).
- `ui/theme/` — paleta neón, tipografía y tema Material 3.
- `ui/components/` — tarjetas, gauge circular, barras, gráfico, badge de estado y botones.
- `ui/navigation/` — las 7 pantallas y su barra inferior.
- `ui/screens/` — Panel, CPU, GPU, Audio, Almacenamiento, Sistema y Ajustes.

## Notas

- Tráfico HTTP local: `usesCleartextTraffic="true"` y permisos `INTERNET` / `ACCESS_NETWORK_STATE`.
- Los campos `null` del servidor se muestran como **N/D**; nunca se inventan valores.
- Las unidades se abren enviando `POST /api/storage/open` con la ruta `LETRA:\`.
