let META = null, COMPS = [];
const msg = t => { const m = document.getElementById("admin-msg"), e = document.getElementById("admin-err"); e.hidden = true; m.textContent = t; m.hidden = !t; };
const err = t => { const m = document.getElementById("admin-msg"), e = document.getElementById("admin-err"); m.hidden = true; e.textContent = t; e.hidden = !t; };
const guard = fn => async (...a) => { try { await fn(...a); } catch (e) { if (e.status === 401) location.href = "/admin/login"; else err(e.message); } };

async function loadComponents() {
  COMPS = await api("/api/components?include_inactive=1");
  const cat = document.getElementById("adm-cat").value;
  const body = document.querySelector("#adm-table tbody");
  body.replaceChildren(...COMPS.filter(c => !cat || c.category === cat).map(c => el("tr", {},
    el("td", {}, c.id), el("td", {}, c.category), el("td", {}, c.name), el("td", {}, fmt(c.reference_price_mxn)),
    el("td", {}, c.is_active ? "Activo" : "Dado de baja"),
    el("td", {}, el("button", {type: "button", onclick: () => editComponent(c)}, "Editar"), " ",
      el("button", {type: "button", onclick: guard(async () => { await api(`/api/admin/components/${c.id}/${c.is_active ? "deactivate" : "activate"}`, {method: "POST", body: {}}); msg(c.is_active ? "Componente dado de baja." : "Componente reactivado."); await loadComponents(); })}, c.is_active ? "Dar de baja" : "Reactivar")))));
  const opt = (list) => list.map(c => el("option", {value: c.id}, `${c.name} (#${c.id})`));
  document.getElementById("s-comp").replaceChildren(...opt(COMPS));
  document.getElementById("p-mb").replaceChildren(...opt(COMPS.filter(c => c.category === "Motherboard")));
  document.getElementById("p-cpu").replaceChildren(...opt(COMPS.filter(c => c.category === "CPU")));
}

function renderSpecFields(category, comp) {
  const box = document.getElementById("spec-fields"); box.replaceChildren();
  Object.entries(META.fields[category]).forEach(([name, f]) => {
    const id = "sf-" + name; let input;
    if (f.type === "list") {
      input = el("select", {id, multiple: true, size: String(f.choices.length)}, f.choices.map(ch => el("option", {value: ch, selected: comp && (comp.memory_types.concat(comp.form_factors)).includes(ch)}, ch)));
    } else if (f.choices) {
      input = el("select", {id}, el("option", {value: ""}, "—"), f.choices.map(ch => el("option", {value: ch, selected: comp && String(comp.specs[name]) === String(ch)}, ch)));
    } else {
      input = el("input", {id, type: f.type === "int" ? "number" : "text", min: f.type === "int" ? "1" : false, maxlength: "60", value: comp && comp.specs[name] != null ? comp.specs[name] : ""});
    }
    box.append(el("label", {for: id}, name + (f.required ? " *" : ""), input));
  });
}

function editComponent(c) {
  document.getElementById("form-title").textContent = "Editar componente #" + c.id;
  document.getElementById("f-id").value = c.id;
  const fc = document.getElementById("f-cat"); fc.value = c.category; fc.disabled = true;
  document.getElementById("f-brand").value = c.brand; document.getElementById("f-model").value = c.model;
  document.getElementById("f-price").value = c.reference_price_mxn ?? "";
  renderSpecFields(c.category, c); document.getElementById("comp-form").scrollIntoView();
}
function resetForm() {
  document.getElementById("form-title").textContent = "Registrar componente";
  document.getElementById("comp-form").reset(); document.getElementById("f-id").value = ""; document.getElementById("f-cat").disabled = false;
  renderSpecFields(document.getElementById("f-cat").value);
}
function collectSpecs(category) {
  const specs = {};
  Object.entries(META.fields[category]).forEach(([name, f]) => {
    const node = document.getElementById("sf-" + name);
    if (f.type === "list") specs[name] = [...node.selectedOptions].map(o => o.value);
    else if (f.type === "int") specs[name] = node.value === "" ? null : Number(node.value);
    else specs[name] = node.value === "" ? null : node.value;
  });
  return specs;
}

async function loadSupport() {
  const rows = await api("/api/admin/cpu-support");
  document.querySelector("#sup-table tbody").replaceChildren(...rows.map(r => el("tr", {}, el("td", {}, r.motherboard), el("td", {}, r.cpu), el("td", {}, r.is_supported ? "Sí" : "No"), el("td", {}, r.minimum_bios || "—"), el("td", {}, r.maximum_bios || "—"))));
}
async function loadRules() {
  const rules = await api("/api/admin/rules");
  document.querySelector("#rule-table tbody").replaceChildren(...rules.map(r => {
    const cb = el("input", {type: "checkbox", checked: !!r.is_active, "aria-label": "Activar " + r.code});
    cb.addEventListener("change", guard(async () => { await api(`/api/admin/rules/${r.id}/active`, {method: "POST", body: {active: cb.checked}}); msg(`Regla ${r.code} ${cb.checked ? "activada" : "desactivada"}.`); }));
    return el("tr", {}, el("td", {}, r.code), el("td", {}, r.name), el("td", {}, r.severity), el("td", {}, cb));
  }));
}

(guard(async () => {
  await api("/api/auth/me");
  META = await api("/api/meta");
  META.categories.forEach(c => { document.getElementById("adm-cat").append(el("option", {value: c}, CAT_LABEL[c])); document.getElementById("f-cat").append(el("option", {value: c}, CAT_LABEL[c])); });
  document.getElementById("adm-cat").addEventListener("change", guard(loadComponents));
  document.getElementById("f-cat").addEventListener("change", ev => renderSpecFields(ev.target.value));
  document.getElementById("f-cancel").addEventListener("click", resetForm);
  document.getElementById("btn-logout").addEventListener("click", async () => { await api("/api/auth/logout", {method: "POST", body: {}}); location.href = "/admin/login"; });
  document.getElementById("comp-form").addEventListener("submit", ev => { ev.preventDefault(); guard(async () => {
    const id = document.getElementById("f-id").value, category = document.getElementById("f-cat").value;
    const price = document.getElementById("f-price").value;
    const body = {category, brand: document.getElementById("f-brand").value, model: document.getElementById("f-model").value,
                  reference_price_mxn: price === "" ? null : Number(price), specs: collectSpecs(category)};
    await api(id ? "/api/admin/components/" + id : "/api/admin/components", {method: id ? "PUT" : "POST", body});
    msg(id ? "Componente actualizado." : "Componente registrado."); resetForm(); await loadComponents();
  })(); });
  document.getElementById("src-form").addEventListener("submit", ev => { ev.preventDefault(); guard(async () => {
    await api(`/api/admin/components/${document.getElementById("s-comp").value}/sources`, {method: "POST", body: {
      source_type: document.getElementById("s-type").value, source_url: document.getElementById("s-url").value,
      spec_version: document.getElementById("s-ver").value, verified_at: document.getElementById("s-date").value || null,
      uncertainty_notes: document.getElementById("s-notes").value}});
    msg("Fuente agregada."); ev.target.reset(); await loadComponents();
  })(); });
  document.getElementById("sup-form").addEventListener("submit", ev => { ev.preventDefault(); guard(async () => {
    await api("/api/admin/cpu-support", {method: "POST", body: {motherboard_id: Number(document.getElementById("p-mb").value), cpu_id: Number(document.getElementById("p-cpu").value),
      is_supported: document.getElementById("p-sup").value === "true", minimum_bios: document.getElementById("p-min").value, maximum_bios: document.getElementById("p-max").value}});
    msg("Soporte guardado."); await loadSupport();
  })(); });
  renderSpecFields(META.categories[0]);
  await loadComponents(); await loadSupport(); await loadRules();
}))();
