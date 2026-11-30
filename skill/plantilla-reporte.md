# Reporte de Auditoría de Código

## 1. Ficha

| Archivo(s) | Lenguaje | LOC | Herramientas usadas | No disponibles |
|---|---|---|---|---|
| | | | | |

## 2. Resumen

- **Veredicto:** 
- **Hallazgos más graves:** 1) … 2) … 3) …
- **Probabilidad de IA:** XX % (confianza: …)

## 3. Tablero de puntajes

| Indicador | Resultado |
|---|---|
| Probabilidad de IA | XX % |
| Errores (Crít / Alta / Media / Baja) | _ / _ / _ / _ |
| Malas prácticas (Alta / Media / Baja) | _ / _ / _ |
| Fiabilidad y Seguridad | XX / 100 |
| Mantenibilidad | XX / 100 |
| **Calidad Global** | **X.X / 10** |
| **Veredicto** | Excelente / Bueno / Aceptable / Deficiente / Crítico |

## 4. A. Origen del código

**Probabilidad de IA:** XX % · **Confianza:** … · **Categoría:** humano / asistido y editado / generado sin editar

| ID | Señal | Dirección | Evidencia | Pts |
|---|---|---|---|---|
| | | IA / Humano | | |

> Estimación probabilística: puede haber falsos positivos y falsos negativos. No usar como única base de una decisión.

## 5. B. Errores

| ID | Severidad | Confianza | Ubicación | Evidencia | Referencia | Problema |
|---|---|---|---|---|---|---|
| E-01 | | | | | | |

## 6. C. Malas prácticas

| ID | Severidad | Confianza | Ubicación | Evidencia | Referencia | Problema |
|---|---|---|---|---|---|---|
| P-01 | | | | | | |

*Métricas fuera de umbral (solo las que exceden):* …

## 7. Limitaciones

- 

---

# Ejemplo completado

**Ficha:** `inventario.py` · Python 3.11 · 21 LOC · herramientas: no ejecutadas (revisión manual).

```python
import sqlite3
DB_PASSWORD = "admin123"

def buscar(nombre):
    conn = sqlite3.connect("inv.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM productos WHERE nombre = '" + nombre + "'")
    return cur.fetchall()

def promedio(precios):
    total = 0
    for i in range(len(precios) + 1):
        total += precios[i]
    return total / len(precios)

def procesar(d, t, x, y, z, w, flag):
    try:
        if flag == True:
            if t == 1:
                if x > 0:
                    return d * x
    except:
        pass
```

**Resumen:** Deficiente. Peores hallazgos: inyección SQL, contraseña embebida, off-by-one en `promedio`. Probabilidad de IA: 18 % (confianza media).

| Indicador | Resultado |
|---|---|
| Probabilidad de IA | 18 % |
| Errores (Crít / Alta / Media / Baja) | 2 / 1 / 1 / 0 |
| Malas prácticas (Alta / Media / Baja) | 1 / 3 / 1 |
| Fiabilidad y Seguridad | 100 − (2×20 + 10 + 4) = 46 |
| Mantenibilidad | 100 − (5 + 3×2 + 0.5) = 88.5 |
| **Calidad Global** | 0.55×46 + 0.45×88.5 = 65.1 → **6.5 / 10** |
| **Veredicto** | **Deficiente** (veto por hallazgos críticos de seguridad) |

**A. Origen:** 18 % · confianza media · categoría: humano.

| ID | Señal | Dirección | Evidencia | Pts |
|---|---|---|---|---|
| H2 | Estilo inconsistente | Humano | `flag == True` junto a código sin tipado ni docstrings | −6 |
| H5 | Bugs "humanos" | Humano | `range(len(precios) + 1)` | −4 |
| S3 | Nombres genéricos | IA | `procesar`, `buscar` | +8 |
| S4 | Defensividad | IA | `try … except: pass` envolviendo todo | +6 |
| S5 | Sin comentarios ni docstrings | Humano/neutral | ninguna línea documentada | 0 |

**B. Errores**

| ID | Severidad | Confianza | Ubicación | Evidencia | Referencia | Problema |
|---|---|---|---|---|---|---|
| E-01 | Crítica | Alta | `buscar`:7 | `"... = '" + nombre + "'"` | CWE-89 · OWASP A03 | Consulta SQL concatenada; con `nombre = "x' OR '1'='1"` devuelve todos los registros |
| E-02 | Crítica | Alta | línea 2 | `DB_PASSWORD = "admin123"` | CWE-798 · OWASP A07 | Credencial embebida en el código fuente |
| E-03 | Alta | Alta | `promedio`:12 | `range(len(precios) + 1)` | CWE-193 | `promedio([10, 20])` lanza `IndexError` |
| E-04 | Media | Alta | `promedio`:14 | `total / len(precios)` | CWE-369 | `promedio([])` lanza `ZeroDivisionError` |

**C. Malas prácticas**

| ID | Severidad | Confianza | Ubicación | Evidencia | Referencia | Problema |
|---|---|---|---|---|---|---|
| P-01 | Alta | Alta | `procesar`:21 | `except: pass` | CWE-390 · Pylint W0702 | Silencia todos los errores, incluidos los inesperados |
| P-02 | Media | Alta | `procesar`:16 | 7 parámetros, 4 niveles de anidamiento | Clean Code · Pylint R0913 | Función difícil de leer y probar |
| P-03 | Media | Alta | `procesar`:16 | `d, t, x, y, z, w` | Clean Code cap. 2 | Nombres que no revelan intención |
| P-04 | Media | Alta | `buscar`:5 | `conn` nunca se cierra | CWE-772 | Fuga de conexiones |
| P-05 | Baja | Alta | `procesar`:17 | `flag == True` | PEP 8 | Comparación redundante con booleano |

**Limitaciones:** código no ejecutado; con solo 21 líneas la estimación de IA tiene confianza media.
