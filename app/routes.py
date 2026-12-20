"""Capa de presentacion/aplicacion: rutas Flask (HTML y API JSON). Sin logica de reglas."""
import time
from functools import wraps
from flask import Blueprint, current_app, jsonify, render_template, request, session, Response

from .models import CATEGORIES, BuildRequest
from .services.engine import ValidationError, RESOLUTIONS, WORKLOADS
from .services.catalog import CatalogValidationError, FIELDS
from .repositories import PersistenceError

bp = Blueprint("main", __name__)


def svc():
    return current_app.services()


def error(message, status=400):
    return jsonify({"error": message}), status


def current_admin():
    uid = session.get("user_id")
    if not uid:
        return None
    user = svc()["users"].find_by_id(uid)
    return user if svc()["auth"].require_admin(user) else None


def admin_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not current_admin():
            return error("Se requiere iniciar sesion como administrador.", 401)
        if request.method in ("POST", "PUT", "DELETE") and not request.is_json:
            return error("Se requiere Content-Type application/json.", 415)  # mitigacion CSRF
        return fn(*a, **kw)
    return wrapper


@bp.get("/favicon.ico")
def favicon():
    return Response(status=204)


# ------------------------------------------------------------------ paginas
@bp.get("/")
def index():
    return render_template("index.html")


@bp.get("/catalogo")
def catalog_page():
    return render_template("catalog.html")


@bp.get("/admin/login")
def login_page():
    return render_template("login.html")


@bp.get("/admin")
def admin_page():
    if not current_admin():
        return render_template("login.html", notice="Inicie sesion para administrar el catalogo."), 401
    return render_template("admin.html")


# ------------------------------------------------------------------ API publica (consulta interna sin cuenta)
@bp.get("/api/meta")
def meta():
    return jsonify({"categories": CATEGORIES, "resolutions": list(RESOLUTIONS), "workloads": list(WORKLOADS),
                    "fields": {c: {k: {"type": v[0], "required": v[1], "choices": v[2]} for k, v in f.items()} for c, f in FIELDS.items()}})


@bp.get("/api/components")
def list_components():
    category = request.args.get("category")
    if category and category not in CATEGORIES:
        return error("Categoria invalida.")
    include_inactive = request.args.get("include_inactive") == "1"
    if include_inactive and not current_admin():
        return error("Se requiere administrador.", 401)
    return jsonify([c.to_dict() for c in svc()["components"].list_components(category, include_inactive)])


@bp.get("/api/components/compatible")
def compatible_options():
    category = request.args.get("category")
    if category not in CATEGORIES:
        return error("Categoria invalida.")
    try:
        selected = [int(x) for x in request.args.get("selected", "").split(",") if x.strip()]
    except ValueError:
        return error("Parametro selected invalido.")
    if len(selected) > 14:
        return error("Demasiados componentes seleccionados.")
    return jsonify(svc()["engine"].filter_compatible_options(category, selected))


@bp.get("/api/components/<int:comp_id>")
def get_component(comp_id):
    comp = svc()["components"].find_by_id(comp_id)
    if comp is None or (not comp.is_active and not current_admin()):
        return error("Componente no encontrado.", 404)
    return jsonify(comp.to_dict())


@bp.post("/api/builds/validate")
def validate_build():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("Se esperaba un objeto JSON.", 400)
    req = BuildRequest(name=data.get("name") or "Mi configuracion", target_resolution=data.get("target_resolution"),
                       workload_type=data.get("workload_type"), items=data.get("items"),
                       user_id=session.get("user_id"))
    try:
        result = svc()["engine"].validate_build(req)
    except ValidationError as exc:
        return error(str(exc), 400)
    except PersistenceError as exc:
        return error(str(exc), 500)
    return jsonify(result), 200


@bp.get("/api/runs/<int:run_id>")
def get_run(run_id):
    data = svc()["builds"].get_run(run_id)
    return jsonify(data) if data else error("Validacion no encontrada.", 404)


@bp.get("/api/runs/<int:run_id>/ficha.pdf")
def export_sheet(run_id):
    data = svc()["builds"].get_run(run_id)
    if not data:
        return error("Validacion no encontrada.", 404)
    comps = {i["component_id"]: svc()["components"].find_by_id(i["component_id"]) for i in data["items"]}
    pdf = svc()["report"].generate_spec_sheet(data, comps)
    return Response(pdf, mimetype="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="ficha_tecnica_{run_id}.pdf"'})


# ------------------------------------------------------------------ autenticacion
@bp.post("/api/auth/login")
def login():
    ip = request.remote_addr or "?"
    state = current_app.login_attempts.get(ip, {"fails": 0, "until": 0})
    now = time.time()
    if state["until"] > now:
        return error("Demasiados intentos. Intente de nuevo en un minuto.", 429)
    data = request.get_json(silent=True) or {}
    user = svc()["auth"].authenticate(data.get("email"), data.get("password"))
    if not user:
        state["fails"] += 1
        if state["fails"] >= current_app.config["LOGIN_MAX_ATTEMPTS"]:
            state = {"fails": 0, "until": now + current_app.config["LOGIN_LOCK_SECONDS"]}
        current_app.login_attempts[ip] = state
        return error("Credenciales invalidas.", 401)
    current_app.login_attempts.pop(ip, None)
    session.clear()
    session["user_id"] = user["id"]
    return jsonify({"email": user["email"], "role": user["role"]})


@bp.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"ok": True})


@bp.get("/api/auth/me")
def me():
    user = current_admin()
    return jsonify({"email": user["email"], "role": user["role"]}) if user else error("No autenticado.", 401)


# ------------------------------------------------------------------ API de administracion (RF-01)
def catalog_call(fn, *args):
    try:
        return fn(*args)
    except CatalogValidationError as exc:
        return error(str(exc), 400)


@bp.post("/api/admin/components")
@admin_required
def admin_create():
    data = request.get_json(silent=True) or {}
    try:
        cid = svc()["catalog"].create_component(data.get("category"), data)
    except CatalogValidationError as exc:
        return error(str(exc), 400)
    return jsonify({"id": cid}), 201


@bp.put("/api/admin/components/<int:comp_id>")
@admin_required
def admin_update(comp_id):
    try:
        ok = svc()["catalog"].update_component(comp_id, request.get_json(silent=True) or {})
    except CatalogValidationError as exc:
        return error(str(exc), 400)
    return jsonify({"ok": True}) if ok else error("Componente no encontrado.", 404)


@bp.post("/api/admin/components/<int:comp_id>/deactivate")
@admin_required
def admin_deactivate(comp_id):
    return jsonify({"ok": True}) if svc()["catalog"].deactivate_component(comp_id) else error("Componente no encontrado.", 404)


@bp.post("/api/admin/components/<int:comp_id>/activate")
@admin_required
def admin_activate(comp_id):
    return jsonify({"ok": True}) if svc()["catalog"].activate_component(comp_id) else error("Componente no encontrado.", 404)


@bp.post("/api/admin/components/<int:comp_id>/sources")
@admin_required
def admin_source(comp_id):
    try:
        sid = svc()["catalog"].save_source(comp_id, request.get_json(silent=True) or {})
    except CatalogValidationError as exc:
        return error(str(exc), 400)
    return (jsonify({"id": sid}), 201) if sid else error("Componente no encontrado.", 404)


@bp.get("/api/admin/rules")
@admin_required
def admin_rules():
    return jsonify(svc()["rules"].list_rules())


@bp.post("/api/admin/rules/<int:rule_id>/active")
@admin_required
def admin_rule_active(rule_id):
    try:
        ok = svc()["catalog"].set_rule_active(rule_id, (request.get_json(silent=True) or {}).get("active"))
    except CatalogValidationError as exc:
        return error(str(exc), 400)
    return jsonify({"ok": True}) if ok else error("Regla no encontrada.", 404)


@bp.get("/api/admin/cpu-support")
@admin_required
def admin_support_list():
    return jsonify(svc()["components"].list_cpu_support())


@bp.post("/api/admin/cpu-support")
@admin_required
def admin_support_save():
    try:
        svc()["catalog"].save_cpu_support(request.get_json(silent=True) or {})
    except CatalogValidationError as exc:
        return error(str(exc), 400)
    return jsonify({"ok": True}), 201


@bp.app_errorhandler(413)
def too_large(_e):
    return error("Solicitud demasiado grande.", 413)
