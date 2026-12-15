// Código generado con IA a partir de desktop/fokus/storage.py (v0.3.1). Revisar antes de entregar.
package fokus.storage;

import fokus.logic.Calibration;
import fokus.model.AlertType;
import fokus.model.Mood;
import fokus.model.Settings;
import fokus.util.Fmt;
import fokus.util.Json;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.sql.Types;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Persistencia local en SQLite (session 1:N measurement 1:N alert; app_settings y calibration son filas únicas).
 * Usa el mismo esquema que la versión 0.3 en Python, así que abre sus bases de datos.
 */
public class Store implements AutoCloseable {

    private static final String[] SCHEMA = {
        "CREATE TABLE IF NOT EXISTS session (id INTEGER PRIMARY KEY, start_at TEXT NOT NULL, end_at TEXT,"
            + " source_mode TEXT NOT NULL, alert_count INTEGER NOT NULL DEFAULT 0, duration_s INTEGER,"
            + " present_s INTEGER, posture_fav REAL, sample INTEGER NOT NULL DEFAULT 0)",
        "CREATE TABLE IF NOT EXISTS measurement (id INTEGER PRIMARY KEY,"
            + " session_id INTEGER NOT NULL REFERENCES session(id) ON DELETE CASCADE, captured_at TEXT NOT NULL,"
            + " distance_cm REAL, light_estimate REAL, posture_score REAL, fatigue_score REAL, quality_flags TEXT)",
        "CREATE TABLE IF NOT EXISTS alert (id INTEGER PRIMARY KEY,"
            + " session_id INTEGER NOT NULL REFERENCES session(id) ON DELETE CASCADE,"
            + " measurement_id INTEGER REFERENCES measurement(id) ON DELETE SET NULL, type TEXT NOT NULL,"
            + " raised_at TEXT NOT NULL, recommendation TEXT)",
        "CREATE TABLE IF NOT EXISTS app_settings (id INTEGER PRIMARY KEY CHECK (id = 1), data TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS calibration (id INTEGER PRIMARY KEY CHECK (id = 1), data TEXT NOT NULL)",
        "CREATE INDEX IF NOT EXISTS ix_alert_session ON alert(session_id)",
        "CREATE INDEX IF NOT EXISTS ix_session_start ON session(start_at)",
        "CREATE INDEX IF NOT EXISTS ix_measurement_session ON measurement(session_id)",
    };

    /** Columnas añadidas en versiones posteriores: las bases de datos antiguas se migran al abrirlas. */
    private static final String[][] MIGRATIONS = {
        {"session", "avg_dist", "REAL"}, {"session", "avg_light", "REAL"}, {"session", "avg_post", "REAL"},
        {"session", "avg_fat", "REAL"}, {"session", "front_pct", "REAL"}, {"session", "turned_s", "INTEGER"},
        {"session", "live", "INTEGER NOT NULL DEFAULT 0"},
        {"measurement", "present", "INTEGER"}, {"measurement", "head_yaw", "REAL"},
        {"measurement", "head_pitch", "REAL"}, {"measurement", "head_roll", "REAL"},
        {"measurement", "head_pose", "TEXT"},
        {"session", "avg_mood", "REAL"}, {"session", "top_mood", "TEXT"}, {"session", "mood_mix", "TEXT"},
        {"measurement", "mood", "TEXT"}, {"measurement", "mood_valence", "REAL"},
    };

    private final Connection db;

    /** Base de datos en memoria (para las pruebas). */
    public Store() {
        this(null);
    }

    /** @param file fichero de la base de datos, o null para usar una en memoria */
    public Store(File file) {
        try {
            Class.forName("org.sqlite.JDBC");
            db = DriverManager.getConnection("jdbc:sqlite:" + (file == null ? ":memory:" : file.getPath()));
            try (Statement st = db.createStatement()) {
                st.execute("PRAGMA foreign_keys = ON");
                for (String sql : SCHEMA) {
                    st.execute(sql);
                }
            }
            for (String[] m : MIGRATIONS) {
                if (!columns(m[0]).contains(m[1])) {
                    try (Statement st = db.createStatement()) {
                        st.execute("ALTER TABLE " + m[0] + " ADD COLUMN " + m[1] + " " + m[2]);
                    }
                }
            }
        } catch (ClassNotFoundException | SQLException e) {
            throw new IllegalStateException("No se pudo abrir la base de datos: " + e.getMessage(), e);
        }
    }

    private Set<String> columns(String table) throws SQLException {
        Set<String> cols = new HashSet<String>();
        try (Statement st = db.createStatement(); ResultSet rs = st.executeQuery("PRAGMA table_info(" + table + ")")) {
            while (rs.next()) {
                cols.add(rs.getString("name"));
            }
        }
        return cols;
    }

    @Override
    public void close() {
        try {
            db.close();
        } catch (SQLException ignored) {
            // nada que hacer al cerrar
        }
    }

    // ------------------------------------------------------------ ajustes y calibración

    public Settings loadSettings() {
        String data = singleRow("app_settings");
        return data == null ? new Settings() : Settings.fromMap(Json.parseObject(data));
    }

    public void saveSettings(Settings s) {
        update("INSERT OR REPLACE INTO app_settings (id, data) VALUES (1, ?)", Json.write(s.toMap()));
    }

    public Calibration loadCalibration() {
        String data = singleRow("calibration");
        return data == null ? null : Calibration.fromMap(Json.parseObject(data));
    }

    public void saveCalibration(Calibration cal) {
        if (cal == null) {
            update("DELETE FROM calibration");
        } else {
            update("INSERT OR REPLACE INTO calibration (id, data) VALUES (1, ?)", Json.write(cal.toMap()));
        }
    }

    private String singleRow(String table) {
        try (Statement st = db.createStatement();
             ResultSet rs = st.executeQuery("SELECT data FROM " + table + " WHERE id = 1")) {
            return rs.next() ? rs.getString(1) : null;
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }

    // ------------------------------------------------------------ sesiones

    public long startSession(LocalDateTime start, String mode, boolean sample) {
        return insert("INSERT INTO session (start_at, source_mode, sample, live) VALUES (?, ?, ?, ?)",
                Fmt.iso(start), mode, sample ? 1 : 0, sample ? 0 : 1);
    }

    public long addMeasurement(long sessionId, LocalDateTime at, Map<String, Object> p) {
        Object flags = p.get("qualityFlags");
        Object present = p.get("present");
        return insert("INSERT INTO measurement (session_id, captured_at, distance_cm, light_estimate,"
                        + " posture_score, fatigue_score, quality_flags, present, head_yaw, head_pitch, head_roll,"
                        + " head_pose, mood, mood_valence) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                sessionId, Fmt.iso(at), p.get("distanceCm"), p.get("lightEstimate"), p.get("postureScore"),
                p.get("fatigueScore"), Json.write(flags == null ? new LinkedHashMap<String, Object>() : flags),
                present == null ? null : (Boolean.TRUE.equals(present) ? 1 : 0),
                p.get("headYawDeg"), p.get("headPitchDeg"), p.get("headRollDeg"), p.get("headPose"),
                p.get("moodLabel"), p.get("moodValence"));
    }

    public void addAlert(long sessionId, String kind, LocalDateTime at, Long measurementId) {
        insert("INSERT INTO alert (session_id, measurement_id, type, raised_at, recommendation) VALUES (?, ?, ?, ?, ?)",
                sessionId, measurementId, kind, Fmt.iso(at), AlertType.byKey(kind).advice);
    }

    /**
     * Guarda el estado de la sesión. Se llama cada pocos segundos mientras dura (live = true)
     * y al terminar (live = false): si la app se cierra de golpe, lo medido no se pierde.
     */
    public void updateSession(long sessionId, LocalDateTime at, int durationS, Integer presentS, Double postureFav,
                              Map<String, Object> stats, boolean live) {
        Map<String, Object> st = stats == null ? new LinkedHashMap<String, Object>() : stats;
        long n = scalar("SELECT COUNT(*) FROM alert WHERE session_id = ?", sessionId);
        Object mix = st.get("mood_mix");
        update("UPDATE session SET end_at = ?, duration_s = ?, present_s = ?, posture_fav = ?, alert_count = ?,"
                        + " avg_dist = ?, avg_light = ?, avg_post = ?, avg_fat = ?, front_pct = ?, turned_s = ?,"
                        + " live = ?, avg_mood = ?, top_mood = ?, mood_mix = ? WHERE id = ?",
                Fmt.iso(at), durationS, presentS, postureFav, n, st.get("avg_dist"), st.get("avg_light"),
                st.get("avg_post"), st.get("avg_fat"), st.get("front_pct"), st.get("turned_s"), live ? 1 : 0,
                st.get("avg_mood"), st.get("top_mood"),
                mix instanceof Map && !((Map<?, ?>) mix).isEmpty() ? Json.write(mix) : null, sessionId);
    }

    public void endSession(long sessionId, LocalDateTime end, int durationS, Integer presentS, Double postureFav,
                           Map<String, Object> stats) {
        updateSession(sessionId, end, durationS, presentS, postureFav, stats, false);
    }

    /** Al arrancar: las sesiones que quedaron abiertas se dan por terminadas; las vacías se borran. */
    public void closeOpenSessions() {
        update("DELETE FROM session WHERE live = 1 AND duration_s IS NULL");
        update("UPDATE session SET live = 0 WHERE live = 1");
    }

    public void discardSession(long sessionId) {
        update("DELETE FROM session WHERE id = ?", sessionId);
    }

    public List<SessionRow> sessionsSince(LocalDateTime since) {
        List<SessionRow> out = new ArrayList<SessionRow>();
        try (PreparedStatement ps = db.prepareStatement(
                "SELECT * FROM session WHERE start_at >= ? AND duration_s IS NOT NULL ORDER BY start_at DESC")) {
            ps.setString(1, Fmt.iso(since));
            try (ResultSet r = ps.executeQuery()) {
                while (r.next()) {
                    out.add(readSession(r));
                }
            }
            for (SessionRow row : out) {
                for (AlertType t : AlertType.values()) {
                    row.counts.put(t.key, 0);
                }
                try (PreparedStatement a = db.prepareStatement(
                        "SELECT type, COUNT(*) n FROM alert WHERE session_id = ? GROUP BY type")) {
                    a.setLong(1, row.id);
                    try (ResultSet ar = a.executeQuery()) {
                        while (ar.next()) {
                            row.counts.put(ar.getString("type"), ar.getInt("n"));
                        }
                    }
                }
            }
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
        return out;
    }

    private SessionRow readSession(ResultSet r) throws SQLException {
        SessionRow s = new SessionRow();
        s.id = r.getLong("id");
        s.start = Fmt.parseIso(r.getString("start_at"));
        s.source = r.getString("source_mode");
        s.durationS = r.getInt("duration_s");
        s.presentS = intOrNull(r, "present_s");
        s.fav = dblOrNull(r, "posture_fav");
        s.sample = r.getInt("sample") != 0;
        s.live = r.getInt("live") != 0;
        s.avgDist = dblOrNull(r, "avg_dist");
        s.avgLight = dblOrNull(r, "avg_light");
        s.avgPost = dblOrNull(r, "avg_post");
        s.avgFat = dblOrNull(r, "avg_fat");
        s.frontPct = dblOrNull(r, "front_pct");
        s.turnedS = intOrNull(r, "turned_s");
        s.avgMood = dblOrNull(r, "avg_mood");
        s.topMood = r.getString("top_mood");
        String mix = r.getString("mood_mix");
        if (mix != null) {
            for (Map.Entry<String, Object> e : Json.parseObject(mix).entrySet()) {
                s.moodMix.put(e.getKey(), ((Number) e.getValue()).intValue());
            }
        }
        return s;
    }

    /** Última sesión real y sus medidas agrupadas por minuto. Devuelve null si no hay ninguna. */
    public LastSession lastSessionMinutes() {
        try (Statement st = db.createStatement();
             ResultSet r = st.executeQuery("SELECT * FROM session WHERE sample = 0 AND duration_s IS NOT NULL"
                     + " ORDER BY start_at DESC LIMIT 1")) {
            if (!r.next()) {
                return null;
            }
            LastSession ls = new LastSession();
            ls.id = r.getLong("id");
            ls.start = Fmt.parseIso(r.getString("start_at"));
            ls.durationS = r.getInt("duration_s");
            ls.live = r.getInt("live") != 0;
            try (PreparedStatement ps = db.prepareStatement(
                    "SELECT substr(captured_at, 1, 16) AS t, AVG(posture_score) AS p, AVG(fatigue_score) AS f,"
                            + " AVG(mood_valence) AS a, AVG(distance_cm) AS d,"
                            + " 100.0 * SUM(CASE WHEN head_pose IN ('front', 'down') THEN 1 ELSE 0 END)"
                            + "   / NULLIF(SUM(CASE WHEN head_pose IS NOT NULL THEN 1 ELSE 0 END), 0) AS h"
                            + " FROM measurement WHERE session_id = ? GROUP BY t ORDER BY t")) {
                ps.setLong(1, ls.id);
                try (ResultSet m = ps.executeQuery()) {
                    while (m.next()) {
                        MinuteRow row = new MinuteRow();
                        row.t = Fmt.parseIso(m.getString("t") + ":00");
                        row.posture = dblOrNull(m, "p");
                        row.fatigue = dblOrNull(m, "f");
                        row.mood = dblOrNull(m, "a");
                        row.distance = dblOrNull(m, "d");
                        row.headFront = dblOrNull(m, "h");
                        ls.minutes.add(row);
                    }
                }
            }
            return ls;
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }

    /** La última sesión y su evolución minuto a minuto. */
    public static class LastSession {
        public long id;
        public LocalDateTime start;
        public int durationS;
        public boolean live;
        public final List<MinuteRow> minutes = new ArrayList<MinuteRow>();
    }

    public void deleteAll() {
        update("DELETE FROM session");
    }

    public boolean hasSamples() {
        return scalar("SELECT COUNT(*) FROM session WHERE sample = 1") > 0;
    }

    public void deleteSamples() {
        update("DELETE FROM session WHERE sample = 1");
    }

    // ------------------------------------------------------------ CSV

    /** Cabecera del CSV exportado. */
    public static List<String> csvHeader() {
        List<String> h = new ArrayList<String>();
        h.add("inicio");
        h.add("fuente");
        h.add("duracion_s");
        h.add("presente_s");
        h.add("avisos");
        for (AlertType t : AlertType.values()) {
            h.add(t.key);
        }
        String[] rest = {"buena_postura_pct", "distancia_media_cm", "luz_media", "postura_media", "cabeza_frente_pct",
            "cabeza_girada_s", "cansancio_medio", "animo_medio", "animo_dominante"};
        for (String r : rest) {
            h.add(r);
        }
        for (Mood m : Mood.values()) {
            h.add("animo_" + m.key + "_s");
        }
        h.add("ejemplo");
        return h;
    }

    /** Exporta todas las sesiones a CSV (separado por comas, UTF-8 con BOM para Excel). */
    public int exportCsv(File file) throws IOException {
        List<SessionRow> rows = sessionsSince(LocalDateTime.of(1970, 1, 1, 0, 0));
        try (PrintWriter w = new PrintWriter(new OutputStreamWriter(new FileOutputStream(file),
                StandardCharsets.UTF_8))) {
            w.print('﻿');
            w.print(CsvFile.line(csvHeader()) + "\r\n");
            for (int k = rows.size() - 1; k >= 0; k--) {   // de la más antigua a la más reciente
                SessionRow r = rows.get(k);
                List<String> c = new ArrayList<String>();
                c.add(Fmt.iso(r.start));
                c.add(r.source);
                c.add(String.valueOf(r.durationS));
                c.add(str(r.presentS));
                c.add(String.valueOf(r.alertTotal()));
                for (AlertType t : AlertType.values()) {
                    Integer n = r.counts.get(t.key);
                    c.add(String.valueOf(n == null ? 0 : n));
                }
                c.add(str(r.fav));
                c.add(str(r.avgDist));
                c.add(str(r.avgLight));
                c.add(str(r.avgPost));
                c.add(str(r.frontPct));
                c.add(str(r.turnedS));
                c.add(str(r.avgFat));
                c.add(str(r.avgMood));
                c.add(r.topMood == null ? "" : r.topMood);
                for (Mood m : Mood.values()) {
                    Integer n = r.moodMix.get(m.key);
                    c.add(String.valueOf(n == null ? 0 : n));
                }
                c.add(r.sample ? "1" : "0");
                w.print(CsvFile.line(c) + "\r\n");
            }
        }
        return rows.size();
    }

    private static String str(Object o) {
        return o == null ? "" : String.valueOf(o);
    }

    // ------------------------------------------------------------ sesiones de ejemplo

    /** Seis sesiones de ejemplo en los días anteriores, marcadas como sample, si la base está vacía. */
    public void seedSamplesIfEmpty(LocalDateTime now) {
        if (scalar("SELECT COUNT(*) FROM session") > 0) {
            return;
        }
        int[][] data = {{3, 1, 2, 1, 108, 82, 66, 78, 22}, {5, 2, 1, 3, 135, 74, 61, 70, 31},
            {2, 0, 1, 2, 96, 88, 68, 84, 18}, {6, 3, 4, 4, 152, 69, 57, 63, 38},
            {1, 1, 0, 1, 64, 91, 70, 88, 15}, {4, 2, 2, 2, 121, 79, 63, 75, 27}};
        Object[][] moods = {
            {58, "calm", new Object[] {"calm", 3600, "happy", 1500, "focus", 1200, "tense", 180}},
            {47, "focus", new Object[] {"focus", 3900, "calm", 2600, "tense", 1100, "happy", 500}},
            {63, "happy", new Object[] {"happy", 2500, "calm", 2300, "focus", 800}},
            {50, "calm", new Object[] {}},
            {66, "happy", new Object[] {"happy", 1900, "calm", 1500, "surprise", 200}},
            {44, "focus", new Object[] {"focus", 3000, "tense", 1700, "calm", 1900, "low", 600}},
        };
        String[] kinds = {"dist", "light", "post", "brk", "head"};
        LocalDateTime midnight = now.toLocalDate().atStartOfDay();
        for (int i = 0; i < data.length; i++) {
            int[] d = data[i];
            LocalDateTime start = midnight.minusDays(6 - i).plusHours(9 + i % 3).plusMinutes(15);
            boolean esp = i % 4 == 3;
            long sid = startSession(start, esp ? "ESP32" : "WEBCAM", true);
            int[] n = {d[0], d[1], d[2], d[3], i % 3};
            for (int k = 0; k < kinds.length; k++) {
                for (int j = 0; j < n[k]; j++) {
                    addAlert(sid, kinds[k], start.plusMinutes(10 + j * 17L), null);
                }
            }
            int mins = d[4];
            Map<String, Object> stats = new LinkedHashMap<String, Object>();
            stats.put("avg_dist", (double) d[6]);
            stats.put("avg_post", (double) (d[5] - 6));
            stats.put("front_pct", esp ? null : (double) d[7]);
            stats.put("avg_fat", esp ? null : (double) d[8]);
            if (!esp) {
                stats.put("avg_mood", ((Integer) moods[i][0]).doubleValue());
                stats.put("top_mood", moods[i][1]);
                Object[] mix = (Object[]) moods[i][2];
                Map<String, Object> m = new LinkedHashMap<String, Object>();
                for (int k = 0; k < mix.length; k += 2) {
                    m.put((String) mix[k], mix[k + 1]);
                }
                stats.put("mood_mix", m);
            }
            endSession(sid, start.plusMinutes(mins), mins * 60,
                    (int) Math.round(mins * 60 * (0.84 + i % 3 * 0.05)), (double) d[5], stats);
        }
    }

    // ------------------------------------------------------------ ayudas JDBC

    private void bind(PreparedStatement ps, Object... args) throws SQLException {
        for (int k = 0; k < args.length; k++) {
            Object a = args[k];
            if (a == null) {
                ps.setNull(k + 1, Types.NULL);
            } else if (a instanceof Integer || a instanceof Long) {
                ps.setLong(k + 1, ((Number) a).longValue());
            } else if (a instanceof Number) {
                ps.setDouble(k + 1, ((Number) a).doubleValue());
            } else {
                ps.setString(k + 1, String.valueOf(a));
            }
        }
    }

    private void update(String sql, Object... args) {
        try (PreparedStatement ps = db.prepareStatement(sql)) {
            bind(ps, args);
            ps.executeUpdate();
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }

    private long insert(String sql, Object... args) {
        try (PreparedStatement ps = db.prepareStatement(sql)) {
            bind(ps, args);
            ps.executeUpdate();
            try (Statement st = db.createStatement(); ResultSet rs = st.executeQuery("SELECT last_insert_rowid()")) {
                return rs.next() ? rs.getLong(1) : -1;
            }
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }

    private long scalar(String sql, Object... args) {
        try (PreparedStatement ps = db.prepareStatement(sql)) {
            bind(ps, args);
            try (ResultSet rs = ps.executeQuery()) {
                return rs.next() ? rs.getLong(1) : 0;
            }
        } catch (SQLException e) {
            throw new IllegalStateException(e);
        }
    }

    private static Double dblOrNull(ResultSet r, String col) throws SQLException {
        double v = r.getDouble(col);
        return r.wasNull() ? null : v;
    }

    private static Integer intOrNull(ResultSet r, String col) throws SQLException {
        int v = r.getInt(col);
        return r.wasNull() ? null : v;
    }
}
