/* Probador web de CodeForensics.
   Ejecuta el mismo paquete Python de la CLI dentro del navegador con Pyodide.
   El código analizado no sale del navegador. */
(function () {
  "use strict";

  const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
  const $ = (id) => document.getElementById(id);
  const root = $("probador");
  if (!root) return;

  const el = {
    ejemplo: $("pb-ejemplo"), archivo: $("pb-archivo"), codigo: $("pb-codigo"), nombre: $("pb-nombre"),
    analizar: $("pb-analizar"), estado: $("pb-estado"), resultado: $("pb-resultado"),
    origen: $("pb-origen"), practicas: root.querySelectorAll("input[name=pb-practica]"),
  };
  let paquete = null;
  let pyodide = null;
  let cargando = null;
  let ultimo = null;

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const estado = (txt, tipo) => { el.estado.textContent = txt; el.estado.className = "pb-estado " + (tipo || ""); };

  async function cargarPaquete() {
    if (paquete) return paquete;
    const r = await fetch("probador/paquete.json", { cache: "no-cache" });
    if (!r.ok) throw new Error("No se pudo leer probador/paquete.json (" + r.status + ")");
    paquete = await r.json();
    return paquete;
  }

  function cargarScript(src) {
    return new Promise((ok, mal) => {
      const s = document.createElement("script");
      s.src = src; s.onload = ok; s.onerror = () => mal(new Error("No se pudo descargar Pyodide. Revisa tu conexión."));
      document.head.appendChild(s);
    });
  }

  async function iniciarPython() {
    if (pyodide) return pyodide;
    if (cargando) return cargando;
    cargando = (async () => {
      estado("Descargando Python para el navegador (solo la primera vez, unos segundos)…", "trabajando");
      await cargarScript(PYODIDE_URL + "pyodide.js");
      const py = await window.loadPyodide({ indexURL: PYODIDE_URL });
      const pkg = await cargarPaquete();
      for (const [ruta, contenido] of Object.entries(pkg.files)) {
        const full = "/home/pyodide/cf/" + ruta;
        py.FS.mkdirTree(full.slice(0, full.lastIndexOf("/")));
        py.FS.writeFile(full, contenido);
      }
      py.runPython("import sys; sys.path.insert(0, '/home/pyodide/cf'); import codeforensics.cli");
      pyodide = py;
      return py;
    })();
    try { return await cargando; } catch (e) { cargando = null; throw e; }
  }

  const ANALISIS = `
import json
from pathlib import Path
from codeforensics.cli import audit
from codeforensics.models import Config
from codeforensics.report import to_markdown, to_json
_p = Path("/tmp") / pb_nombre
_p.write_text(pb_codigo, encoding="utf-8")
_r = audit(_p, Config(), with_origin=pb_origen, online=False, use_git=False, practices=set(pb_practicas))
_r["file"] = pb_nombre
json.dumps({"r": _r, "md": to_markdown(_r), "json": to_json([_r])}, ensure_ascii=False)
`;

  function nombreSeguro(n) {
    n = (n || "").trim().replace(/^.*[\\/]/, "").replace(/[^\w.\-]/g, "_");
    if (!n) n = "mi_programa.py";
    if (!n.endsWith(".py")) n += ".py";
    return n;
  }

  async function analizar() {
    const codigo = el.codigo.value;
    if (!codigo.trim()) { estado("Pega código Python, sube un archivo .py o elige un ejemplo.", "error"); return; }
    const practicas = [...el.practicas].filter((x) => x.checked).map((x) => x.value);
    if (!practicas.length) { estado("Marca al menos una práctica (P1, P2 o P3).", "error"); return; }
    el.analizar.disabled = true;
    try {
      const py = await iniciarPython();
      estado("Analizando…", "trabajando");
      const t0 = performance.now();
      py.globals.set("pb_codigo", codigo);
      py.globals.set("pb_nombre", nombreSeguro(el.nombre.value));
      py.globals.set("pb_origen", el.origen.checked);
      py.globals.set("pb_practicas", py.toPy(practicas));
      ultimo = JSON.parse(py.runPython(ANALISIS));
      mostrar(ultimo.r);
      estado("Listo en " + Math.round(performance.now() - t0) + " ms.", "ok");
    } catch (e) {
      console.error(e);
      estado("Error: " + (e && e.message ? e.message.split("\n").slice(-2).join(" ") : e), "error");
    } finally {
      el.analizar.disabled = false;
    }
  }

  const PRACT = { P1: "Fiabilidad", P2: "Seguridad", P3: "Mantenibilidad" };

  function tarjeta(valor, etiqueta, clase) {
    return `<div class="stat ${clase || ""}"><b>${esc(valor)}</b><span>${esc(etiqueta)}</span></div>`;
  }

  function mostrar(r) {
    const s = r.score;
    const o = r.origin;
    const out = [];
    out.push(`<div class="stat-row">${[
      tarjeta(Number(s.global).toFixed(1) + " / 10", "Calidad global"),
      tarjeta(s.verdict, s.veto_applied ? "Veredicto (veto por hallazgo crítico de seguridad)" : "Veredicto", "v-" + s.verdict),
      tarjeta(s.reliability_security + " / 100", "Fiabilidad y Seguridad (P1 + P2)"),
      tarjeta(s.maintainability + " / 100", "Mantenibilidad (P3)"),
    ].join("")}</div>`);
    out.push(`<p class="pb-ficha">${esc(r.file)} · ${r.code_lines} líneas de código · ${r.rules_evaluated} reglas evaluadas · ${r.findings.length} hallazgos</p>`);

    if (r.findings.length) {
      const filas = r.findings.map((f) => `<tr>
        <td><code>${esc(f.rule_id)}</code></td>
        <td>${esc(f.practice)}</td>
        <td><span class="sev ${esc(f.severity)}">${esc(f.severity)}</span></td>
        <td>${esc(f.confidence)}</td>
        <td class="num">${esc(f.line)}</td>
        <td><b>${esc(f.title)}</b><br><span class="pb-msg">${esc(f.message)}</span></td>
        <td><code class="pb-ev">${esc(f.evidence)}</code></td>
        <td class="pb-ref">${esc(f.reference)}</td></tr>`).join("");
      out.push(`<div class="tablewrap"><table class="pb-tabla"><thead><tr><th>Regla</th><th>Práctica</th><th>Severidad</th><th>Confianza</th><th class="num">Línea</th><th>Problema</th><th>Evidencia</th><th>Referencia</th></tr></thead><tbody>${filas}</tbody></table></div>`);
    } else {
      out.push(`<div class="callout"><strong class="t">Sin hallazgos</strong><p>Ninguna de las reglas evaluadas encontró problemas. Eso no demuestra que el código sea correcto: el análisis es estático y no valida la lógica de negocio.</p></div>`);
    }

    if (o) {
      const señales = o.signals.filter((x) => x.intensity > 0).sort((a, b) => Math.abs(b.points) - Math.abs(a.points));
      const lista = señales.length
        ? "<ul>" + señales.map((x) => `<li><code>${esc(x.id)}</code> ${esc(x.name)} <span class="pb-pts">(${x.points > 0 ? "+" : ""}${esc(x.points)} pts, a favor de ${x.direction === "IA" ? "IA" : "humano"})</span>${x.evidence.length ? `<br><span class="pb-msg">${esc(x.evidence.slice(0, 2).join("; ").slice(0, 160))}</span>` : ""}</li>`).join("") + "</ul>"
        : "<p>No se activó ninguna señal.</p>";
      out.push(`<div class="callout bad"><strong class="t">Origen por IA · indicio, no veredicto</strong>
        <p><b>${esc(o.probability)} %</b> de probabilidad estimada · confianza <b>${esc(o.confidence)}</b> · ${esc(o.category)}</p>
        ${lista}
        <p class="pb-msg">${esc(o.warning)} En el navegador no se usan black, pyspellchecker ni la consulta a PyPI, y los paquetes de terceros figuran como «no instalados».</p></div>`);
    }

    out.push(`<p class="pb-descargas"><button type="button" class="btn alt" data-desc="md">Descargar reporte (.md)</button>
      <button type="button" class="btn alt" data-desc="json">Descargar resultado (.json)</button></p>`);
    el.resultado.innerHTML = out.join("");
    el.resultado.hidden = false;
    el.resultado.querySelectorAll("[data-desc]").forEach((b) => b.addEventListener("click", () => descargar(b.dataset.desc)));
  }

  function descargar(tipo) {
    if (!ultimo) return;
    const base = ultimo.r.file.replace(/\.py$/, "");
    const blob = new Blob([tipo === "md" ? ultimo.md : ultimo.json], { type: tipo === "md" ? "text/markdown" : "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "reporte_" + base + (tipo === "md" ? ".md" : ".json");
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  async function iniciar() {
    try {
      const pkg = await cargarPaquete();
      for (const ej of pkg.examples) {
        const op = document.createElement("option");
        op.value = ej.archivo; op.textContent = ej.titulo;
        el.ejemplo.appendChild(op);
      }
    } catch (e) {
      estado("No se pudieron cargar los ejemplos: " + e.message, "error");
    }
    el.ejemplo.addEventListener("change", () => {
      const ej = paquete && paquete.examples.find((x) => x.archivo === el.ejemplo.value);
      if (!ej) return;
      el.codigo.value = ej.codigo;
      el.nombre.value = ej.archivo;
    });
    el.archivo.addEventListener("change", async () => {
      const f = el.archivo.files[0];
      if (!f) return;
      if (f.size > 500000) { estado("El archivo supera 500 KB; la herramienta está pensada para programas de 50 a 500 líneas.", "error"); return; }
      el.codigo.value = await f.text();
      el.nombre.value = f.name;
      el.ejemplo.value = "";
    });
    el.analizar.addEventListener("click", analizar);
    el.codigo.addEventListener("keydown", (ev) => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") analizar();
    });
  }

  iniciar();
})();
