"""PowerEstimator: aproximacion academica de demanda electrica (RF-05, REG-05)."""
import math
from ..models import PowerEstimate, LogEntry

COMMERCIAL_WATTAGES = [450, 500, 550, 600, 650, 700, 750, 850, 1000, 1200, 1300, 1600]
TDP_DISCLAIMER = "El TDP es una referencia termica y no equivale al consumo electrico medido."


class PowerEstimator:
    def __init__(self, base_load_watts=100, safety_margin=0.25):
        self.base_load_watts = base_load_watts
        self.safety_margin = safety_margin

    def estimate_demand(self, cpu, gpu):
        """(TDP CPU + TDP GPU + carga base) x (1 + margen). None si falta CPU o GPU."""
        if cpu is None or gpu is None:
            return PowerEstimate(None, None, self.base_load_watts, self.safety_margin,
                                 ["Demanda no evaluable: falta CPU o GPU. " + TDP_DISCLAIMER])
        demand = (cpu.specs["tdp_watts"] + gpu.specs["tdp_watts"] + self.base_load_watts) * (1 + self.safety_margin)
        estimated = math.ceil(demand)
        return PowerEstimate(estimated, self.round_to_commercial(estimated), self.base_load_watts,
                             self.safety_margin, [TDP_DISCLAIMER])

    @staticmethod
    def round_to_commercial(watts):
        for w in COMMERCIAL_WATTAGES:
            if watts <= w:
                return w
        return math.ceil(watts / 100) * 100   # por encima de la tabla comercial: siguiente centena

    def check_psu_capacity(self, estimate, psu):
        """REG-05. Nunca produce FAIL: una PSU insuficiente es WARN / WARNING."""
        if estimate.estimated_watts is None:
            return LogEntry("REG-05", "WARN", "INFO", "REG-05 no evaluable: falta CPU o GPU. " + TDP_DISCLAIMER,
                            check="potencia")
        if psu is None:
            return LogEntry("REG-05", "WARN", "INFO",
                            f"Sin PSU seleccionada. Demanda estimada {estimate.estimated_watts} W; "
                            f"potencia recomendada {estimate.recommended_psu_watts} W. " + TDP_DISCLAIMER, check="potencia")
        wattage = psu.specs["wattage"]
        if wattage < estimate.estimated_watts:
            return LogEntry("REG-05", "WARN", "WARNING",
                            f"Capacidad estimada insuficiente: la PSU entrega {wattage} W y la demanda estimada es "
                            f"{estimate.estimated_watts} W (recomendada {estimate.recommended_psu_watts} W). " + TDP_DISCLAIMER,
                            psu.id, "potencia")
        return LogEntry("REG-05", "PASS", "INFO",
                        f"Capacidad suficiente: PSU de {wattage} W frente a una demanda estimada de "
                        f"{estimate.estimated_watts} W. " + TDP_DISCLAIMER, psu.id, "potencia")

    @staticmethod
    def collect_uncertainty_notes(components):
        """Notas de incertidumbre registradas en las fuentes de CPU y GPU (TDP)."""
        notes = []
        for c in components:
            if c is not None and c.category in ("CPU", "GPU"):
                for s in c.sources:
                    if s.get("uncertainty_notes"):
                        notes.append(f"{c.name}: {s['uncertainty_notes']}")
        return notes
