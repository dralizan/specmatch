const CATS = ["CPU", "Motherboard", "RAM", "GPU", "PSU", "Case", "Storage"];
const state = {selected: {}, lastOptions: {}};   // selected: {categoria: id}

function selectedIds(except) { return CATS.filter(c => c !== except && state.selected[c]).map(c => state.selected[c]); }

function buildCategoryCards() {
  const box = document.getElementById("categories");
  CATS.forEach(cat => {
    const sel = el("select", {id: "sel-" + cat, "aria-describedby": "info-" + cat});
    sel.addEventListener("change", () => { state.selected[cat] = sel.value ? Number(sel.value) : null; refreshAll(); });
    const row = el("div", {class: "row"}, el("label", {for: "sel-" + cat, class: "grow"}, CAT_LABEL[cat], sel));
    if (cat === "RAM") row.append(el("label", {}, "Kits", el("input", {id: "qty-RAM", class: "qty", type: "number", min: "1", max: "8", value: "1"})));
    box.append(el("div", {class: "cat"}, row, el("div", {id: "info-" + cat, class: "muted"})));
  });
}

async function refreshCategory(cat) {
  const data = await api(`/api/components/compatible?category=${cat}&selected=${selectedIds(cat).join(",")}`);
  const sel = document.getElementById("sel-" + cat), current = state.selected[cat];
  sel.replaceChildren(el("option", {value: ""}, "— Seleccione —"));
  data.compatible.forEach(c => sel.append(el("option", {value: c.id, selected: c.id === current}, `${c.name} · ${fmt(c.reference_price_mxn)} MXN`)));
  let stale = false;
  if (current && !data.compatible.some(c => c.id === current)) {   // la seleccion previa dejo de ser compatible
    const ex = data.excluded.find(e => e.component.id === current);
    if (ex) { sel.append(el("option", {value: ex.component.id, selected: true}, "⚠ " + ex.component.name + " (incompatible)")); stale = true; }
  }
  const info = document.getElementById("info-" + cat);
  info.replaceChildren();
  info.append(`${data.compatible.length} opción(es) compatible(s)`);
  if (stale) info.append(el("div", {class: "msg-warn"}, "⚠ Su selección actual ya no es compatible con el resto de la configuración."));
  if (data.excluded.length) {
    const list = el("ul");
    data.excluded.forEach(e => list.append(el("li", {}, el("strong", {}, e.component.name + ": "), e.reasons.join(" "))));
    info.append(el("details", {class: "excl"}, el("summary", {}, `${data.excluded.length} opción(es) oculta(s) por incompatibilidad`), list));
  }
}
function refreshAll() { return Promise.all(CATS.map(refreshCategory)).catch(e => showError(e.message)); }

function showError(msg) { const p = document.getElementById("form-error"); p.textContent = msg; p.hidden = !msg; }

async function validate() {
  showError("");
  const items = CATS.filter(c => state.selected[c]).map(c => ({component_id: state.selected[c], quantity: c === "RAM" ? Number(document.getElementById("qty-RAM").value) || 1 : 1}));
  if (!items.length) return showError("Seleccione al menos un componente.");
  try {
    const r = await api("/api/builds/validate", {method: "POST", body: {
      name: document.getElementById("build-name").value, target_resolution: document.getElementById("resolution").value,
      workload_type: document.getElementById("workload").value, items}});
    renderResult(r);
  } catch (e) { showError(e.message); }
}

function renderResult(r) {
  const box = document.getElementById("results"), st = STATUS[r.overall_status];
  box.replaceChildren();
  box.append(el("div", {class: "banner " + r.overall_status}, `${st.icon} Estado global: ${st.text}`));
  const order = {FAIL: 0, WARN: 1, PASS: 2};
  const logs = [...r.logs].sort((a, b) => order[a.status] - order[b.status]);
  const ul = el("ul", {class: "logs"});
  logs.forEach(l => ul.append(el("li", {class: l.status}, el("span", {class: "tag"}, `${STATUS[l.status].icon} ${STATUS[l.status].text} · ${l.rule_code}`), el("span", {}, l.message))));
  box.append(el("h3", {}, "Resultado por regla"), ul);
  const p = r.power;
  box.append(el("h3", {}, "Demanda eléctrica estimada"));
  box.append(p.estimated_watts ? el("dl", {class: "kv"}, el("dt", {}, "Demanda estimada"), el("dd", {}, p.estimated_watts + " W"),
                                       el("dt", {}, "PSU recomendada"), el("dd", {}, "≥ " + p.recommended_psu_watts + " W"))
                                : el("p", {class: "muted"}, "No evaluable: falta CPU o GPU."));
  box.append(el("small", {class: "note"}, p.warnings.join(" ")));
  box.append(el("h3", {}, "Balance CPU/GPU (orientativo)"), el("p", {}, r.balance.summary));
  box.append(el("h3", {}, "Presupuesto de referencia"), el("p", {}, `${fmt(r.budget.total_mxn)} MXN. ${r.budget.note}`));
  if (r.uncertainty_notes.length) { const u = el("ul"); r.uncertainty_notes.forEach(n => u.append(el("li", {}, n))); box.append(el("h3", {}, "Notas de incertidumbre"), u); }
  box.append(el("a", {class: "linkbtn", href: `/api/runs/${r.run_id}/ficha.pdf`, download: true}, el("button", {class: "primary", type: "button"}, "Exportar ficha técnica (PDF)")));
  box.scrollIntoView({behavior: "smooth", block: "nearest"});
}

document.getElementById("btn-validate").addEventListener("click", validate);
document.getElementById("btn-reset").addEventListener("click", () => { state.selected = {}; document.getElementById("results").replaceChildren(el("p", {class: "muted"}, "Aún no hay resultados.")); refreshAll(); });
buildCategoryCards();
refreshAll();
