(async function () {
  const filter = document.getElementById("cat-filter"), body = document.querySelector("#cat-table tbody");
  Object.keys(CAT_LABEL).forEach(c => filter.append(el("option", {value: c}, CAT_LABEL[c])));
  async function load() {
    const q = filter.value ? "?category=" + encodeURIComponent(filter.value) : "";
    const comps = await api("/api/components" + q);
    body.replaceChildren(...comps.map(c => {
      const src = c.sources[0];
      return el("tr", {}, el("td", {}, CAT_LABEL[c.category]), el("td", {}, c.name), el("td", {}, specText(c)), el("td", {}, fmt(c.reference_price_mxn)),
        el("td", {}, src ? [el("a", {href: src.source_url, rel: "noopener noreferrer", target: "_blank"}, src.source_type), ` · verificado ${src.verified_at}`,
          src.uncertainty_notes ? el("small", {class: "note"}, src.uncertainty_notes) : null] : "Sin fuente"));
    }));
  }
  filter.addEventListener("change", load);
  load().catch(e => body.replaceChildren(el("tr", {}, el("td", {colspan: 5}, e.message))));
})();
