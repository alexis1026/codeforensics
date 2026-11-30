# Reporte de auditoría: `examples/humano_con_errores.py`

## 1. Ficha

- Lenguaje: Python. Líneas de código: 20. Fecha: 2026-11-30
- Reglas evaluadas: 42 (P1 Fiabilidad, P2 Seguridad, P3 Mantenibilidad)

## 2. Resumen

- **Veredicto:** Deficiente (regla de veto: hay hallazgos críticos de seguridad)
- **Hallazgos más graves:** 2.01 Credencial literal en el código (L2), 2.03 SQL construido por concatenación o formato (L7), 1.08 Argumento mutable por defecto (L10)
- **Probabilidad de IA:** 0.0 % (confianza: Baja)

## 3. Tablero de puntajes

| Indicador | Resultado |
|---|---|
| Probabilidad de IA | 0.0 % |
| Errores (Crít / Alta / Media / Baja) | 2 / 3 / 4 / 0 |
| Malas prácticas (Alta / Media / Baja) | 0 / 2 / 3 |
| Fiabilidad y Seguridad | 14 / 100 |
| Mantenibilidad | 94.5 / 100 |
| **Calidad Global** | **5.0 / 10** |
| **Veredicto** | **Deficiente** |

## 4. A. Origen del código

**Probabilidad de IA:** 0.0 %. **Confianza:** Baja. **Lectura:** Probablemente humano

| ID | Señal | Dirección | Evidencia | Pts |
|---|---|---|---|---|
| H5 | Errores de lógica típicos de una persona | Humano | 1.08 en L10: Argumento mutable por defecto; 1.09 en L12: Posible error off-by-one; 1.10 en L18: Comparación in | -5.0 |

> Estimación probabilística: puede haber falsos positivos y negativos. No usar como única base de una decisión.
> Señales no evaluadas (faltan datos o herramientas): S11, H1, H6.

## 5. B. Errores (P1 Fiabilidad y P2 Seguridad)

| ID | Sev. | Conf. | Línea | Evidencia | Referencia | Problema |
|---|---|---|---|---|---|---|
| 2.01 | Crítica | Alta | 2 | `DB_PASSWORD = "admin123"` | CWE-798, bandit B105/B106 | 'DB_PASSWORD' contiene un valor secreto escrito en el código |
| 2.03 | Crítica | Alta | 7 | `cur.execute("SELECT * FROM productos WHERE nombre = '" + nom` | CWE-89, bandit B608 | La consulta se arma con datos variables; usar parámetros (?) |
| 1.08 | Alta | Alta | 10 | `def promedio(precios, cache=[]):` | pylint W0102, ruff B006 | El valor por defecto se comparte entre llamadas de promedio() |
| 1.09 | Alta | Alta | 12 | `for i in range(len(precios) + 1):` | CWE-193 | range(len(x) + k) recorre más índices de los que existen |
| 1.03 | Alta | Alta | 22 | `except:` | CWE-390, bandit B110/B112 | El manejador no hace nada: el error se pierde sin registro |
| 1.07 | Media | Media | 5 | `conn = sqlite3.connect("inv.db")` | CWE-772 | sqlite3.connect() nunca se cierra de forma explícita |
| 1.12 | Media | Media | 14 | `return total / len(precios)` | CWE-369 | El divisor depende de 'precios' y no se valida que sea distinto de 0 |
| 1.10 | Media | Alta | 18 | `if flag == True:` | pylint C0121, ruff E711/E712/F632 | Usar 'is' (o la condición directa) en lugar de == True |
| 1.01 | Media | Alta | 22 | `except:` | CWE-396, pylint W0702, ruff E722 | Captura todas las excepciones, incluidas SystemExit y KeyboardInterrupt |

## 6. C. Malas prácticas (P3 Mantenibilidad)

| ID | Sev. | Conf. | Línea | Evidencia | Referencia | Problema |
|---|---|---|---|---|---|---|
| 3.02 | Media | Alta | 16 | `def procesar(d, t, x, y, z, w, flag):` | pylint R0913, ruff PLR0913 | procesar() recibe 7 parámetros (umbral 5) |
| 3.07 | Media | Alta | 16 | `def procesar(d, t, x, y, z, w, flag):` | Clean Code cap. 2, pylint C0103 | Nombres que no revelan su intención: d, t, x, y, z, w |
| 3.14 | Baja | Alta | 4 | `def buscar(nombre):` | PEP 257, pylint C0116 | 'buscar' no tiene docstring |
| 3.14 | Baja | Alta | 10 | `def promedio(precios, cache=[]):` | PEP 257, pylint C0116 | 'promedio' no tiene docstring |
| 3.14 | Baja | Alta | 16 | `def procesar(d, t, x, y, z, w, flag):` | PEP 257, pylint C0116 | 'procesar' no tiene docstring |

## 7. Limitaciones

- Análisis estático de un solo archivo: el código no se ejecuta ni se valida la lógica de negocio.
- Las reglas marcadas con confianza Media son heurísticas y pueden generar falsos positivos.
- Origen IA: black no instalado; pyspellchecker no instalado; verificación en PyPI desactivada (use --online).
