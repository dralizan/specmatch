// Utilidades compartidas. Todo el contenido dinamico se inserta con textContent (prevencion de XSS).
function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v == null) continue;
    if (k === "class") node.className = v; else if (k === "text") node.textContent = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v); else node.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) if (c != null) node.append(c.nodeType ? c : document.createTextNode(String(c)));
  return node;
}
async function api(path, opts = {}) {
  const init = {method: opts.method || "GET", headers: {}};
  if (opts.body !== undefined) { init.headers["Content-Type"] = "application/json"; init.body = JSON.stringify(opts.body); }
  const res = await fetch(path, init);
  let data = null;
  try { data = await res.json(); } catch (_) {}
  if (!res.ok) { const e = new Error((data && data.error) || ("Error " + res.status)); e.status = res.status; throw e; }
  return data;
}
const CAT_LABEL = {CPU: "Procesador (CPU)", Motherboard: "Placa base", RAM: "Memoria RAM", GPU: "Tarjeta gráfica (GPU)", PSU: "Fuente de poder (PSU)", Case: "Gabinete", Storage: "Almacenamiento"};
const STATUS = {PASS: {icon: "✔", text: "Compatible"}, WARN: {icon: "⚠", text: "Advertencia"}, FAIL: {icon: "✖", text: "Incompatible"}};
const fmt = n => n == null ? "s/d" : Number(n).toLocaleString("es-MX");
function specText(c) {
  const s = c.specs, p = [];
  const add = (l, v, u = "") => { if (v != null && v !== "") p.push(l + " " + v + u); };
  switch (c.category) {
    case "CPU": add("Socket", s.socket); add("TDP", s.tdp_watts, " W"); add("Memoria", c.memory_types.join("/")); break;
    case "Motherboard": add("Socket", s.socket); add("Chipset", s.chipset); add("Formato", s.form_factor); add("Memoria", s.memory_type); break;
    case "RAM": add("", s.memory_type); add("", s.capacity_gb, " GB"); add("", s.frequency_mhz, " MHz"); break;
    case "GPU": add("TDP", s.tdp_watts, " W"); add("Longitud", s.length_mm, " mm"); break;
    case "PSU": add("", s.wattage, " W"); add("", s.efficiency_rating); break;
    case "Case": add("Placas", c.form_factors.join("/")); add("GPU máx.", s.max_gpu_length_mm, " mm"); break;
    case "Storage": add("", s.storage_type); add("", s.capacity_gb, " GB"); add("", s.interface); break;
  }
  return p.join(" · ");
}
