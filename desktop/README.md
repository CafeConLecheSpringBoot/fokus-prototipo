# Fokus · escritorio

Versión de escritorio de Fokus (DeskFocus) en Python. Hace lo mismo que el prototipo web, pero como aplicación nativa para macOS, Windows y Linux:

- **Ahora**: una frase de estado con qué hacer, cinco comprobaciones en palabras (distancia, luz, postura, cabeza y cansancio), el Pomodoro en un anillo y avisos que se pueden marcar como entendidos o silenciar. La gráfica de distancia y el JSON de `POST /api/v1/readings` están en «Detalles técnicos».
- **Cabeza**: giro a izquierda o derecha, mirar arriba o abajo y ladeo, en grados, más el ángulo de tu cara respecto a la cámara.
- **Mi semana**: tu punto débil, seis indicadores, tiempo y avisos por día, la última sesión minuto a minuto, consejos, historial y exportación a CSV.
- **Ajustes**: cómo medir, sensibilidad de los avisos (Suave, Normal o Estricta), pausas y opciones avanzadas. Configuración guiada en cuatro pasos con calibración en directo.
- **Avisos** en la ventana, en las notificaciones del sistema (con la app en segundo plano) y con sonido.
- **Datos en SQLite**, siguiendo el modelo de datos del diseño (`session`, `measurement`, `alert`, `app_settings`, `calibration`). La sesión se guarda cada 10 s mientras dura; si la app se cierra de golpe, lo medido se conserva. Las bases de datos de la v0.1 se migran solas.

El vídeo se procesa en el equipo y no se guarda ni se envía.

## Descargar el ejecutable

Enlaces directos a la última versión (con sesión iniciada en GitHub, porque el repositorio es privado): [macOS](https://github.com/caffeinejourney/fokus-prototipo/releases/latest/download/Fokus-macos-arm64.zip) · [Windows](https://github.com/caffeinejourney/fokus-prototipo/releases/latest/download/Fokus-windows-x64.zip) · [Linux](https://github.com/caffeinejourney/fokus-prototipo/releases/latest/download/Fokus-linux-x64.tar.gz). Todas las versiones están en [Releases](https://github.com/caffeinejourney/fokus-prototipo/releases).

| Sistema | Archivo | Cómo abrirlo |
|---|---|---|
| macOS (Apple Silicon) | `Fokus-macos-arm64.zip` | Descomprime y mueve `Fokus.app` a Aplicaciones. La primera vez, como la app no está firmada: ábrela, ve a Ajustes del Sistema → Privacidad y seguridad y pulsa «Abrir igualmente» (o, en Terminal, `xattr -dr com.apple.quarantine /Applications/Fokus.app`). |
| Windows 10/11 (64 bits) | `Fokus-windows-x64.zip` | Descomprime y abre `Fokus.exe`. Si SmartScreen avisa: Más información → Ejecutar de todas formas. |
| Linux (x86-64, glibc 2.28+) | `Fokus-linux-x64.tar.gz` | `tar -xzf Fokus-linux-x64.tar.gz && ./Fokus`. Necesita las librerías gráficas del sistema; en Ubuntu/Debian: `sudo apt install libegl1 libgles2 libxcb-cursor0`. |

La primera vez que elijas «Con mi cámara», el sistema pedirá permiso para usar la cámara.

## Desarrollo

Necesitas [uv](https://docs.astral.sh/uv/). Si no tienes Python 3.13, uv lo descarga.

```sh
cd desktop
uv sync                             # entorno y dependencias
uv run python -m fokus              # abrir la app
uv run pytest -q                    # tests de la lógica
uv run python -m fokus --selftest   # comprobación sin ventana
```

## Empaquetar

```sh
uv run pyinstaller fokus.spec --noconfirm
```

El resultado queda en `dist/`: `Fokus.app` en macOS, `Fokus.exe` en Windows y `Fokus` en Linux. PyInstaller solo empaqueta para el sistema en el que se ejecuta. Por eso los tres ejecutables los genera GitHub Actions ([`escritorio.yml`](../.github/workflows/escritorio.yml)): en cada cambio comprueba los tres y, al subir una etiqueta `vX.Y.Z`, los publica en una Release.

En Linux conviene sustituir OpenCV por su versión sin interfaz para que no choque con Qt: `uv pip uninstall opencv-contrib-python && uv pip install opencv-contrib-python-headless`.

## Estructura

| Archivo | Qué hace |
|---|---|
| `fokus/model.py` | Ajustes, tipos de alerta y la lectura común a todas las fuentes |
| `fokus/face.py` | Distancia, postura, ojos, boca y pose de la cabeza a partir de los landmarks |
| `fokus/fatigue.py` | Línea base personal, PERCLOS, parpadeos, microsueños, bostezos, cabezadas y puntuación de cansancio |
| `fokus/rules.py` | Motor de reglas (persistencia, enfriamiento, histéresis) y Pomodoro |
| `fokus/session.py` | Una sesión: lectura → JSON → reglas → base de datos |
| `fokus/storage.py` | SQLite |
| `fokus/sources.py` | Fuentes simuladas (demostración y ESP32) |
| `fokus/camera.py` | Captura con OpenCV y MediaPipe en un hilo aparte |
| `fokus/mp.py` | Carga de MediaPipe dentro del ejecutable |
| `fokus/ui/` | Interfaz con PySide6 (Qt) |
| `fokus/assets/face_landmarker.task` | Modelo de MediaPipe (licencia Apache 2.0) |

La lógica (`model`, `face`, `fatigue`, `rules`, `session`, `storage`, `sources`) no depende de Qt y está cubierta por `tests/`.

## Limitaciones

- La distancia sin calibrar puede desviarse varios centímetros, y el brillo de la imagen no equivale a lux (riesgos R1 y R2).
- La detección de cansancio es orientativa, no un diagnóstico.
- Los ejecutables no están firmados: macOS y Windows avisan la primera vez.
- El ejecutable de macOS es para Apple Silicon (M1 o posterior).
- Las sesiones marcadas como "ejemplo" en Estadísticas son datos de demostración y se pueden borrar.
