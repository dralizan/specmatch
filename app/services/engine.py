"""CompatibilityEngine: reglas REG-01..REG-05 desacopladas de la interfaz (RNF-04).

La logica de cada regla vive aqui, no en la base de datos: compatibility_rules solo guarda metadatos
(nombre, severidad base, estado activo).
"""
import re
from ..models import LogEntry, BuildRequest, SINGLE_CATEGORIES
from .power import PowerEstimator
from .balance import BalanceEvaluator

RESOLUTIONS = ("1080p", "1440p", "4K")
WORKLOADS = ("gaming", "workstation", "general")
CRIT = "CRITICAL"


class ValidationError(Exception):
    """Entrada invalida (HTTP 400)."""


def version_key(text):
    """Comparacion semantica de versiones BIOS por componentes numericos (nunca lexicografica)."""
    return tuple(int(n) for n in re.findall(r"\d+", text or ""))


class Selection:
    """Componentes elegidos por categoria, con cantidad (solo RAM/Storage admiten mas de una unidad)."""

    def __init__(self, items=()):
        self.by_cat = {}
        self.qty = {}
        for comp, qty in items:
            self.by_cat.setdefault(comp.category, []).append(comp)
            self.qty[comp.id] = qty

    def one(self, category):
        lst = self.by_cat.get(category)
        return lst[0] if lst else None

    def quantity(self, comp):
        return self.qty.get(comp.id, 1)

    def components(self):
        return [c for lst in self.by_cat.values() for c in lst]

    def with_candidate(self, candidate):
        """Copia de la seleccion reemplazando la categoria del candidato."""
        items = [(c, self.qty[c.id]) for c in self.components() if c.category != candidate.category]
        items.append((candidate, 1))
        return Selection(items)


class CompatibilityEngine:
    def __init__(self, components, rules, builds, power=None, balance=None):
        self.components, self.rules, self.builds = components, rules, builds
        self.power = power or PowerEstimator()
        self.balance = balance or BalanceEvaluator()

    # ------------------------------------------------------------ reglas
    def check_socket(self, cpu, mb):
        """REG-01: el socket del CPU debe coincidir con el de la placa."""
        if cpu is None or mb is None:
            return LogEntry("REG-01", "WARN", "INFO", "REG-01 no evaluable: falta " + self._missing(("CPU", cpu), ("Motherboard", mb)) + ".", check="socket")
        if cpu.specs["socket"] != mb.specs["socket"]:
            return LogEntry("REG-01", "FAIL", CRIT,
                            f"Socket incompatible: {cpu.name} usa {cpu.specs['socket']} y {mb.name} usa {mb.specs['socket']}.",
                            cpu.id, "socket")
        return LogEntry("REG-01", "PASS", "INFO", f"Socket compatible ({cpu.specs['socket']}).", cpu.id, "socket")

    def check_cpu_support(self, cpu, mb):
        """REG-02: soporte documentado CPU-placa y advertencia informativa de BIOS."""
        if cpu is None or mb is None:
            return LogEntry("REG-02", "WARN", "INFO", "REG-02 no evaluable: falta " + self._missing(("CPU", cpu), ("Motherboard", mb)) + ".", check="soporte")
        if cpu.specs["socket"] != mb.specs["socket"]:
            return LogEntry("REG-02", "WARN", "INFO", "REG-02 no evaluable: los sockets no coinciden (ver REG-01).", cpu.id, "soporte")
        sup = self.components.get_cpu_support(mb.id, cpu.id)
        if sup is None:
            return LogEntry("REG-02", "WARN", "INFO",
                            f"Compatibilidad no verificada: no hay informacion de soporte de {cpu.name} en {mb.name}. "
                            "No se infiere incompatibilidad; consulte la lista de CPU compatibles del fabricante.",
                            cpu.id, "soporte")
        if not sup["is_supported"]:
            return LogEntry("REG-02", "FAIL", CRIT, f"Procesador no soportado: {mb.name} no soporta {cpu.name}.", cpu.id, "soporte")
        if sup["minimum_bios"]:
            return LogEntry("REG-02", "WARN", "WARNING",
                            f"{cpu.name} requiere BIOS {sup['minimum_bios']} o superior en {mb.name}; verifique o actualice la BIOS.",
                            cpu.id, "bios")
        return LogEntry("REG-02", "PASS", "INFO", f"{mb.name} soporta {cpu.name}.", cpu.id, "soporte")

    def check_memory(self, ram, mb, cpu, qty=1):
        """REG-03: tipo, frecuencia, capacidad, modulos y formato de la memoria."""
        if ram is None or mb is None:
            return [LogEntry("REG-03", "WARN", "INFO", "REG-03 no evaluable: falta " + self._missing(("RAM", ram), ("Motherboard", mb)) + ".", check="memoria")]
        logs = [self._memory_type(ram, mb, cpu), self._memory_frequency(ram, mb, cpu),
                self._memory_capacity(ram, mb, qty), self._memory_slots(ram, mb, qty)]
        if ram.specs["module_type"] != "DIMM":
            logs.append(LogEntry("REG-03", "WARN", "WARNING",
                                 f"Formato {ram.specs['module_type']}: las placas de escritorio usan DIMM.", ram.id, "formato"))
        return logs

    @staticmethod
    def _memory_type(ram, mb, cpu):
        mtype, problems = ram.specs["memory_type"], []
        if mtype != mb.specs["memory_type"]:
            problems.append(f"la placa {mb.name} usa {mb.specs['memory_type']} y la RAM es {mtype}")
        if cpu is not None and mtype not in cpu.memory_types:
            problems.append(f"{cpu.name} solo soporta {'/'.join(cpu.memory_types) or 'sin datos'} y la RAM es {mtype}")
        if problems:
            return LogEntry("REG-03", "FAIL", CRIT, "Tipo de memoria incompatible: " + "; ".join(problems) + ".", ram.id, "tipo")
        return LogEntry("REG-03", "PASS", "INFO", f"Tipo de memoria compatible ({mtype}).", ram.id, "tipo")

    @staticmethod
    def _memory_frequency(ram, mb, cpu):
        freq = ram.specs["frequency_mhz"]
        limits = [v for v in (mb.specs.get("max_memory_mhz"), cpu.specs.get("max_memory_mhz") if cpu else None) if v]
        if not limits:
            return LogEntry("REG-03", "WARN", "INFO", "Frecuencia no verificable: faltan datos de frecuencia maxima del CPU y la placa.", ram.id, "frecuencia")
        if freq > min(limits):
            msg = f"La RAM de {freq} MHz operara a una frecuencia menor (maximo soportado documentado: {min(limits)} MHz)."
            return LogEntry("REG-03", "WARN", "INFO", msg, ram.id, "frecuencia")
        return LogEntry("REG-03", "PASS", "INFO", f"Frecuencia dentro de lo soportado ({freq} MHz).", ram.id, "frecuencia")

    @staticmethod
    def _memory_capacity(ram, mb, qty):
        total, maximum = qty * ram.specs["capacity_gb"], mb.specs.get("max_memory_gb")
        if maximum is None:
            return LogEntry("REG-03", "WARN", "INFO", "Capacidad no verificable: la placa no tiene capacidad maxima registrada.", ram.id, "capacidad")
        if total > maximum:
            return LogEntry("REG-03", "FAIL", CRIT, f"Capacidad excedida: {total} GB instalados y la placa admite hasta {maximum} GB.", ram.id, "capacidad")
        return LogEntry("REG-03", "PASS", "INFO", f"Capacidad total {total} GB (maximo de la placa: {maximum} GB).", ram.id, "capacidad")

    @staticmethod
    def _memory_slots(ram, mb, qty):
        modules, slots = qty * ram.specs["modules_per_kit"], mb.specs.get("memory_slots")
        if slots is None:
            return LogEntry("REG-03", "WARN", "INFO", "Modulos no verificables: la placa no tiene ranuras registradas.", ram.id, "modulos")
        if modules > slots:
            return LogEntry("REG-03", "FAIL", CRIT, f"Ranuras insuficientes: se requieren {modules} modulos y la placa tiene {slots}.", ram.id, "modulos")
        return LogEntry("REG-03", "PASS", "INFO", f"Modulos: {modules} de {slots} ranuras.", ram.id, "modulos")

    def check_case_form_factor(self, mb, case):
        """REG-04A: el factor de forma de la placa debe caber en el gabinete."""
        if mb is None or case is None:
            missing = self._missing(("Motherboard", mb), ("Case", case))
            return LogEntry("REG-04A", "WARN", "INFO", f"REG-04A no evaluable: falta {missing}.", check="factor de forma")
        ff = mb.specs["form_factor"]
        if ff not in case.form_factors:
            return LogEntry("REG-04A", "FAIL", CRIT,
                            f"Factor de forma no soportado: la placa es {ff} y {case.name} admite {', '.join(case.form_factors) or 'sin datos'}.",
                            case.id, "factor de forma")
        return LogEntry("REG-04A", "PASS", "INFO", f"Factor de forma {ff} soportado por el gabinete.", case.id, "factor de forma")

    def check_gpu_length(self, gpu, case):
        """REG-04B: la longitud de la GPU no debe exceder el maximo del gabinete."""
        if gpu is None or case is None:
            return LogEntry("REG-04B", "WARN", "INFO", "REG-04B no evaluable: falta " + self._missing(("GPU", gpu), ("Case", case)) + ".", check="longitud")
        length, limit = gpu.specs["length_mm"], case.specs["max_gpu_length_mm"]
        if length > limit:
            return LogEntry("REG-04B", "FAIL", CRIT, f"La GPU mide {length} mm y {case.name} admite hasta {limit} mm.", gpu.id, "longitud")
        return LogEntry("REG-04B", "PASS", "INFO", f"GPU de {length} mm dentro del limite del gabinete ({limit} mm).", gpu.id, "longitud")

    @staticmethod
    def _missing(*pairs):
        miss = [name for name, comp in pairs if comp is None]
        return " y ".join(miss) if miss else "datos"

    # ------------------------------------------------------------ evaluacion
    def evaluate_selection(self, sel, active_rules=None):
        """Aplica las reglas activas a una seleccion. No escribe en la base de datos."""
        active = set((active_rules or self.rules.find_active_rules()).keys())
        cpu, mb, gpu, psu, case, ram = (sel.one(c) for c in ("CPU", "Motherboard", "GPU", "PSU", "Case", "RAM"))
        logs = []
        if "REG-01" in active:
            logs.append(self.check_socket(cpu, mb))
        if "REG-02" in active:
            logs.append(self.check_cpu_support(cpu, mb))
        if "REG-03" in active:
            logs.extend(self.check_memory(ram, mb, cpu, sel.quantity(ram) if ram else 1))
        if "REG-04A" in active:
            logs.append(self.check_case_form_factor(mb, case))
        if "REG-04B" in active:
            logs.append(self.check_gpu_length(gpu, case))
        estimate = self.power.estimate_demand(cpu, gpu)
        if "REG-05" in active:
            logs.append(self.power.check_psu_capacity(estimate, psu))
        return logs, estimate

    @staticmethod
    def consolidate_status(logs):
        """Prioridad FAIL > WARN > PASS."""
        statuses = {log.status for log in logs}
        return "FAIL" if "FAIL" in statuses else "WARN" if "WARN" in statuses else "PASS"

    def filter_compatible_options(self, category, selected_ids):
        """RF-02: separa los candidatos de una categoria en compatibles y excluidos (con motivos)."""
        selected = self.components.find_by_ids(selected_ids)
        sel = Selection([(c, 1) for c in selected if c.category != category])
        active = self.rules.find_active_rules()
        compatible, excluded = [], []
        for cand in self.components.list_components(category):
            logs, _ = self.evaluate_selection(sel.with_candidate(cand), active)
            fails = [log.message for log in logs if log.status == "FAIL"]
            (excluded if fails else compatible).append({"component": cand.to_dict(), "reasons": fails} if fails else cand.to_dict())
        return {"category": category, "compatible": compatible, "excluded": excluded}

    # ------------------------------------------------------------ flujo completo
    def validate_build(self, request: BuildRequest):
        sel, items = self._parse_request(request)
        active = self.rules.find_active_rules()
        rule_ids = {code: r["id"] for code, r in active.items()}
        # (1) transaccion: guardar builds y build_items; si falla no se valida
        build_id = self.builds.save_build_with_items(request.name, request.target_resolution, request.workload_type,
                                                     items, request.user_id)
        # (2) ejecucion
        run_id = self.builds.create_run(build_id)
        # (3) reglas, potencia y balance
        logs, estimate = self.evaluate_selection(sel, active)
        profile = self.components.get_balance_profile(request.target_resolution, request.workload_type)
        balance = self.balance.evaluate(sel.one("CPU"), sel.one("GPU"), profile)
        overall = self.consolidate_status(logs)
        # (4) transaccion: persistir logs y completar la ejecucion
        self.builds.save_logs_and_complete(run_id, logs, rule_ids, {
            "overall_status": overall, "estimated_watts": estimate.estimated_watts,
            "recommended_psu_watts": estimate.recommended_psu_watts, "balance_summary": balance["summary"]})
        total = sum((c.reference_price_mxn or 0) * sel.quantity(c) for c in sel.components())
        missing_price = [c.name for c in sel.components() if c.reference_price_mxn is None]
        return {
            "run_id": run_id, "build_id": build_id, "overall_status": overall,
            "logs": [log.to_dict() for log in logs], "power": estimate.to_dict(), "balance": balance,
            "budget": {"total_mxn": total, "components_without_price": missing_price,
                       "note": "Suma de precios de referencia capturados; no son precios en tiempo real."},
            "uncertainty_notes": self.power.collect_uncertainty_notes(sel.components()),
        }

    def _parse_request(self, req: BuildRequest):
        self._validate_header(req)
        pairs, items, seen = [], [], set()
        for it in req.items:
            comp, qty = self._parse_item(it, seen)
            pairs.append((comp, qty))
            items.append({"component_id": comp.id, "category": comp.category, "quantity": qty})
        cats = [c.category for c, _ in pairs]
        for cat in SINGLE_CATEGORIES:
            if cats.count(cat) > 1:
                raise ValidationError(f"Solo se permite un componente de la categoria {cat}.")
        return Selection(pairs), items

    @staticmethod
    def _validate_header(req):
        if req.target_resolution not in RESOLUTIONS:
            raise ValidationError("Resolucion objetivo invalida.")
        if req.workload_type not in WORKLOADS:
            raise ValidationError("Tipo de uso invalido.")
        name = (req.name or "").strip() if isinstance(req.name, str) else ""
        if not name or len(name) > 100:
            raise ValidationError("El nombre de la configuracion es obligatorio (maximo 100 caracteres).")
        req.name = name
        if not isinstance(req.items, list) or not req.items:
            raise ValidationError("Seleccione al menos un componente.")
        if len(req.items) > 14:
            raise ValidationError("Demasiados componentes en la solicitud.")

    def _parse_item(self, it, seen):
        try:
            cid, qty = int(it["component_id"]), int(it.get("quantity", 1))
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ValidationError("Elemento de configuracion invalido.")
        if cid in seen:
            raise ValidationError("Componente repetido en la configuracion.")
        seen.add(cid)
        comp = self.components.find_by_id(cid)
        if comp is None or not comp.is_active:
            raise ValidationError(f"El componente {cid} no existe o esta dado de baja.")
        if qty < 1 or qty > 8 or (comp.category in SINGLE_CATEGORIES and qty != 1):
            raise ValidationError(f"Cantidad invalida para {comp.name}.")
        return comp, qty
