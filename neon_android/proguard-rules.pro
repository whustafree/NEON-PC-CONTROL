# Reglas de ProGuard para NEON PC CONTROL
# Los modelos de red se mantienen enteros para que Gson pueda usarlos.
-keep class com.neon.pccontrol.data.** { *; }
-keepattributes Signature
-keepattributes *Annotation*
-dontwarn okhttp3.**
-dontwarn retrofit2.**
