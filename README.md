# Fokus · prototipo

Prototipo funcional de **Fokus (DeskFocus)**, sistema local de ergonomía y productividad. Proyecto de Informática I, Universidad Europea.

El repositorio tiene dos versiones con la misma lógica:

- **Web** (`index.html`, en la raíz): un único archivo sin dependencias que instalar, descrito en este README.
- **Escritorio** ([`desktop/`](desktop/README.md)): aplicación en Python (PySide6, OpenCV, MediaPipe y SQLite) con ejecutables para macOS, Windows y Linux en la pestaña Releases.

Las dos muestran las tres pantallas del diseño (panel, configuración y estadísticas) y el contrato JSON que recibiría el backend en `POST /api/v1/readings`.

## Qué mide

| Señal | Cómo se estima |
|---|---|
| Distancia a la pantalla | Separación entre pupilas (landmarks de MediaPipe), calibrable con flexómetro |
| Luz | Brillo medio de la imagen, índice 0–100 (no son lux) |
| Postura | Giro, caída y avance de la cabeza respecto a la posición calibrada |
| Presencia | Si hay cara en la imagen; tiempo en el escritorio y ausencias |
| Sueño | Ojos cerrados de forma continua (2 s por defecto) |
| Cansancio | Puntuación 0–100: PERCLOS, parpadeos lentos, duración del parpadeo, microsueños, bostezos, cabezadas y tiempo seguido |

Las reglas avisan cuando un problema dura un tiempo mínimo, no repiten el mismo aviso antes de un enfriamiento y usan histéresis para no oscilar. Todos los umbrales se cambian en Configuración.

## Fuentes de datos

- **Webcam**: modo previsto. Usa [MediaPipe Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker) en el navegador. El vídeo no se graba ni se envía.
- **Simulación**: controles y escenarios (muy cerca, poca luz, encorvado, ausente, somnoliento, ojos cerrados, bostezo, cabezada) para demostrar las alertas sin cámara.
- **ESP32 + sensores**: simulado. Envía el mismo JSON, lo que ilustra el requisito RNF-04.

## Cómo ejecutarlo

La cámara exige un contexto seguro, así que hay que servirlo en `localhost`:

```sh
python3 -m http.server 8765
```

Después abre <http://localhost:8765>, elige **Webcam** en Configuración e inicia una sesión. Los primeros 30 s el sistema aprende cómo son tus ojos abiertos.

Hace falta conexión a internet la primera vez para descargar el modelo de MediaPipe.

## Limitaciones

- La distancia sin calibrar puede desviarse varios centímetros (riesgo R1).
- El brillo de la imagen no equivale a lux por la autoexposición de la cámara (riesgo R2).
- La detección de cansancio es orientativa, no un diagnóstico.
- En este prototipo, el motor de reglas y el histórico (localStorage) corren en el navegador; en el diseño los asumen Spring Boot y MySQL.
- Las sesiones marcadas como "ejemplo" en Estadísticas son datos de demostración.
