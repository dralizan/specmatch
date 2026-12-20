"""ReportService: ficha tecnica exportable en PDF (RF-07)."""
import io
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

STATUS_TEXT = {"PASS": "COMPATIBLE", "WARN": "ADVERTENCIAS", "FAIL": "INCOMPATIBLE"}
STATUS_COLOR = {"PASS": "#1B5E20", "WARN": "#8A5300", "FAIL": "#B71C1C"}
ICON = {"PASS": "[OK]", "WARN": "[!]", "FAIL": "[X]"}
_REPL = {"\u2265": ">=", "\u00d7": "x", "\u2260": "distinto de", "\u2192": "->"}


def _t(text):
    text = str(text) if text is not None else ""
    for k, v in _REPL.items():
        text = text.replace(k, v)
    return escape(text.encode("latin-1", "replace").decode("latin-1"))


class ReportService:
    def generate_spec_sheet(self, run_data, components, balance_summary=None):
        """run_data: resultado de BuildRepository.get_run; components: {id: Component}. Devuelve bytes PDF."""
        run, items, logs = run_data["run"], run_data["items"], run_data["logs"]
        styles = getSampleStyleSheet()
        small = ParagraphStyle("small", parent=styles["BodyText"], fontSize=8.5, leading=11)
        body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9.5, leading=12)
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                                title="Ficha tecnica SpecMatch", author="SpecMatch")
        st = []
        st.append(Paragraph("SpecMatch - Ficha tecnica de configuracion", styles["Title"]))
        st.append(Paragraph(_t(f"Configuracion: {run['build_name']} | Uso: {run['workload_type']} | Resolucion: {run['target_resolution']} | "
                               f"Validacion #{run['id']} ({run['created_at']} UTC)"), body))
        st.append(Spacer(1, 8))
        status = run["overall_status"]
        st.append(Paragraph(f'<font color="{STATUS_COLOR[status]}"><b>Estado global: {ICON[status]} {STATUS_TEXT[status]}</b></font>', styles["Heading2"]))
        # componentes
        rows, total = [["Categoria", "Componente", "Cant.", "Precio ref. MXN"]], 0
        for it in items:
            c = components.get(it["component_id"])
            price = (c.reference_price_mxn or 0) * it["quantity"] if c else 0
            total += price
            rows.append([it["category"], Paragraph(_t(c.name if c else "?"), small), it["quantity"],
                         f"{price:,}" if c and c.reference_price_mxn is not None else "s/d"])
        rows.append(["", "Presupuesto total de referencia", "", f"{total:,}"])
        tbl = Table(rows, colWidths=[3 * cm, 8.5 * cm, 1.5 * cm, 3.5 * cm], repeatRows=1)
        tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263238")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                                 ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                                 ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
        st += [Paragraph("Componentes", styles["Heading3"]), tbl,
               Paragraph("Los precios son valores de referencia capturados en el catalogo; no son precios en tiempo real.", small)]
        # potencia y balance
        st.append(Paragraph("Demanda electrica estimada", styles["Heading3"]))
        if run["estimated_watts"]:
            st.append(Paragraph(_t(f"Demanda estimada: {run['estimated_watts']} W. PSU recomendada: {run['recommended_psu_watts']} W "
                                   "(TDP CPU + TDP GPU + 100 W) x 1.25. El TDP es una referencia termica y no equivale al consumo medido."), body))
        else:
            st.append(Paragraph("No evaluable: falta CPU o GPU.", body))
        st.append(Paragraph("Balance CPU/GPU (orientativo)", styles["Heading3"]))
        st.append(Paragraph(_t(run["balance_summary"] or "No evaluable."), body))
        # reglas
        st.append(Paragraph("Resultado por regla", styles["Heading3"]))
        lrows = [["Regla", "Estado", "Detalle"]]
        for log in logs:
            lrows.append([log["rule_code"], f"{ICON[log['status']]} {log['status']}", Paragraph(_t(log["message"]), small)])
        lt = Table(lrows, colWidths=[2 * cm, 2.4 * cm, 12.6 * cm], repeatRows=1)
        lt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263238")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                                ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        st.append(lt)
        st.append(Spacer(1, 10))
        st.append(Paragraph("Orientacion academica: verifique las especificaciones con la ficha vigente de cada fabricante antes de comprar.", small))
        doc.build(st)
        return buf.getvalue()
