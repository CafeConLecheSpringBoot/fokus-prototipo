// Código generado con IA. Revisar antes de entregar.
package fokus.storage;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/**
 * Lectura y escritura de ficheros CSV (RFC 4180: comillas dobles, comas y saltos de línea dentro de un campo).
 * La pantalla «Mi semana» lo usa para abrir un CSV exportado y mostrar su contenido en una tabla.
 */
public final class CsvFile {
    public final List<String> header;
    public final List<List<String>> rows;

    private CsvFile(List<String> header, List<List<String>> rows) {
        this.header = header;
        this.rows = rows;
    }

    /** Abre, lee y separa un fichero CSV en UTF-8 (con o sin BOM). La primera fila es la cabecera. */
    public static CsvFile read(File file) throws IOException {
        StringBuilder text = new StringBuilder();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(new FileInputStream(file),
                StandardCharsets.UTF_8))) {
            char[] buf = new char[8192];
            int n;
            while ((n = r.read(buf)) > 0) {
                text.append(buf, 0, n);
            }
        }
        return parse(text.toString());
    }

    public static CsvFile parse(String text) {
        if (text.startsWith("﻿")) {
            text = text.substring(1);
        }
        List<List<String>> all = new ArrayList<List<String>>();
        List<String> row = new ArrayList<String>();
        StringBuilder field = new StringBuilder();
        boolean quoted = false;
        boolean any = false;
        for (int i = 0; i < text.length(); i++) {
            char c = text.charAt(i);
            if (quoted) {
                if (c == '"') {
                    if (i + 1 < text.length() && text.charAt(i + 1) == '"') {
                        field.append('"');
                        i++;
                    } else {
                        quoted = false;
                    }
                } else {
                    field.append(c);
                }
                continue;
            }
            if (c == '"') {
                quoted = true;
                any = true;
            } else if (c == ',') {
                row.add(field.toString());
                field.setLength(0);
                any = true;
            } else if (c == '\n' || c == '\r') {
                if (c == '\r' && i + 1 < text.length() && text.charAt(i + 1) == '\n') {
                    i++;
                }
                if (any || field.length() > 0) {
                    row.add(field.toString());
                    all.add(row);
                }
                row = new ArrayList<String>();
                field.setLength(0);
                any = false;
            } else {
                field.append(c);
                any = true;
            }
        }
        if (quoted) {
            throw new IllegalArgumentException("El CSV tiene unas comillas sin cerrar");
        }
        if (any || field.length() > 0) {
            row.add(field.toString());
            all.add(row);
        }
        if (all.isEmpty()) {
            throw new IllegalArgumentException("El fichero está vacío");
        }
        List<String> header = all.remove(0);
        for (List<String> r : all) {
            if (r.size() != header.size()) {
                throw new IllegalArgumentException("Una fila tiene " + r.size() + " columnas y la cabecera "
                        + header.size());
            }
        }
        return new CsvFile(header, all);
    }

    /** Une los campos en una línea CSV, con comillas donde haga falta. */
    public static String line(List<String> fields) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < fields.size(); i++) {
            if (i > 0) {
                sb.append(',');
            }
            String f = fields.get(i) == null ? "" : fields.get(i);
            if (f.indexOf(',') >= 0 || f.indexOf('"') >= 0 || f.indexOf('\n') >= 0 || f.indexOf('\r') >= 0) {
                sb.append('"').append(f.replace("\"", "\"\"")).append('"');
            } else {
                sb.append(f);
            }
        }
        return sb.toString();
    }
}
