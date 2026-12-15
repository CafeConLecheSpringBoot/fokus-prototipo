// Código generado con IA a partir de desktop/fokus/session.py (v0.3.1). Revisar antes de entregar.
package fokus.session;

import fokus.model.HeadInfo;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Resultado de un segundo de sesión: la lectura procesada (payload) y lo que hay que mostrar o avisar. */
public class TickResult {
    /** Mismo JSON que el contrato POST /api/v1/readings. */
    public Map<String, Object> payload = new LinkedHashMap<String, Object>();
    public List<String> raised = new ArrayList<String>();
    public boolean away;
    public List<String> why = new ArrayList<String>();
    public Double returnedAfter;
    public boolean breakOver;
    public HeadInfo head;
    public int moodCalib;
}
