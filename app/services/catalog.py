"""CatalogService: gestion del catalogo por el administrador (RF-01) con validacion estricta de entradas."""
from datetime import date

_I, _S, _L = "int", "str", "list"
TIERS = list(range(1, 6))
# nombre: (tipo, obligatorio, opciones permitidas)
FIELDS = {
    "CPU": {"socket": (_S, True, None), "max_memory_mhz": (_I, False, None), "tdp_watts": (_I, True, None),
            "performance_tier": (_I, False, TIERS), "memory_types": (_L, True, ["DDR4", "DDR5"])},
    "Motherboard": {"socket": (_S, True, None), "chipset": (_S, True, None),
                    "form_factor": (_S, True, ["ATX", "mATX", "ITX"]), "memory_type": (_S, True, ["DDR4", "DDR5"]),
                    "max_memory_mhz": (_I, False, None), "max_memory_gb": (_I, False, None), "memory_slots": (_I, False, None)},
    "RAM": {"memory_type": (_S, True, ["DDR4", "DDR5"]), "capacity_gb": (_I, True, None), "modules_per_kit": (_I, True, None),
            "frequency_mhz": (_I, True, None), "module_type": (_S, True, ["DIMM", "SO-DIMM"])},
    "GPU": {"length_mm": (_I, True, None), "tdp_watts": (_I, True, None), "pcie_version": (_S, False, None),
            "performance_tier": (_I, False, TIERS)},
    "PSU": {"wattage": (_I, True, None), "efficiency_rating": (_S, False, None)},
    "Case": {"max_gpu_length_mm": (_I, True, None), "form_factors": (_L, True, ["ATX", "mATX", "ITX"])},
    "Storage": {"storage_type": (_S, True, None), "capacity_gb": (_I, True, None), "interface": (_S, True, None),
                "form_factor": (_S, True, None)},
}
SOURCE_TYPES = ("manufacturer", "technical_document", "other")


class CatalogValidationError(Exception):
    pass


class CatalogService:
    def __init__(self, components, rules):
        self.components, self.rules = components, rules

    # ---- validacion de entradas (lista blanca de campos, tipos y rangos) ----
    @staticmethod
    def _clean_text(value, field, required=True, max_len=120):
        if value is None or (isinstance(value, str) and not value.strip()):
            if required:
                raise CatalogValidationError(f"El campo {field} es obligatorio.")
            return None
        if not isinstance(value, str) or len(value.strip()) > max_len or any(ord(ch) < 32 for ch in value):
            raise CatalogValidationError(f"Valor invalido en {field}.")
        return value.strip()

    def _validate(self, category, data):
        if category not in FIELDS:
            raise CatalogValidationError("Categoria invalida.")
        brand = self._clean_text(data.get("brand"), "brand", max_len=60)
        model = self._clean_text(data.get("model"), "model")
        price = self._validate_price(data.get("reference_price_mxn"))
        specs_in, specs, extra = data.get("specs") or {}, {}, {}
        unknown = set(specs_in) - set(FIELDS[category])
        if unknown:
            raise CatalogValidationError("Campos no permitidos: " + ", ".join(sorted(unknown)))
        for name, definition in FIELDS[category].items():
            value = self._validate_field(name, specs_in.get(name), *definition)
            (extra if definition[0] == _L else specs)[name] = value
        return brand, model, price, specs, extra

    @staticmethod
    def _validate_price(price):
        if price in ("", None):
            return None
        if isinstance(price, bool) or not isinstance(price, int) or price < 0 or price > 10_000_000:
            raise CatalogValidationError("Precio de referencia invalido.")
        return price

    def _validate_field(self, name, val, typ, required, choices):
        if val in (None, "", []):
            if required:
                raise CatalogValidationError(f"El campo {name} es obligatorio.")
            return None
        if typ == _I:
            if isinstance(val, bool) or not isinstance(val, int) or val <= 0 or val > 100000:
                raise CatalogValidationError(f"{name} debe ser un entero positivo.")
        elif typ == _L:
            if not isinstance(val, list) or not all(isinstance(v, str) for v in val) or (choices and not set(val) <= set(choices)):
                raise CatalogValidationError(f"{name} contiene valores no permitidos.")
            return sorted(set(val))
        else:
            val = self._clean_text(val, name, required, 60)
        if choices and val not in choices:
            raise CatalogValidationError(f"{name} debe ser uno de: {', '.join(map(str, choices))}.")
        return val

    # ---- operaciones (RF-01: registrar, editar, dar de baja) ----
    def create_component(self, category, data):
        brand, model, price, specs, extra = self._validate(category, data)
        try:
            return self.components.save_component(category, brand, model, price, specs,
                                                  extra.get("memory_types"), extra.get("form_factors"))
        except Exception as exc:  # restriccion UNIQUE / CHECK
            raise CatalogValidationError(f"No se pudo registrar el componente: {exc}") from exc

    def update_component(self, comp_id, data):
        current = self.components.find_by_id(comp_id)
        if current is None:
            return False
        brand, model, price, specs, extra = self._validate(current.category, data)
        try:
            self.components.update_component(comp_id, current.category, brand, model, price, specs,
                                             extra.get("memory_types"), extra.get("form_factors"))
        except Exception as exc:
            raise CatalogValidationError(f"No se pudo actualizar el componente: {exc}") from exc
        return True

    def deactivate_component(self, comp_id):
        return self.components.set_active(comp_id, False)

    def activate_component(self, comp_id):
        return self.components.set_active(comp_id, True)

    def save_source(self, comp_id, data):
        if self.components.find_by_id(comp_id) is None:
            return None
        stype = data.get("source_type")
        if stype not in SOURCE_TYPES:
            raise CatalogValidationError("Tipo de fuente invalido.")
        url = self._clean_text(data.get("source_url"), "source_url", max_len=300)
        if not url.lower().startswith(("http://", "https://")):
            raise CatalogValidationError("La URL de la fuente debe iniciar con http:// o https://.")
        verified = data.get("verified_at") or date.today().isoformat()
        try:
            date.fromisoformat(verified)
        except (TypeError, ValueError):
            raise CatalogValidationError("Fecha de verificacion invalida (AAAA-MM-DD).")
        return self.components.save_source(comp_id, stype, url, self._clean_text(data.get("spec_version"), "spec_version", False),
                                           verified, self._clean_text(data.get("uncertainty_notes"), "uncertainty_notes", False, 500))

    def save_cpu_support(self, data):
        mb, cpu = self.components.find_by_id(data.get("motherboard_id")), self.components.find_by_id(data.get("cpu_id"))
        if not mb or mb.category != "Motherboard" or not cpu or cpu.category != "CPU":
            raise CatalogValidationError("Placa o CPU invalidos.")
        supported = data.get("is_supported")
        if not isinstance(supported, bool):
            raise CatalogValidationError("is_supported debe ser verdadero o falso.")
        self.components.save_cpu_support(mb.id, cpu.id, supported,
                                         self._clean_text(data.get("minimum_bios"), "minimum_bios", False, 40),
                                         self._clean_text(data.get("maximum_bios"), "maximum_bios", False, 40))

    def set_rule_active(self, rule_id, active):
        if not isinstance(active, bool):
            raise CatalogValidationError("active debe ser verdadero o falso.")
        return self.rules.set_active(rule_id, active)
