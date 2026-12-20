"""BalanceEvaluator: orientacion cualitativa CPU/GPU (RF-06). No calcula porcentajes de cuello de botella."""

DISCLAIMER = "Orientacion cualitativa basada en categorias de rendimiento relativo; no es una medicion ni un porcentaje de cuello de botella."


class BalanceEvaluator:
    def evaluate(self, cpu, gpu, profile):
        if cpu is None or gpu is None:
            return self._result("not_evaluable", None, "Balance no evaluable: falta CPU o GPU.")
        if profile is None:
            return self._result("not_evaluable", None, "Balance no evaluable: no existe un perfil para la resolucion/uso elegidos.")
        t_cpu, t_gpu = cpu.specs.get("performance_tier"), gpu.specs.get("performance_tier")
        if t_cpu is None or t_gpu is None:
            return self._result("not_evaluable", None,
                                "Balance no evaluable: falta la categoria de rendimiento (performance_tier) del CPU o de la GPU.")
        gap = t_gpu - t_cpu
        ctx = f"{profile['workload_type']} a {profile['target_resolution']}"
        if gap > profile["max_gap"]:
            return self._result("gpu_heavy", gap,
                                f"Para {ctx}, la GPU es de una categoria claramente superior al CPU (diferencia {gap}). "
                                "El CPU podria limitar el aprovechamiento de la GPU.")
        if gap < profile["min_gap"]:
            return self._result("cpu_heavy", gap,
                                f"Para {ctx}, el CPU es de una categoria claramente superior a la GPU (diferencia {gap}). "
                                "La GPU podria ser el componente limitante.")
        return self._result("balanced", gap, f"Para {ctx}, la combinacion CPU/GPU es equilibrada (diferencia {gap}).")

    @staticmethod
    def _result(status, gap, text):
        return {"status": status, "gap": gap, "summary": text + " " + DISCLAIMER}
