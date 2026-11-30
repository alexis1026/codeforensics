# Reporte de auditoría: `examples/generado_ia.py`

## 1. Ficha

- Lenguaje: Python. Líneas de código: 73. Fecha: 2026-11-30
- Reglas evaluadas: 42 (P1 Fiabilidad, P2 Seguridad, P3 Mantenibilidad)

## 2. Resumen

- **Veredicto:** Excelente
- **Hallazgos más graves:** 3.11 Imports problemáticos (L9)
- **Probabilidad de IA:** 35.0 % (confianza: Media)

## 3. Tablero de puntajes

| Indicador | Resultado |
|---|---|
| Probabilidad de IA | 35.0 % |
| Errores (Crít / Alta / Media / Baja) | 0 / 0 / 0 / 0 |
| Malas prácticas (Alta / Media / Baja) | 0 / 0 / 1 |
| Fiabilidad y Seguridad | 100 / 100 |
| Mantenibilidad | 99.5 / 100 |
| **Calidad Global** | **10.0 / 10** |
| **Veredicto** | **Excelente** |

## 4. A. Origen del código

**Probabilidad de IA:** 35.0 %. **Confianza:** Media. **Lectura:** Indeterminado (inclina a humano)

| ID | Señal | Dirección | Evidencia | Pts |
|---|---|---|---|---|
| S2 | Docstrings uniformes y completos | IA | 6/6 funciones con docstring; 4 con secciones Args/Returns | +10.0 |
| S6 | Estructura de tutorial | IA | main(): True; guardia __main__: True; menciona ejemplo/uso: True | +8.0 |
| S8 | Funcionalidad extra no solicitada | IA | logging, dataclasses, tipado completo | +6.0 |
| S12 | Ausencia total de señales humanas | IA | Sin typos, restos de depuración, contexto real ni estilos mezclados | +6.0 |
| S7 | Frases típicas de asistentes | IA | Este módulo define, ejemplo de uso | +5.0 |

> Estimación probabilística: puede haber falsos positivos y negativos. No usar como única base de una decisión.
> Señales no evaluadas (faltan datos o herramientas): S11, H1, H6.

## 5. B. Errores (P1 Fiabilidad y P2 Seguridad)

_Sin hallazgos._

## 6. C. Malas prácticas (P3 Mantenibilidad)

| ID | Sev. | Conf. | Línea | Evidencia | Referencia | Problema |
|---|---|---|---|---|---|---|
| 3.11 | Baja | Alta | 9 | `from typing import Dict, List, Optional` | PEP 8, ruff F403/F401 | El import 'Optional' no se usa |

## 7. Limitaciones

- Análisis estático de un solo archivo: el código no se ejecuta ni se valida la lógica de negocio.
- Las reglas marcadas con confianza Media son heurísticas y pueden generar falsos positivos.
- Origen IA: black no instalado; pyspellchecker no instalado; verificación en PyPI desactivada (use --online).
