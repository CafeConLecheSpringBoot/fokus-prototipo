// Código generado con IA a partir de desktop/fokus/model.py (v0.3.1). Revisar antes de entregar.
package fokus.model;

import java.util.LinkedHashMap;
import java.util.Map;

/** Ajustes del usuario. Se guardan en SQLite como texto JSON. */
public class Settings {
    public double minDist = 60;
    public double minLight = 35;
    public double posMin = 70;
    public int pomoMin = 25;
    public int breakMin = 5;
    public int persistS = 10;
    public int cooldownS = 60;
    public double sleepS = 2;
    public double fatMax = 60;
    public int awayS = 30;
    public double headMax = 25;
    public String sens = "normal";
    public boolean welcomed = false;
    public boolean alerts = true;
    public boolean sound = true;
    /** "cam" (cámara), "sim" (demostración) o "esp" (sensores ESP32 simulados). */
    public String source = "sim";
    public int cameraIndex = 0;

    public static final int[][] POMOS = {{25, 5}, {50, 10}, {90, 15}};

    public void applySensitivity(Sensitivity s) {
        sens = s.key;
        persistS = s.persistS;
        cooldownS = s.cooldownS;
        fatMax = s.fatMax;
        sleepS = s.sleepS;
    }

    /** Valor numérico de un ajuste por su clave (la misma que en el JSON guardado). */
    public double get(String key) {
        Object v = toMap().get(key);
        return v instanceof Number ? ((Number) v).doubleValue() : 0;
    }

    /** Cambia un ajuste numérico por su clave, en este mismo objeto. */
    public void set(String key, double v) {
        switch (key) {
            case "min_dist": minDist = v; break;
            case "min_light": minLight = v; break;
            case "pos_min": posMin = v; break;
            case "pomo_min": pomoMin = (int) Math.round(v); break;
            case "break_min": breakMin = (int) Math.round(v); break;
            case "persist_s": persistS = (int) Math.round(v); break;
            case "cooldown_s": cooldownS = (int) Math.round(v); break;
            case "sleep_s": sleepS = v; break;
            case "fat_max": fatMax = v; break;
            case "away_s": awayS = (int) Math.round(v); break;
            case "head_max": headMax = v; break;
            case "camera_index": cameraIndex = (int) Math.round(v); break;
            default: throw new IllegalArgumentException("Ajuste desconocido: " + key);
        }
    }

    public Settings copy() {
        return fromMap(toMap());
    }

    public Map<String, Object> toMap() {
        Map<String, Object> m = new LinkedHashMap<String, Object>();
        m.put("min_dist", minDist);
        m.put("min_light", minLight);
        m.put("pos_min", posMin);
        m.put("pomo_min", pomoMin);
        m.put("break_min", breakMin);
        m.put("persist_s", persistS);
        m.put("cooldown_s", cooldownS);
        m.put("sleep_s", sleepS);
        m.put("fat_max", fatMax);
        m.put("away_s", awayS);
        m.put("head_max", headMax);
        m.put("sens", sens);
        m.put("welcomed", welcomed);
        m.put("alerts", alerts);
        m.put("sound", sound);
        m.put("source", source);
        m.put("camera_index", cameraIndex);
        return m;
    }

    /** Lee los ajustes guardados; las claves que falten se quedan con su valor por defecto. */
    public static Settings fromMap(Map<String, Object> m) {
        Settings s = new Settings();
        s.minDist = num(m, "min_dist", s.minDist);
        s.minLight = num(m, "min_light", s.minLight);
        s.posMin = num(m, "pos_min", s.posMin);
        s.pomoMin = (int) num(m, "pomo_min", s.pomoMin);
        s.breakMin = (int) num(m, "break_min", s.breakMin);
        s.persistS = (int) num(m, "persist_s", s.persistS);
        s.cooldownS = (int) num(m, "cooldown_s", s.cooldownS);
        s.sleepS = num(m, "sleep_s", s.sleepS);
        s.fatMax = num(m, "fat_max", s.fatMax);
        s.awayS = (int) num(m, "away_s", s.awayS);
        s.headMax = num(m, "head_max", s.headMax);
        s.sens = str(m, "sens", s.sens);
        s.welcomed = bool(m, "welcomed", s.welcomed);
        s.alerts = bool(m, "alerts", s.alerts);
        s.sound = bool(m, "sound", s.sound);
        s.source = str(m, "source", s.source);
        s.cameraIndex = (int) num(m, "camera_index", s.cameraIndex);
        return s;
    }

    private static double num(Map<String, Object> m, String k, double def) {
        Object v = m.get(k);
        return v instanceof Number ? ((Number) v).doubleValue() : def;
    }

    private static String str(Map<String, Object> m, String k, String def) {
        Object v = m.get(k);
        return v instanceof String ? (String) v : def;
    }

    private static boolean bool(Map<String, Object> m, String k, boolean def) {
        Object v = m.get(k);
        return v instanceof Boolean ? (Boolean) v : def;
    }
}
