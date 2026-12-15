// Código generado con IA a partir de desktop/fokus/storage.py (v0.3.1). Revisar antes de entregar.
package fokus.storage;

import java.time.LocalDateTime;
import java.util.LinkedHashMap;
import java.util.Map;

/** Una sesión guardada, con sus avisos por tipo y sus medias. */
public class SessionRow {
    public long id;
    public LocalDateTime start;
    public String source;
    public int durationS;
    public Integer presentS;
    public Double fav;
    public Map<String, Integer> counts = new LinkedHashMap<String, Integer>();
    public boolean sample;
    public boolean live;
    public Double avgDist;
    public Double avgLight;
    public Double avgPost;
    public Double avgFat;
    public Double frontPct;
    public Integer turnedS;
    public Double avgMood;
    public String topMood;
    public Map<String, Integer> moodMix = new LinkedHashMap<String, Integer>();

    public int alertTotal() {
        int n = 0;
        for (int v : counts.values()) {
            n += v;
        }
        return n;
    }
}
