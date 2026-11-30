# Reporte de auditoría: `examples/limpio.py`

## 1. Ficha

- Lenguaje: Python. Líneas de código: 48. Fecha: 2026-11-30
- Reglas evaluadas: 42 (P1 Fiabilidad, P2 Seguridad, P3 Mantenibilidad)

## 2. Resumen

- **Veredicto:** Excelente
- **Hallazgos más graves:** ninguno
- **Probabilidad de IA:** 13.0 % (confianza: Baja)

## 3. Tablero de puntajes

| Indicador | Resultado |
|---|---|
| Probabilidad de IA | 13.0 % |
| Errores (Crít / Alta / Media / Baja) | 0 / 0 / 0 / 0 |
| Malas prácticas (Alta / Media / Baja) | 0 / 0 / 0 |
| Fiabilidad y Seguridad | 100 / 100 |
| Mantenibilidad | 100 / 100 |
| **Calidad Global** | **10.0 / 10** |
| **Veredicto** | **Excelente** |

## 4. A. Origen del código

**Probabilidad de IA:** 13.0 %. **Confianza:** Baja. **Lectura:** Probablemente humano

| ID | Señal | Dirección | Evidencia | Pts |
|---|---|---|---|---|
| S6 | Estructura de tutorial | IA | main(): True; guardia __main__: True; menciona ejemplo/uso: True | +8.0 |
| S2 | Docstrings uniformes y completos | IA | 7/7 funciones con docstring; 0 con secciones Args/Returns | +5.0 |

> Estimación probabilística: puede haber falsos positivos y negativos. No usar como única base de una decisión.
> Señales no evaluadas (faltan datos o herramientas): S11, H1, H6.

## 5. B. Errores (P1 Fiabilidad y P2 Seguridad)

_Sin hallazgos._

## 6. C. Malas prácticas (P3 Mantenibilidad)

_Sin hallazgos._

## 7. Limitaciones

- Análisis estático de un solo archivo: el código no se ejecuta ni se valida la lógica de negocio.
- Las reglas marcadas con confianza Media son heurísticas y pueden generar falsos positivos.
- Origen IA: black no instalado; pyspellchecker no instalado; verificación en PyPI desactivada (use --online).
