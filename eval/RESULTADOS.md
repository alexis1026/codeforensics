# Resultados de la evaluación

Generado automáticamente por `eval/make_results.py` a partir de `eval/resultados/*.json`.

## Cómo leer estos resultados (importante)

- Las reglas, los fragmentos y los 8 programas por dominio fueron escritos por el mismo autor. Los resultados de esas dos secciones miden **cobertura de las definiciones de cada regla**, no precisión en código ajeno. Que CodeForensics obtenga 1.00 allí es esperable y **no debe presentarse como precisión general**.
- La evidencia independiente es la revisión manual sobre código humano real (sección 4) y el conjunto de prueba del origen IA (sección 5).
- Las herramientas de línea base se ejecutaron con su configuración por defecto (`ruff --select ALL`, `pylint --enable=all`, `bandit`); los umbrales (p. ej. anidamiento, parámetros) y las definiciones difieren de los de CodeForensics, así que una diferencia no siempre es un error de la herramienta.

## 1. Cobertura del catálogo

De las 42 reglas, 33 tienen un código equivalente aproximado en al menos una de las tres herramientas (ruff: 30, pylint: 17, bandit: 14). Las otras no tienen equivalente directo (p. ej. 1.07, 1.09, 1.11, 1.12, 1.13, 1.14, 2.12, 3.01, 3.12).

## 2. Fragmentos etiquetados (un caso positivo y su versión corregida por regla)

| Herramienta | Detecta el caso positivo (de 42) | Falsos positivos en la versión corregida |
|---|---|---|
| CodeForensics | 42 | 0 |
| ruff | 28 | 0 |
| pylint | 15 | 0 |
| bandit | 13 | 0 |
| ruff+pylint+bandit (unión) | 29 | 0 |

## 3. Programas por dominio (8 programas, 58 etiquetas a nivel de archivo)

Dominios: aplicación con base de datos, script de archivos/sistema, servicio web, utilidades. Etiquetas escritas antes de ejecutar la herramienta. Las herramientas sin regla equivalente cuentan como omisión.

| Herramienta | VP | FP | FN | Precisión | Exhaustividad | F1 |
|---|---|---|---|---|---|---|
| CodeForensics | 58 | 0 | 0 | 1.00 | 1.00 | 1.00 |
| ruff | 38 | 0 | 20 | 1.00 | 0.66 | 0.79 |
| pylint | 24 | 10 | 34 | 0.71 | 0.41 | 0.52 |
| bandit | 16 | 0 | 42 | 1.00 | 0.28 | 0.43 |
| ruff+pylint+bandit (unión) | 42 | 10 | 16 | 0.81 | 0.72 | 0.76 |

Por práctica (F1):

| Práctica | CodeForensics | ruff | pylint | bandit | ruff+pylint+bandit (unión) |
|---|---|---|---|---|---|
| P1 | 1.00 | 0.69 | 0.59 | 0.19 | 0.69 |
| P2 | 1.00 | 0.97 | 0.12 | 0.97 | 0.97 |
| P3 | 1.00 | 0.74 | 0.61 | - | 0.69 |

## 4. Código humano real: revisión manual de una muestra

Se ejecutó CodeForensics sobre 24 módulos de la biblioteca estándar de Python y se revisó a mano una muestra de 44 hallazgos (hasta 2 por regla). Una sola persona hizo el juicio (sin segundo evaluador).

| Juicio | Cantidad |
|---|---|
| Correcto y accionable | 28 |
| Coincide con la regla pero es un idioma deliberado (p. ej. `except ImportError: pass`, `exec` en `timeit`) | 13 |
| Error de la regla (falso positivo) | 3 |

- Precisión según la definición de la regla: **0.93** (IC 95 %: 0.818-0.977).
- Precisión accionable: **0.64** (IC 95 %: 0.489-0.762).
- Los 3 falsos positivos llevaron a corregir las reglas 1.06 y 1.12 (el operador `%` de cadenas se confundía con módulo; un archivo devuelto en una tupla se tomaba como no cerrado). Tras la corrección, 1.12 bajó de 18 a 11 hallazgos y 1.06 de 1 a 0 en ese corpus. La regla 3.11 (import que es una reexportación) queda como limitación conocida.
- La biblioteca estándar es código de alta calidad y deliberado, por lo que es un caso difícil para la precisión accionable.

## 5. Origen IA (humano vs. IA)

Humano: módulos de la biblioteca estándar (anteriores a 2022). IA: programas generados por un asistente (Claude) en esta sesión, sin editar. Es un estudio **exploratorio y pequeño**.

| Conjunto | N humano / IA | Media humano | Media IA | AUC | Exactitud con umbral | Recall IA | Especificidad |
|---|---|---|---|---|---|---|---|
| v0 desarrollo, umbral 50 (antes de corregir) | 16 / 10 | 0.3 | 9.2 | 0.812 | 0.615 (umbral 50) | 0.0 | 1.0 |
| v0 desarrollo, umbral ajustado | 16 / 10 | 0.3 | 9.2 | 0.812 | 0.808 (umbral 1.1) | 0.7 | 0.875 |
| v1 desarrollo, umbral ajustado | 16 / 10 | 3.3 | 18.4 | 0.869 | 0.808 (umbral 5.3) | 0.9 | 0.75 |
| **v1 prueba** (no usado para ajustar), umbral de desarrollo | 8 / 4 | 11.0 | 17.1 | 0.625 | 0.417 (umbral 5.3) | 0.75 | 0.25 |
| v1 prueba, umbral 50 | 8 / 4 | 11.0 | 17.1 | 0.625 | 0.667 (umbral 50) | 0.0 | 1.0 |

Lectura honesta:

- En v0 la señal de errores ortográficos (H1) se activaba en casi todos los archivos (el diccionario en español marcaba formas verbales válidas) y empujaba todo hacia "humano". Se corrigió (v1: solo comentarios en inglés, con filtros).
- Con el umbral de 50 % definido en la skill, el detector **no marca ningún programa como IA** (recall 0). La escala de la probabilidad no está calibrada.
- En desarrollo el AUC fue 0.87, pero en el conjunto de prueba bajó a 0.62: **casi no distingue mejor que el azar** y produce muchos falsos positivos sobre código humano de biblioteca. Con solo 12 archivos de prueba, la incertidumbre es alta.
- Conclusión: las heurísticas actuales sirven como **indicio débil**, no como detector. Para afirmar más se requiere un conjunto mayor y variado, varios modelos generadores y, probablemente, un clasificador entrenado o una medida basada en un modelo de lenguaje.

## 6. Limitaciones

- Autoría compartida de reglas, fragmentos y programas (circularidad); un solo evaluador en la revisión manual.
- Programas y fragmentos pequeños y sintéticos; corpus humano compuesto por bibliotecas, no aplicaciones.
- Código de IA generado por un solo modelo y sin intentar evadir la detección.
- La línea base se comparó con configuración por defecto y equivalencias aproximadas de códigos.
- No se evaluó la capa LLM (diferida) ni el estudio con profesionales.
