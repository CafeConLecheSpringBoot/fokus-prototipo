// Código generado con IA a partir de desktop/fokus/rules.py (v0.3.1). Revisar antes de entregar.
package fokus.logic;

/** Temporizador Pomodoro: bloques de trabajo y descanso. */
public class Pomodoro {
    public final int workS;
    public final int breakS;
    public String phase = "work";
    public int left;

    public Pomodoro(int workMin, int breakMin) {
        this.workS = workMin * 60;
        this.breakS = breakMin * 60;
        this.left = workS;
    }

    /** Avanza un segundo. Devuelve "break" o "work" cuando cambia de fase; si no, null. */
    public String tick() {
        left -= 1;
        if (left > 0) {
            return null;
        }
        if ("work".equals(phase)) {
            phase = "break";
            left = breakS;
            return "break";
        }
        phase = "work";
        left = workS;
        return "work";
    }

    /** Salta al descanso ya. */
    public void skipToBreak() {
        phase = "break";
        left = breakS;
    }

    public int total() {
        return "work".equals(phase) ? workS : breakS;
    }
}
