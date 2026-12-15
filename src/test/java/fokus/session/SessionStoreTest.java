// Código generado con IA a partir de desktop/tests/test_logic.py (v0.3.1). Revisar antes de entregar.
package fokus.session;

import fokus.model.Mood;
import fokus.model.Reading;
import fokus.model.Settings;
import fokus.source.SimSource;
import fokus.storage.CsvFile;
import fokus.storage.MinuteRow;
import fokus.storage.SessionRow;
import fokus.storage.Store;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.Statement;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

public class SessionStoreTest {
    static final LocalDateTime T0 = LocalDateTime.of(2026, 12, 10, 10, 0, 0);

    @Rule
    public TemporaryFolder tmp = new TemporaryFolder();

    @Test
    public void avisaGuardaYTermina() {
        Store store = new Store();
        Settings s = new Settings();
        s.persistS = 3;
        Session sess = new Session(store, s, "SIMULATED", T0);
        SimSource sim = new SimSource(false, new Random(1));
        sim.d = 40;
        List<String> raised = new ArrayList<String>();
        TickResult r = null;
        for (int i = 0; i < 10; i++) {
            r = sess.tick(sim.read(i), i, T0.plusSeconds(i));
            raised.addAll(r.raised);
        }
        assertTrue(raised.contains("dist"));
        assertEquals("SIMULATED", r.payload.get("sourceMode"));
        assertNotNull(r.payload.get("fatigueScore"));
        assertTrue(sess.end(T0.plusSeconds(10)));
        List<SessionRow> rows = store.sessionsSince(T0.minusDays(1));
        assertEquals(1, rows.size());
        assertTrue(rows.get(0).counts.get("dist") >= 1);
        assertEquals(10, rows.get(0).durationS);
    }

    @Test
    public void cuentaLaAusencia() {
        Store store = new Store();
        Settings s = new Settings();
        s.awayS = 5;
        Session sess = new Session(store, s, "SIMULATED", T0);
        Reading away = Reading.away(50.0);
        List<TickResult> res = new ArrayList<TickResult>();
        for (int i = 0; i < 6; i++) {
            res.add(sess.tick(away, i, T0));
        }
        assertFalse(res.get(3).away);
        assertTrue(res.get(5).away);
        assertEquals(6, sess.awayS);
        assertEquals(0, sess.presentS);
    }

    @Test
    public void unaSesionCortaSeDescarta() {
        Store store = new Store();
        Session sess = new Session(store, new Settings(), "SIMULATED", T0);
        assertFalse(sess.end(T0));
        assertTrue(store.sessionsSince(T0.minusDays(1)).isEmpty());
    }

    @Test
    public void ajustesYDatosDeEjemplo() {
        Store store = new Store();
        Settings s = new Settings();
        s.minDist = 55;
        s.source = "cam";
        store.saveSettings(s);
        assertEquals(55, store.loadSettings().minDist, 1e-9);
        assertEquals("cam", store.loadSettings().source);
        store.seedSamplesIfEmpty(T0);
        assertEquals(6, store.sessionsSince(T0.minusDays(7)).size());
        store.deleteSamples();
        assertFalse(store.hasSamples());
    }

    @Test
    public void avisaSiLaCabezaSigueGiradaYDaLosAngulos() {
        Store store = new Store();
        Settings s = new Settings();
        s.persistS = 3;
        Session sess = new Session(store, s, "SIMULATED", T0);
        SimSource sim = new SimSource(false, new Random(2));
        sim.yaw = 35;
        List<String> raised = new ArrayList<String>();
        TickResult r = null;
        for (int i = 0; i < 25; i++) {
            r = sess.tick(sim.read(i), i, T0.plusSeconds(i));
            raised.addAll(r.raised);
        }
        assertTrue(raised.contains("head"));
        assertEquals("turn", r.payload.get("headPose"));
        assertTrue(((Number) r.payload.get("headYawDeg")).doubleValue() > 25);
        assertNotNull(r.payload.get("headToCameraDeg"));
        assertTrue(((Number) sess.stats().get("front_pct")).doubleValue() < 50);
    }

    @Test
    public void laSesionEnCursoSeGuardaYSeVeEnElResumen() {
        Store store = new Store();
        Session sess = new Session(store, new Settings(), "SIMULATED", T0);
        SimSource sim = new SimSource(false, new Random(3));
        for (int i = 0; i < 12; i++) {
            sess.tick(sim.read(i), i, T0.plusSeconds(i));
        }
        List<SessionRow> rows = store.sessionsSince(T0.minusDays(1));
        assertEquals(1, rows.size());
        assertTrue(rows.get(0).live);
        assertEquals(10, rows.get(0).durationS);
        assertNotNull(rows.get(0).avgDist);
        Store.LastSession last = store.lastSessionMinutes();
        assertTrue(last.live);
        assertFalse(last.minutes.isEmpty());
        assertNotNull(last.minutes.get(0).headFront);
        store.closeOpenSessions();
        rows = store.sessionsSince(T0.minusDays(1));
        assertFalse(rows.get(0).live);
        assertEquals(10, rows.get(0).durationS);
    }

    @Test
    public void migraUnaBaseDeDatosDeLaV01() throws Exception {
        File path = tmp.newFile("old.db");
        try (Connection db = DriverManager.getConnection("jdbc:sqlite:" + path.getPath());
             Statement st = db.createStatement()) {
            st.executeUpdate("CREATE TABLE session (id INTEGER PRIMARY KEY, start_at TEXT NOT NULL, end_at TEXT, "
                    + "source_mode TEXT NOT NULL, alert_count INTEGER NOT NULL DEFAULT 0, duration_s INTEGER, "
                    + "present_s INTEGER, posture_fav REAL, sample INTEGER NOT NULL DEFAULT 0)");
            st.executeUpdate("INSERT INTO session (start_at, end_at, source_mode, duration_s) VALUES "
                    + "('2026-12-09T10:00:00', '2026-12-09T11:00:00', 'WEBCAM', 3600)");
        }
        try (Store store = new Store(path)) {
            List<SessionRow> rows = store.sessionsSince(LocalDateTime.of(2026, 12, 1, 0, 0));
            assertEquals(1, rows.size());
            assertEquals(3600, rows.get(0).durationS);
            assertNull(rows.get(0).frontPct);
            File out = new File(tmp.getRoot(), "out.csv");
            assertEquals(1, store.exportCsv(out));
            String text = new String(Files.readAllBytes(out.toPath()), StandardCharsets.UTF_8);
            assertTrue(text.contains("cabeza_frente_pct"));
            // el CSV exportado se puede volver a abrir y leer
            CsvFile csv = CsvFile.read(out);
            assertEquals(Store.csvHeader(), csv.header);
            assertEquals(1, csv.rows.size());
        }
    }

    @Test
    public void informaDelAnimoGuardaLaMezclaYAvisaSiHayTension() {
        Store store = new Store();
        Session sess = new Session(store, new Settings(), "SIMULATED", T0);
        SimSource sim = new SimSource(false, new Random(4));
        sim.mood = "happy";
        TickResult r = null;
        for (int i = 0; i < 20; i++) {
            r = sess.tick(sim.read(i), i, T0.plusSeconds(i));
        }
        assertEquals("happy", r.payload.get("moodLabel"));
        assertTrue(((Number) r.payload.get("moodValence")).intValue() > 60);
        sim.mood = "tense";
        List<String> raised = new ArrayList<String>();
        for (int i = 20; i < 160; i++) {
            r = sess.tick(sim.read(i), i, T0.plusSeconds(i));
            raised.addAll(r.raised);
        }
        assertEquals("tense", r.payload.get("moodLabel"));
        assertEquals(1, Collections.frequency(raised, "mood"));
        sess.end(T0.plusSeconds(160));
        SessionRow row = store.sessionsSince(T0.minusDays(1)).get(0);
        assertEquals("tense", row.topMood);
        assertTrue(row.moodMix.get("happy") >= 15);
        assertNotNull(row.avgMood);
        boolean anyMood = false;
        for (MinuteRow m : store.lastSessionMinutes().minutes) {
            anyMood |= m.mood != null;
        }
        assertTrue(anyMood);
        for (String k : row.moodMix.keySet()) {
            assertNotNull(Mood.byKey(k));
        }
    }

    @Test
    public void losSensoresNoMidenElAnimo() {
        assertNull(new SimSource(true, new Random(5)).read(0).mood);
    }
}
