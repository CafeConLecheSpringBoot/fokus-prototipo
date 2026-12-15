// Código generado con IA. Revisar antes de entregar.
package fokus.source;

import fokus.model.Reading;

/** Algo que entrega lecturas: la cámara, el modo demostración o los sensores ESP32 (simulados). */
public interface ReadingSource {
    /** @param now segundos monótonos */
    Reading read(double now);

    /** Libera lo que use la fuente (por ejemplo, el proceso de la cámara). */
    void close();
}
