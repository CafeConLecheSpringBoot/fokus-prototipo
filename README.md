# Fokus · prototipo

Prototipo funcional de **Fokus (DeskFocus)**, sistema local de ergonomía y productividad. Proyecto de Informática I, Universidad Europea.

El repositorio tiene dos versiones con la misma lógica:

- **Web** (`index.html`, en la raíz): un único archivo sin dependencias que instalar, descrito en este README.
- **Escritorio** ([`desktop/`](desktop/README.md)): aplicación en Python (PySide6, OpenCV, MediaPipe y SQLite) con ejecutables para macOS, Windows y Linux en la pestaña Releases.

## Descargar la app de escritorio

Descarga directa de la última versión (hace falta haber iniciado sesión en GitHub con acceso al repositorio, porque es privado):

| Sistema | Archivo |
|---|---|
| macOS (Apple Silicon) | [Fokus-macos-arm64.zip](https://github.com/caffeinejourney/fokus-prototipo/releases/latest/download/Fokus-macos-arm64.zip) |
| Windows 10/11 (64 bits) | [Fokus-windows-x64.zip](https://github.com/caffeinejourney/fokus-prototipo/releases/latest/download/Fokus-windows-x64.zip) |
| Linux (x64) | [Fokus-linux-x64.tar.gz](https://github.com/caffeinejourney/fokus-prototipo/releases/latest/download/Fokus-linux-x64.tar.gz) |

Todas las versiones están en [Releases](https://github.com/caffeinejourney/fokus-prototipo/releases). Cómo abrirlas en cada sistema: [desktop/README.md](desktop/README.md#descargar-el-ejecutable).

## Cómo se usa (v0.2)

Las dos versiones comparten la misma organización, pensada para entenderse de un vistazo:

- **Ahora**: una tarjeta de estado responde «¿cómo voy?» con una frase y qué hacer («Tienes la cabeza girada: pon la pantalla justo delante de ti»). Debajo, seis comprobaciones en palabras (Distancia, Luz, Postura, Cabeza, Cansancio y Ánimo) con «Bien / Atención / Corrige», la cuenta atrás antes de avisar y un «¿Cómo se mide?» plegado. El Pomodoro es un anillo con «Descansar ahora», y cada aviso se puede marcar como «Entendido», «Silenciar 15 min» o «No molestar 30 min» (el de sueño nunca se silencia).
- **Mi semana**: una frase con tu punto débil, seis indicadores (tiempo, avisos por hora, buena postura, distancia media, cabeza de frente y cansancio medio), una barra con tu ánimo de la semana (qué parte del tiempo te vimos contento, tranquilo, concentrado, tenso…), tiempo y avisos por día, tu última sesión minuto a minuto, consejos y el historial. Se puede descargar todo en CSV.
- **Ajustes**: cómo medir (cámara, demostración o sensores), sensibilidad de los avisos (Suave, Normal o Estricta), duración de las pausas y, plegadas, las opciones avanzadas con todos los umbrales.
- **Configuración guiada**: cuatro pasos (bienvenida y privacidad, cómo medir, calibración en directo con comprobaciones y cuenta atrás, y resumen).

Las sesiones se guardan cada 10 segundos mientras duran, así que aparecen en «Mi semana» aunque no pulses «Terminar sesión» o cierres la app de golpe.

Las dos versiones muestran además, en «Detalles técnicos», el contrato JSON que recibiría el backend en `POST /api/v1/readings`.

## Qué mide

| Señal | Cómo se estima |
|---|---|
| Distancia a la pantalla | Separación entre pupilas (landmarks de MediaPipe), calibrable con flexómetro |
| Luz | Brillo medio de la imagen, índice 0–100 (no son lux) |
| Postura | Giro, caída y avance de la cabeza respecto a la posición calibrada |
| Cabeza | Giro a izquierda o derecha, mirar arriba o abajo y ladeo, en grados respecto a tu posición de referencia y respecto a la cámara (matriz de pose de MediaPipe; el sentido sale de los landmarks). Avisa si la mantienes girada más de 25° o ladeada más de 15° durante 20 s |
| Presencia | Si hay cara en la imagen; tiempo en el escritorio y ausencias |
| Sueño | Ojos cerrados de forma continua (2 s por defecto) |
| Cansancio | Puntuación 0–100: PERCLOS, parpadeos lentos, duración del parpadeo, microsueños, bostezos, cabezadas y tiempo seguido |
| Ánimo | Contento, Tranquilo, Concentrado, Tenso, Desanimado o Sorprendido, y un ánimo de 0 a 100. Sale de los gestos de la cara (blendshapes de MediaPipe: sonrisa, ceño, labios apretados, comisuras, cejas, ojos) comparados con tu cara en reposo, que aprende en los primeros 10 s. La etiqueta solo cambia si el gesto dura unos segundos. Si mantienes el gesto tenso 2 minutos, te sugiere relajarte (como mucho cada 15 min) |

Las reglas avisan cuando un problema dura un tiempo mínimo, no repiten el mismo aviso antes de un enfriamiento y usan histéresis para no oscilar. Todos los umbrales se cambian en Ajustes → Opciones avanzadas.

## Fuentes de datos

- **Webcam**: modo previsto. Usa [MediaPipe Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker) en el navegador. El vídeo no se graba ni se envía.
- **Modo demostración**: controles y escenarios (muy cerca, poca luz, encorvado, miro a un lado, cabeza ladeada, me levanto, con sueño, cierro los ojos, bostezo, cabezada) para demostrar las alertas sin cámara.
- **ESP32 + sensores**: simulado. Envía el mismo JSON, lo que ilustra el requisito RNF-04.

## Cómo ejecutarlo

La cámara exige un contexto seguro, así que hay que servirlo en `localhost`:

```sh
python3 -m http.server 8765
```

Después abre <http://localhost:8765>, pulsa **Configurar** y sigue los pasos. Los primeros 30 s el sistema aprende cómo son tus ojos abiertos.

Hace falta conexión a internet la primera vez para descargar el modelo de MediaPipe.

### Con cuentas de usuario, para toda la red local

```sh
python3 servidor/servidor.py
```

- En este equipo: <http://localhost:8765>. Desde otros dispositivos de la misma red: `https://<ip-de-este-equipo>:8443`. La primera vez el navegador avisa de que el certificado no es oficial (lo genera el propio servidor); hay que aceptarlo para seguir. Por HTTPS la cámara funciona también en esos dispositivos.
- Cada persona crea su cuenta con usuario y contraseña. Sus ajustes, calibración e historial se guardan en el servidor y los ve desde cualquier dispositivo.
- Las contraseñas se guardan con scrypt, nunca en claro. La cara se sigue analizando en el navegador de cada uno: al servidor solo llegan números.
- Los datos van en una base SQLite en `~/.local/share/fokus-web/` (se cambia con `--datos`). El servidor solo sirve `index.html`; el resto del repositorio no queda a la vista.
- Pruebas: `python3 servidor/test_servidor.py`. Solo usa la biblioteca estándar de Python.

Abierta sin este servidor (con `http.server` o como archivo), la web funciona como antes y guarda los datos en el navegador.

## Limitaciones

- La distancia sin calibrar puede desviarse varios centímetros (riesgo R1).
- El brillo de la imagen no equivale a lux por la autoexposición de la cámara (riesgo R2).
- La detección de cansancio es orientativa, no un diagnóstico.
- El ánimo es una estimación a partir de la expresión de la cara, no un diagnóstico emocional: una cara seria no significa que estés mal, y hablar o comer mueve los mismos músculos. Solo se guardan la etiqueta y el número, nunca imágenes.
- En este prototipo, el motor de reglas y el histórico (localStorage) corren en el navegador; en el diseño los asumen Spring Boot y MySQL.
- Las sesiones marcadas como "ejemplo" en Mi semana son datos de demostración.
- Dentro de una vista previa incrustada la cámara puede estar bloqueada y puede que no se guarden datos: abre el archivo servido en `localhost`.
