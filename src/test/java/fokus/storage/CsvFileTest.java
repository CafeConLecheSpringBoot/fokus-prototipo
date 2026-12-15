// Código generado con IA. Revisar antes de entregar.
package fokus.storage;

import org.junit.Test;

import java.util.Arrays;

import static org.junit.Assert.assertEquals;

/** Lectura de ficheros de texto CSV: requisito de abrir, leer, separar y mostrar un fichero. */
public class CsvFileTest {

    @Test
    public void separaCamposConComillasComasYSaltosDeLinea() {
        CsvFile c = CsvFile.parse("﻿a,b,c\r\n1,\"dos, tres\",\"di \"\"hola\"\"\"\r\n4,\"cinco\nseis\",\r\n");
        assertEquals(Arrays.asList("a", "b", "c"), c.header);
        assertEquals(2, c.rows.size());
        assertEquals(Arrays.asList("1", "dos, tres", "di \"hola\""), c.rows.get(0));
        assertEquals(Arrays.asList("4", "cinco\nseis", ""), c.rows.get(1));
    }

    @Test(expected = IllegalArgumentException.class)
    public void rechazaFilasConOtroNumeroDeColumnas() {
        CsvFile.parse("a,b\n1,2,3\n");
    }

    @Test
    public void escribeUnaLineaQueSeVuelveALeerIgual() {
        String line = CsvFile.line(Arrays.asList("x", "con, coma", "con \"comillas\""));
        CsvFile c = CsvFile.parse("h1,h2,h3\n" + line);
        assertEquals(Arrays.asList("x", "con, coma", "con \"comillas\""), c.rows.get(0));
    }
}
