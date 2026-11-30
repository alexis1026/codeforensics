# CodeForensics

Auditor de código fuente **Python** que identifica, sin ejecutar el programa:

1. **Fiabilidad (P1)**: manejo de errores y recursos, y errores de lógica típicos (14 reglas).
2. **Seguridad (P2)**: vulnerabilidades y configuraciones inseguras (14 reglas).
3. **Mantenibilidad (P3)**: complejidad, legibilidad y estructura (14 reglas).
4. **Indicios de origen por IA**: una estimación *exploratoria* de si el código parece generado por un asistente.

Solo **identifica y documenta**: no corrige el código. Cada hallazgo indica regla, severidad, confianza, línea, evidencia y referencia (CWE, OWASP, PEP 8, Clean Code, etc.).

> **Alcance:** programas Python de un solo archivo (unas 50 a 500 líneas): aplicaciones con base de datos, scripts de archivos/sistema, servicios web mínimos y utilidades. No cubre proyectos multiarchivo grandes ni otros lenguajes.

## Tres formas de usarlo

| Camino | Para quién | Qué necesita |
|---|---|---|
| **1. Probador web** | Cualquier persona | Solo un navegador: <https://alexis1026.github.io/codeforensics/#probar> |
| **2. Línea de comandos** | Analizar archivos propios o usarlo en CI | Python 3.10+ y un comando `pip` |
| **3. Repositorio completo** | Reproducir la evaluación, correr las pruebas o instalar la skill | Python 3.10+, y Git o el ZIP |

Solo el camino 3 requiere descargar el repositorio.

### 1. Probador web

La página del proyecto (`docs/`, publicada con GitHub Pages) ejecuta el mismo paquete en el navegador con [Pyodide](https://pyodide.org/). Se pega código, se sube un `.py` o se elige un ejemplo, y se obtiene el reporte (descargable en Markdown o JSON). El código no sale del navegador. Diferencias con la CLI: no usa `black`, `pyspellchecker` ni `--online`, por lo que el indicio de origen IA puede variar; las reglas y los puntajes son idénticos.

### 2. Instalación de la línea de comandos

No requiere Git: se instala desde el ZIP del repositorio.

```bash
# Windows (PowerShell)
py -m pip install https://github.com/alexis1026/codeforensics/archive/refs/heads/main.zip
# macOS, Linux o WSL
python3 -m pip install https://github.com/alexis1026/codeforensics/archive/refs/heads/main.zip
# con extras opcionales para el detector de origen (black, pyspellchecker, radon):
pip install "codeforensics[full] @ https://github.com/alexis1026/codeforensics/archive/refs/heads/main.zip"
```

Con Git también sirve `pip install git+https://github.com/alexis1026/codeforensics`. Desde una copia local: `pip install -e .`

Comprobar: `codeforensics --version` responde `codeforensics 0.1.0` y `codeforensics reglas` lista 42 reglas. Si `codeforensics` no se reconoce como comando, usar `py -m codeforensics ...` (Windows) o `python3 -m codeforensics ...`.

Los ejemplos se pueden descargar sin clonar desde `https://alexis1026.github.io/codeforensics/ejemplos/<archivo>.py`.

### 3. Skill de Claude (opcional)

La carpeta del repositorio se llama `skill/`, pero debe copiarse a una carpeta con el nombre de la skill:

```powershell
# Windows (PowerShell), desde la raíz del repositorio
$destino = "$HOME\.claude\skills\auditor-forense-codigo"
New-Item -ItemType Directory -Force $destino | Out-Null
Copy-Item -Recurse -Force .\skill\* $destino
```

```bash
# macOS, Linux o WSL
mkdir -p ~/.claude/skills/auditor-forense-codigo && cp -r skill/* ~/.claude/skills/auditor-forense-codigo/
```

> La página y el probador se publican con GitHub Pages sobre la carpeta `docs/`. Tras cambiar el código, regenerarlos con `python tools/build_site.py`.

## Uso

```bash
codeforensics analizar examples/humano_con_errores.py        # reporte en pantalla (Markdown)
codeforensics analizar mi_proyecto/ --salida reporte.md       # una carpeta completa
codeforensics analizar app.py --formato json                  # salida para otras herramientas
codeforensics analizar app.py --practicas P1,P2               # solo fiabilidad y seguridad
codeforensics analizar app.py --sin-origen                    # sin estimar origen IA
codeforensics analizar app.py --online                        # además verifica en PyPI los paquetes importados
codeforensics analizar app.py --fallar-en Alta                # código de salida 1 si hay hallazgos Alta o Crítica (CI)
codeforensics reglas                                          # lista las 42 reglas
```

Ejemplos de reportes ya generados: `examples/reportes/`.

### Configuración

Los umbrales son orientativos y configurables con un JSON (`--config config.json`):

```json
{
  "max_function_lines": 40,
  "max_params": 4,
  "max_complexity": 8,
  "disabled_rules": ["3.09", "3.14"]
}
```

Campos disponibles: `max_function_lines`, `max_params`, `max_complexity`, `max_nesting`, `max_branches`, `max_statements`, `max_class_methods`, `max_class_lines`, `min_lines_for_docstring`, `magic_allowed`, `min_dup_lines`, `allowed_short_names`, `disabled_rules`.

## Reglas

| ID | Práctica | Regla | Severidad | Referencia |
|---|---|---|---|---|
| 1.01 | P1 | except desnudo | Media | CWE-396 · pylint W0702 · ruff E722 |
| 1.02 | P1 | Excepción demasiado amplia sin relanzar | Media | CWE-396 · ruff BLE001 |
| 1.03 | P1 | Excepción silenciada | Alta | CWE-390 · bandit B110/B112 |
| 1.04 | P1 | raise de excepción genérica | Baja | CWE-397 |
| 1.05 | P1 | return/break/continue dentro de finally | Media | CWE-584 |
| 1.06 | P1 | open() sin with ni close | Media | CWE-772 · ruff SIM115 |
| 1.07 | P1 | Conexión o recurso sin cerrar † | Media | CWE-772 |
| 1.08 | P1 | Argumento mutable por defecto | Alta | pylint W0102 · ruff B006 |
| 1.09 | P1 | Posible error off-by-one | Alta | CWE-193 |
| 1.10 | P1 | Comparación incorrecta (None/booleanos/identidad) | Media | pylint C0121 · ruff E711/E712/F632 |
| 1.11 | P1 | Igualdad exacta con flotantes † | Baja | CWE-1077 |
| 1.12 | P1 | División sin proteger contra cero † | Media | CWE-369 |
| 1.13 | P1 | Modificar la colección mientras se itera | Media | Patrón clásico de Python |
| 1.14 | P1 | Bucle infinito sin salida | Alta | CWE-835 |
| 2.01 | P2 | Credencial literal en el código | Crítica | CWE-798 · bandit B105/B106 |
| 2.02 | P2 | Credencial como valor por defecto | Alta | CWE-798 · bandit B107 |
| 2.03 | P2 | SQL construido por concatenación o formato | Crítica | CWE-89 · bandit B608 |
| 2.04 | P2 | Uso de eval/exec | Crítica | CWE-95 · bandit B307/B102 |
| 2.05 | P2 | Ejecución insegura de comandos del sistema | Alta | CWE-78 · bandit B602/B605 |
| 2.06 | P2 | Deserialización insegura (pickle/marshal) | Alta | CWE-502 · bandit B301 |
| 2.07 | P2 | yaml.load sin cargador seguro | Alta | CWE-502 · bandit B506 |
| 2.08 | P2 | Algoritmo de hash débil (MD5/SHA-1) | Media | CWE-327/328 · bandit B324 |
| 2.09 | P2 | random usado para valores sensibles | Media | CWE-330 · bandit B311 |
| 2.10 | P2 | Verificación TLS/certificados desactivada | Alta | CWE-295 · bandit B501 |
| 2.11 | P2 | Modo depuración activo | Media | CWE-489 · bandit B201 |
| 2.12 | P2 | Ruta de archivo construida con entrada del usuario † | Alta | CWE-22 |
| 2.13 | P2 | Permisos excesivos en archivos | Media | CWE-732 · bandit B103 |
| 2.14 | P2 | Petición HTTP sin timeout | Media | CWE-400 · bandit B113 |
| 3.01 | P3 | Función demasiado larga | Media | Clean Code · SRP |
| 3.02 | P3 | Demasiados parámetros | Media | pylint R0913 · ruff PLR0913 |
| 3.03 | P3 | Complejidad ciclomática alta | Alta | McCabe · ruff C901 |
| 3.04 | P3 | Anidamiento excesivo | Media | pylint R1702 · Code Complete |
| 3.05 | P3 | Demasiadas ramas o sentencias | Media | pylint R0912/R0915 |
| 3.06 | P3 | Clase demasiado grande (God Object) | Alta | SOLID-SRP · pylint R0904 |
| 3.07 | P3 | Nombres poco descriptivos | Media | Clean Code cap. 2 · pylint C0103 |
| 3.08 | P3 | Convención de nombres incumplida | Baja | PEP 8 |
| 3.09 | P3 | Números mágicos | Baja | Clean Code · ruff PLR2004 |
| 3.10 | P3 | Estado global mutable | Media | pylint W0603 · Code Complete |
| 3.11 | P3 | Imports problemáticos | Baja | PEP 8 · ruff F403/F401 |
| 3.12 | P3 | Código duplicado | Media | DRY · pylint R0801 |
| 3.13 | P3 | Código comentado † | Baja | Clean Code cap. 4 · ruff ERA001 |
| 3.14 | P3 | Falta de docstring en elemento público | Baja | PEP 257 · pylint C0116 |

† heurística (confianza media)


## Puntuación

```
Fiabilidad y Seguridad = 100 − (20·Críticos + 10·Altos + 4·Medios + 1·Bajos)      [errores P1 + P2]
Mantenibilidad         = 100 − (5·Altas + 2·Medias + 0.5·Bajas)                   [P3; tope de 40 si <100 líneas]
Calidad Global (0-10)  = 0.55·Fiabilidad + 0.45·Mantenibilidad
Veto: un hallazgo Crítico de seguridad limita el veredicto a "Deficiente".
```

Los pesos y umbrales son **criterios propuestos**, no estándares.

## Origen por IA: léelo antes de usarlo

El módulo calcula 12 señales a favor de IA y 6 a favor de autoría humana (comentarios redundantes, docstrings uniformes, nombres genéricos, formato, frases típicas, importaciones inexistentes con `--online`, errores ortográficos, historial git, etc.) y devuelve una probabilidad con su confianza.

**Es un indicio débil, no un detector.** En la evaluación incluida (`eval/RESULTADOS.md`) el módulo discriminó de forma limitada en desarrollo y **casi al nivel del azar en el conjunto de prueba** (AUC 0.62, 12 archivos), con falsos positivos sobre código humano. Con el umbral de 50 % no marcó ningún programa como IA. **No debe usarse como base única de una decisión sobre una persona.**

Con `--online` se consulta `pypi.org` para detectar paquetes importados que no existen (señal típica de código inventado por un modelo). Sin red, esa verificación se omite y el reporte lo indica.

## Evaluación reproducible

```bash
pip install -e ".[full,eval]"
pytest                                                          # 89 pruebas
python eval/run_rules.py --out eval/resultados/reglas.json      # reglas vs. ruff, pylint, bandit
python eval/run_origin.py --human eval/human --ai eval/ai --out eval/resultados/origen_v1_desarrollo.json
python eval/run_origin.py --human eval/human_test --ai eval/ai_test --threshold 5.3 --out eval/resultados/origen_v1_prueba.json
python eval/make_results.py                                     # regenera eval/RESULTADOS.md
```

Resumen y **limitaciones** (circularidad entre reglas y datos, un solo evaluador, muestras pequeñas): `eval/RESULTADOS.md`.

## Estructura

```
src/codeforensics/   núcleo: reglas (rules/), origen IA, puntuación, reportes, CLI
tests/               pruebas por regla (caso positivo y versión corregida)
eval/                fragmentos, programas por dominio, corpus humano/IA, scripts y resultados
examples/            códigos de ejemplo y reportes generados
skill/               skill de Claude (revisión asistida), complemento del software
tools/               generador de la página (build_site.py) y del paquete del probador web
docs/                página del artículo, probador web (probador.js, probador/) y ejemplos (GitHub Pages)
```

## Relación con la skill

`skill/` contiene la skill de Claude `auditor-forense-codigo`: la capa interpretativa (errores de lógica de negocio, diseño, explicación). El software es la capa determinista y medible. **La integración con un LLM (`--llm`) no está implementada**: es trabajo futuro.

## Limitaciones

- Análisis estático de un solo archivo; no ejecuta el programa ni valida la lógica de negocio.
- Las reglas marcadas con † son heurísticas y pueden generar falsos positivos.
- Algunas coincidencias son idiomas deliberados (p. ej. `except ImportError: pass`); el reporte las muestra igual.
- Los umbrales de P3 son orientativos.

## Licencia

MIT (ver `LICENSE`). Los archivos de `eval/human*` provienen de la biblioteca estándar de CPython (licencia PSF).
