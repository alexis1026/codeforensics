<p align="center">
  <img src="docs/logo.svg" alt="Logo de CodeForensics" width="110">
</p>

<h1 align="center">CodeForensics</h1>

<p align="center">
  <b>Auditor de código Python que encuentra errores, vulnerabilidades y malas prácticas, con la línea y la evidencia de cada hallazgo.</b>
</p>

<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-1d4e89?logo=python&logoColor=white">
  <img alt="42 reglas" src="https://img.shields.io/badge/reglas-42-1d4e89">
  <img alt="Sin dependencias" src="https://img.shields.io/badge/dependencias-ninguna-2e7d6b">
  <img alt="90 pruebas" src="https://img.shields.io/badge/pruebas-90%20pasan-2e7d6b">
  <img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-555555">
</p>

<p align="center">
  <a href="https://alexis1026.github.io/codeforensics/"><b>Leer el artículo</b></a>
  &nbsp;&nbsp;|&nbsp;&nbsp;
  <a href="#instalación">Instalación</a>
  &nbsp;&nbsp;|&nbsp;&nbsp;
  <a href="#uso">Uso</a>
  &nbsp;&nbsp;|&nbsp;&nbsp;
  <a href="#reglas">Reglas</a>
</p>

---

## Qué hace

CodeForensics lee un programa Python **sin ejecutarlo**, recorre su árbol sintáctico y responde tres preguntas:

| Pregunta | Qué revisa | Ejemplos de lo que detecta |
|---|---|---|
| **¿Tiene errores?** | **P1, Fiabilidad** (14 reglas) | `except` vacío, archivos o conexiones sin cerrar, argumentos mutables por defecto, *off-by-one*, división por cero, bucles infinitos |
| **¿Es seguro?** | **P2, Seguridad** (14 reglas) | Contraseñas en el código, inyección SQL, `eval`/`exec`, comandos del sistema inseguros, `pickle`, MD5/SHA-1, TLS desactivado |
| **¿Es mantenible?** | **P3, Mantenibilidad** (14 reglas) | Funciones largas, complejidad alta, demasiados parámetros, clases gigantes, números mágicos, código duplicado |

Además estima, con cautela, si el código **parece generado por un asistente de IA**. Es un indicio, no un veredicto.

Solo identifica y documenta: no modifica tu código. Cada hallazgo trae la regla, la línea, la evidencia literal, la severidad, la confianza y una referencia (CWE, OWASP, PEP 8, Clean Code y otras).

## Así se ve

```text
$ codeforensics analizar humano_con_errores.py

## 2. Resumen
- Veredicto: Deficiente (regla de veto: hay hallazgos críticos de seguridad)
- Hallazgos más graves: 2.01 Credencial literal en el código (L2),
  2.03 SQL construido por concatenación o formato (L7), 1.08 Argumento mutable por defecto (L10)

## 3. Tablero de puntajes
| Errores (Crít / Alta / Media / Baja)   | 2 / 3 / 4 / 0 |
| Malas prácticas (Alta / Media / Baja)  | 0 / 2 / 3     |
| Fiabilidad y Seguridad                 | 14 / 100      |
| Mantenibilidad                         | 94.5 / 100    |
| Calidad Global                         | 5.0 / 10      |

## 5. B. Errores (P1 Fiabilidad y P2 Seguridad)
| ID   | Sev.    | Línea | Evidencia                                         | Referencia          |
| 2.01 | Crítica | 2     | DB_PASSWORD = "admin123"                          | CWE-798, bandit B105/B106 |
| 2.03 | Crítica | 7     | cur.execute("SELECT * FROM productos WHERE ..."   | CWE-89, bandit B608  |
| 1.08 | Alta    | 10    | def promedio(precios, cache=[]):                  | pylint W0102, ruff B006 |
```

El reporte completo de este ejemplo está en [`examples/reportes/humano_con_errores.md`](examples/reportes/humano_con_errores.md).

## Instalación

Requiere Python 3.10 o superior. No necesita Git.

```powershell
# Windows (PowerShell)
py -m pip install https://github.com/alexis1026/codeforensics/archive/refs/heads/main.zip
```

```bash
# macOS, Linux o WSL
python3 -m pip install https://github.com/alexis1026/codeforensics/archive/refs/heads/main.zip
```

Para instalar también los extras que afinan el indicio de origen por IA (`black`, `pyspellchecker`, `radon`):

```bash
pip install "codeforensics[full] @ https://github.com/alexis1026/codeforensics/archive/refs/heads/main.zip"
```

Comprobar: `codeforensics --version` responde `codeforensics 0.1.0` y `codeforensics reglas` lista las 42 reglas. Si la terminal no reconoce el comando, usar `py -m codeforensics` (Windows) o `python3 -m codeforensics`.

## Uso

```bash
codeforensics analizar programa.py                        # reporte en pantalla (Markdown)
codeforensics analizar mi_proyecto/ --salida reporte.md   # una carpeta, reporte a un archivo
codeforensics analizar programa.py --formato json         # salida para otras herramientas
codeforensics analizar programa.py --practicas P1,P2      # solo fiabilidad y seguridad
codeforensics analizar programa.py --sin-origen           # sin estimar el origen por IA
codeforensics analizar programa.py --online               # verifica en PyPI los paquetes importados
codeforensics analizar programa.py --fallar-en Alta       # código de salida 1 si hay hallazgos Alta o Crítica
codeforensics reglas                                      # lista las 42 reglas
```

En `examples/` hay tres programas de prueba y, en `examples/reportes/`, sus reportes.

### Configuración

Los umbrales son orientativos y se cambian con un archivo JSON (`--config config.json`):

```json
{
  "max_function_lines": 40,
  "max_params": 4,
  "max_complexity": 8,
  "disabled_rules": ["3.09", "3.14"]
}
```

Campos disponibles: `max_function_lines`, `max_params`, `max_complexity`, `max_nesting`, `max_branches`, `max_statements`, `max_class_methods`, `max_class_lines`, `min_lines_for_docstring`, `magic_allowed`, `min_dup_lines`, `allowed_short_names` y `disabled_rules`.

## Reglas

<details>
<summary><b>Ver las 42 reglas</b> (14 por práctica, con su severidad y referencia)</summary>

| ID | Práctica | Regla | Severidad | Referencia |
|---|---|---|---|---|
| 1.01 | P1 | except desnudo | Media | CWE-396, pylint W0702, ruff E722 |
| 1.02 | P1 | Excepción demasiado amplia sin relanzar | Media | CWE-396, ruff BLE001 |
| 1.03 | P1 | Excepción silenciada | Alta | CWE-390, bandit B110/B112 |
| 1.04 | P1 | raise de excepción genérica | Baja | CWE-397 |
| 1.05 | P1 | return/break/continue dentro de finally | Media | CWE-584 |
| 1.06 | P1 | open() sin with ni close | Media | CWE-772, ruff SIM115 |
| 1.07 | P1 | Conexión o recurso sin cerrar † | Media | CWE-772 |
| 1.08 | P1 | Argumento mutable por defecto | Alta | pylint W0102, ruff B006 |
| 1.09 | P1 | Posible error off-by-one | Alta | CWE-193 |
| 1.10 | P1 | Comparación incorrecta (None/booleanos/identidad) | Media | pylint C0121, ruff E711/E712/F632 |
| 1.11 | P1 | Igualdad exacta con flotantes † | Baja | CWE-1077 |
| 1.12 | P1 | División sin proteger contra cero † | Media | CWE-369 |
| 1.13 | P1 | Modificar la colección mientras se itera | Media | Patrón clásico de Python |
| 1.14 | P1 | Bucle infinito sin salida | Alta | CWE-835 |
| 2.01 | P2 | Credencial literal en el código | Crítica | CWE-798, bandit B105/B106 |
| 2.02 | P2 | Credencial como valor por defecto | Alta | CWE-798, bandit B107 |
| 2.03 | P2 | SQL construido por concatenación o formato | Crítica | CWE-89, bandit B608 |
| 2.04 | P2 | Uso de eval/exec | Crítica | CWE-95, bandit B307/B102 |
| 2.05 | P2 | Ejecución insegura de comandos del sistema | Alta | CWE-78, bandit B602/B605 |
| 2.06 | P2 | Deserialización insegura (pickle/marshal) | Alta | CWE-502, bandit B301 |
| 2.07 | P2 | yaml.load sin cargador seguro | Alta | CWE-502, bandit B506 |
| 2.08 | P2 | Algoritmo de hash débil (MD5/SHA-1) | Media | CWE-327/328, bandit B324 |
| 2.09 | P2 | random usado para valores sensibles | Media | CWE-330, bandit B311 |
| 2.10 | P2 | Verificación TLS/certificados desactivada | Alta | CWE-295, bandit B501 |
| 2.11 | P2 | Modo depuración activo | Media | CWE-489, bandit B201 |
| 2.12 | P2 | Ruta de archivo construida con entrada del usuario † | Alta | CWE-22 |
| 2.13 | P2 | Permisos excesivos en archivos | Media | CWE-732, bandit B103 |
| 2.14 | P2 | Petición HTTP sin timeout | Media | CWE-400, bandit B113 |
| 3.01 | P3 | Función demasiado larga | Media | Clean Code, SRP |
| 3.02 | P3 | Demasiados parámetros | Media | pylint R0913, ruff PLR0913 |
| 3.03 | P3 | Complejidad ciclomática alta | Alta | McCabe, ruff C901 |
| 3.04 | P3 | Anidamiento excesivo | Media | pylint R1702, Code Complete |
| 3.05 | P3 | Demasiadas ramas o sentencias | Media | pylint R0912/R0915 |
| 3.06 | P3 | Clase demasiado grande (God Object) | Alta | SOLID-SRP, pylint R0904 |
| 3.07 | P3 | Nombres poco descriptivos | Media | Clean Code cap. 2, pylint C0103 |
| 3.08 | P3 | Convención de nombres incumplida | Baja | PEP 8 |
| 3.09 | P3 | Números mágicos | Baja | Clean Code, ruff PLR2004 |
| 3.10 | P3 | Estado global mutable | Media | pylint W0603, Code Complete |
| 3.11 | P3 | Imports problemáticos | Baja | PEP 8, ruff F403/F401 |
| 3.12 | P3 | Código duplicado | Media | DRY, pylint R0801 |
| 3.13 | P3 | Código comentado † | Baja | Clean Code cap. 4, ruff ERA001 |
| 3.14 | P3 | Falta de docstring en elemento público | Baja | PEP 257, pylint C0116 |

† heurística (confianza media)

</details>

## Puntuación

```
Fiabilidad y Seguridad = 100 − (20 × Críticos + 10 × Altos + 4 × Medios + 1 × Bajos)   [P1 y P2]
Mantenibilidad         = 100 − (5 × Altas + 2 × Medias + 0,5 × Bajas)                  [P3; tope de 40 si hay menos de 100 líneas]
Calidad global (0-10)  = 0,55 × Fiabilidad + 0,45 × Mantenibilidad
```

Un hallazgo crítico de seguridad limita el veredicto a «Deficiente». Los pesos y umbrales son criterios propuestos, no estándares.

## Origen por IA

El módulo calcula 12 señales a favor de IA y 6 a favor de autoría humana (comentarios redundantes, docstrings uniformes, nombres genéricos, formato, frases típicas, importaciones inexistentes con `--online`, errores ortográficos, historial de Git, entre otras) y devuelve una probabilidad con su confianza.

Es un indicio débil, no un detector. En la evaluación del artículo discriminó de forma limitada en desarrollo y casi al nivel del azar en el conjunto de prueba (AUC 0,62 con 12 archivos). No debe usarse como única base de una decisión sobre una persona.

## Pruebas

```bash
pip install -e ".[dev]"
pytest
```

Cada regla se prueba con un fragmento que tiene el error y con su versión corregida (`tests/fragments.py`).

## Estructura

```
src/codeforensics/   código de la herramienta: reglas, origen por IA, puntuación, reportes y CLI
tests/               pruebas por regla
examples/            programas de ejemplo y sus reportes
docs/                página del artículo (GitHub Pages)
```

## Limitaciones

- Análisis estático de un solo archivo: no ejecuta el programa ni valida la lógica de negocio.
- Las reglas marcadas con † son heurísticas y pueden dar falsos positivos.
- Algunas coincidencias son decisiones deliberadas (por ejemplo, `except ImportError: pass`); el reporte las muestra igual.
- Los umbrales de P3 son orientativos.

## Licencia

MIT (ver `LICENSE`). Autor: Boza Acuña, Alexis.
