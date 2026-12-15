# Fokus · prototipo

Aplicación de escritorio que cuida tu vista, tu postura y tu descanso mientras trabajas con el ordenador. Proyecto de Informática I, Universidad Europea.

Desde la versión 0.4 está hecha en **Java 8 con JavaFX**. Solo el análisis de la cámara es un pequeño programa en Python ([`camara/`](camara/)), porque MediaPipe no existe para Java de escritorio. Sin cámara, la aplicación funciona entera en modo demostración.

## Ejecutarla

Hace falta un **JDK 8 que incluya JavaFX**: [Liberica JDK 8 Full](https://bell-sw.com/pages/downloads/#jdk-8-lts) o [Zulu 8 FX](https://www.azul.com/downloads/?version=java-8-lts&package=jdk-fx). El JDK 8 de Oracle ya no trae JavaFX. También [Maven](https://maven.apache.org/) 3.6 o superior.

Desde la raíz del repositorio:

```sh
mvn package
java -jar target/fokus.jar
```

`mvn package` compila, pasa los tests y deja un único `target/fokus.jar` con SQLite dentro. La primera vez se abre la configuración guiada; si eliges **Modo demostración** no hace falta nada más.

Para ver en clase una aplicación «limpia», sin tocar tus datos, usa otra carpeta de datos:

```sh
java -Dfokus.datos=demo-datos -jar target/fokus.jar
```

Prueba rápida sin ventana (la usa la integración continua): `java -jar target/fokus.jar --selftest`.

### Con la cámara (opcional)

Necesita Python 3.10–3.12 con OpenCV y MediaPipe:

```sh
pip install -r camara/requirements.txt
```

Ejecuta el jar **desde la raíz del repositorio** para que encuentre `camara/fokus_camara.py`. Si tu Python no se llama `py` (Windows) o `python3`, indícalo con `-Dfokus.python=ruta/a/python`.

El programa de Python solo lee la cámara y envía, 10 veces por segundo, los puntos de la cara en una línea JSON. Todos los cálculos (distancia, postura, cabeza, cansancio, ánimo y avisos) se hacen en Java. La imagen no se graba ni se envía a ningún sitio.

## Qué hace

- **Ahora**: un resumen de «¿cómo voy?» y seis comprobaciones (distancia, luz, postura, cabeza, cansancio y ánimo) con «Bien / Atención / Corrige». Incluye el Pomodoro, los avisos de la sesión (cada uno se puede marcar como entendido o silenciar 15 min) y «No molestar 30 min». El aviso de sueño nunca se silencia.
- **Mi semana**: tu punto débil de la semana, seis indicadores, el ánimo de la semana, el tiempo y los avisos por día, tu última sesión minuto a minuto, consejos y el historial.
  - **Descargar mis datos (CSV)** guarda todas las sesiones en un fichero de texto.
  - **Abrir un CSV…** lee un fichero CSV, lo separa en columnas y lo muestra en una tabla.
- **Ajustes**: de dónde salen los datos (cámara, demostración o sensores ESP32 simulados), la sensibilidad de los avisos, los bloques de concentración y todos los umbrales.
- **Configuración guiada**: bienvenida, elegir la fuente, calibración en directo con cuenta atrás y resumen.

Las sesiones se guardan cada 10 segundos, así que no se pierden si la aplicación se cierra de golpe. Los datos están en SQLite, en `%APPDATA%\Fokus` (Windows), `~/Library/Application Support/Fokus` (macOS) o `~/.local/share/fokus` (Linux). Es la misma base de datos que usaba la versión 0.3, así que se conserva el historial.

## Cómo está organizado el código

| Paquete | Qué contiene |
|---|---|
| `fokus.model` | Datos: ajustes, lecturas, tipos de aviso, estados de ánimo y sensibilidad |
| `fokus.logic` | Cálculos: geometría de la cara, distancia, postura, giro de cabeza, luz, cansancio, ánimo, motor de reglas y Pomodoro |
| `fokus.session` | Una sesión de trabajo: junta una lectura por segundo, aplica las reglas y guarda |
| `fokus.source` | De dónde vienen las lecturas: simulación, sensores ESP32 simulados o cámara (proceso de Python) |
| `fokus.storage` | SQLite (JDBC), exportar a CSV y leer ficheros CSV |
| `fokus.ui` | Interfaz JavaFX: ventana principal, las tres pantallas, el asistente, widgets y avisos |
| `fokus.util` | JSON, formatos de fecha y carpeta de datos |

Los tests están en `src/test/java` (JUnit 4, `mvn test`).

## Librerías externas

- [JavaFX](https://openjfx.io/) (incluida en el JDK): interfaz gráfica.
- [sqlite-jdbc](https://github.com/xerial/sqlite-jdbc): base de datos local.
- [JUnit 4](https://junit.org/junit4/): tests.
- En `camara/`: [OpenCV](https://opencv.org/), [MediaPipe Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker) y NumPy. El modelo `face_landmarker.task` es de Google (Apache 2.0).

## Uso de IA

El paso de Python a Java (versión 0.4) se hizo con ayuda de una herramienta de IA. Cada fichero generado lo indica en su primera línea, junto con el fichero de Python del que sale.

## Versiones anteriores

- **v0.1.0 – v0.3.1**: aplicación de escritorio en Python (PySide6), versión web y servidor de cuentas. Siguen en las [etiquetas](https://github.com/caffeinejourney/fokus-prototipo/tags) y en [Releases](https://github.com/caffeinejourney/fokus-prototipo/releases).
- La maqueta web de una sola página está en [`docs/maqueta-web/`](docs/maqueta-web/index.html). Es la idea de la versión web para Proyecto de Informática II (Spring Boot y MySQL).

## Limitaciones

- Sin calibrar, la distancia puede desviarse varios centímetros.
- La luz se mide con el brillo de la imagen, no en lux, y la exposición automática de la cámara la altera.
- El cansancio y el ánimo son estimaciones orientativas, no un diagnóstico. Solo se guardan la etiqueta y el número, nunca imágenes.
- Los sensores ESP32 están simulados: envían el mismo JSON que enviaría el dispositivo real.
- Las sesiones marcadas como «ejemplo» en «Mi semana» son datos de demostración y se pueden quitar.
