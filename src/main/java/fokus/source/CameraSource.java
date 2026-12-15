// Código generado con IA. Revisar antes de entregar.
package fokus.source;

import fokus.logic.Calibration;
import fokus.model.Reading;

import java.io.BufferedReader;
import java.io.File;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Map;

/**
 * Fuente «Con mi cámara».
 *
 * <p>Arranca camara/fokus_camara.py, que lee la webcam con OpenCV y la analiza con MediaPipe
 * (MediaPipe no existe para Java de escritorio). El proceso escribe una línea JSON por fotograma en su
 * salida estándar; aquí se lee en un hilo aparte y {@link CameraAnalyzer} hace todos los cálculos.
 */
public class CameraSource implements ReadingSource {

    /** Avisos para la interfaz. Se llaman desde el hilo lector: la interfaz debe pasar al hilo de JavaFX. */
    public interface Listener {
        void status(String msg);

        void failed(String msg);

        /** Miniatura JPEG en base64 del último fotograma, para la vista previa. */
        void preview(String jpegBase64);
    }

    private final CameraAnalyzer analyzer;
    private final int index;
    private final Listener listener;
    private Process process;
    private Thread reader;
    private volatile boolean stopped;
    /** Última línea de error de Python (sin los mensajes informativos de MediaPipe). */
    private volatile String lastError;

    /** Lee la salida de errores de Python en otro hilo: si nadie la lee, el proceso se puede bloquear. */
    private void drainErrors(final Process p) {
        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                try (java.io.BufferedReader r = new java.io.BufferedReader(new java.io.InputStreamReader(
                        p.getErrorStream(), java.nio.charset.StandardCharsets.UTF_8))) {
                    String line;
                    while ((line = r.readLine()) != null) {
                        System.err.println("[camara] " + line);
                        String l = line.trim();
                        if (l.matches("^[A-Za-z]*(Error|Exception)\\b.*")) {
                            lastError = l;
                        }
                    }
                } catch (IOException ignored) {
                    // el proceso se ha cerrado
                }
            }
        }, "fokus-camara-err");
        t.setDaemon(true);
        t.start();
    }

    public CameraSource(int index, Calibration calibration, Listener listener) {
        this.index = index;
        this.analyzer = new CameraAnalyzer(calibration);
        this.listener = listener;
    }

    public CameraAnalyzer analyzer() {
        return analyzer;
    }

    /** Busca el script de la cámara junto al programa o en la carpeta de trabajo. */
    public static File findScript() {
        String prop = System.getProperty("fokus.camara");
        if (prop != null) {
            return new File(prop);
        }
        List<File> candidates = new ArrayList<File>();
        candidates.add(new File("camara/fokus_camara.py"));
        try {
            File jar = new File(CameraSource.class.getProtectionDomain().getCodeSource().getLocation().toURI());
            File dir = jar.getParentFile();
            for (int k = 0; k < 3 && dir != null; k++) {
                candidates.add(new File(dir, "camara/fokus_camara.py"));
                dir = dir.getParentFile();
            }
        } catch (Exception ignored) {
            // sin ubicación del jar: solo se mira la carpeta de trabajo
        }
        for (File f : candidates) {
            if (f.isFile()) {
                return f.getAbsoluteFile();
            }
        }
        return null;
    }

    /** Comandos de Python que se prueban, en orden. Se puede fijar uno con -Dfokus.python=ruta. */
    static List<List<String>> pythonCommands() {
        List<List<String>> cmds = new ArrayList<List<String>>();
        String prop = System.getProperty("fokus.python");
        if (prop != null) {
            cmds.add(Arrays.asList(prop));
            return cmds;
        }
        boolean win = System.getProperty("os.name", "").toLowerCase().contains("win");
        if (win) {
            // Primero las instalaciones de python.org por su ruta: así no depende del PATH del terminal desde
            // el que se abra Fokus (un PATH antiguo lleva al «python» falso de Microsoft Store).
            String local = System.getenv("LOCALAPPDATA");
            String[] bases = {local == null ? null : local + "\\Programs\\Python", System.getenv("ProgramFiles")};
            for (String v : new String[] {"312", "311", "310"}) {
                for (String base : bases) {
                    if (base == null) {
                        continue;
                    }
                    File exe = new File(base, "Python" + v + "\\python.exe");
                    if (exe.isFile()) {
                        cmds.add(Arrays.asList(exe.getPath()));
                    }
                }
            }
            if (local != null && new File(local, "Programs\\Python\\Launcher\\py.exe").isFile()) {
                cmds.add(Arrays.asList(new File(local, "Programs\\Python\\Launcher\\py.exe").getPath(), "-3"));
            }
            cmds.add(Arrays.asList("py", "-3.12"));
            cmds.add(Arrays.asList("py", "-3"));
            cmds.add(Arrays.asList("python"));
        } else {
            cmds.add(Arrays.asList("python3"));
            cmds.add(Arrays.asList("python"));
        }
        return cmds;
    }

    /** Arranca el proceso de la cámara. Los errores llegan por {@link Listener#failed}. */
    public void start() {
        final File script = findScript();
        if (script == null) {
            listener.failed("No se encuentra camara/fokus_camara.py. Ejecuta Fokus desde la carpeta del proyecto.");
            return;
        }
        IOException last = null;
        for (List<String> py : pythonCommands()) {
            List<String> cmd = new ArrayList<String>(py);
            cmd.add(script.getPath());
            cmd.add("--camara");
            cmd.add(String.valueOf(index));
            cmd.add("--preview");
            try {
                ProcessBuilder pb = new ProcessBuilder(cmd);
                pb.directory(script.getParentFile());
                pb.environment().put("PYTHONIOENCODING", "utf-8");
                process = pb.start();
                drainErrors(process);
                break;
            } catch (IOException e) {
                last = e;
            }
        }
        if (process == null) {
            listener.failed("No se encuentra Python 3. Instálalo y ejecuta: pip install -r camara/requirements.txt"
                    + (last == null ? "" : " (" + last.getMessage() + ")"));
            return;
        }
        listener.status("Arrancando la cámara…");
        reader = new Thread(new Runnable() {
            @Override
            public void run() {
                readLoop();
            }
        }, "fokus-camara");
        reader.setDaemon(true);
        reader.start();
    }

    private void readLoop() {
        boolean gotFrame = false;
        try (BufferedReader in = new BufferedReader(new InputStreamReader(process.getInputStream(),
                StandardCharsets.UTF_8))) {
            String line;
            while (!stopped && (line = in.readLine()) != null) {
                if (line.trim().isEmpty()) {
                    continue;
                }
                CameraFrame f;
                try {
                    f = CameraFrame.parse(line);
                } catch (RuntimeException e) {
                    continue;   // línea que no es nuestra (por ejemplo, un aviso de una librería)
                }
                if ("status".equals(f.type)) {
                    listener.status(f.msg);
                } else if ("error".equals(f.type)) {
                    listener.failed(f.msg);
                } else {
                    if (!gotFrame) {
                        gotFrame = true;
                        listener.status("Cámara activa · " + (analyzer.isCalibrated() ? "calibrada" : "sin calibrar"));
                    }
                    analyzer.feed(f, now());
                    if (f.jpeg != null) {
                        listener.preview(f.jpeg);
                    }
                }
            }
        } catch (IOException e) {
            if (!stopped) {
                listener.failed("Se ha perdido la conexión con la cámara: " + e.getMessage());
            }
        }
        if (!stopped) {
            String err = lastError;
            listener.failed("El proceso de la cámara se ha cerrado"
                    + (err != null ? ": " + err : ". Revisa que tengas instaladas las dependencias "
                    + "(pip install -r camara/requirements.txt) y el permiso de cámara del sistema."));
        }
    }

    /** Segundos monótonos, el mismo reloj que usa la interfaz. */
    public static double now() {
        return System.nanoTime() / 1e9;
    }

    @Override
    public Reading read(double now) {
        return analyzer.snapshot(now);
    }

    public Map<String, Object> previewState() {
        return analyzer.previewState();
    }

    public Calibration calibrate(double distCm) {
        return analyzer.calibrate(distCm);
    }

    @Override
    public void close() {
        stopped = true;
        if (process != null) {
            process.destroy();
        }
    }
}
