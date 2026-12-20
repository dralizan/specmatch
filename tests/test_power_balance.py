"""REG-05 (RF-05) y balance CPU/GPU (RF-06)."""
import pytest
from app.models import Component
from app.services.power import PowerEstimator, TDP_DISCLAIMER
from app.services.balance import BalanceEvaluator


def fake(cat, **specs):
    return Component(id=900 + len(specs), category=cat, brand="T", model="x", reference_price_mxn=None, is_active=True, specs=specs)


# ------------------------------------------------------------------ RF-05
@pytest.mark.case("CP-06", req="RF-05", rule="REG-05", title="Formula (TDP CPU + TDP GPU + 100 W) x 1.25 con cualquier par CPU/GPU del catalogo")
@pytest.mark.parametrize("cpu", ["Ryzen 5 5600", "i5-13600K", "Ryzen 7 7800X3D"])
@pytest.mark.parametrize("gpu", ["RTX 4060 OC", "RX 7800 XT", "RTX 4090"])
def test_power_formula(ctx, cpu, gpu):
    c, g = ctx.c(cpu), ctx.c(gpu)
    expected = -(-((c.specs["tdp_watts"] + g.specs["tdp_watts"] + 100) * 125) // 100)   # techo entero de x1.25
    est = PowerEstimator().estimate_demand(c, g)
    assert est.estimated_watts == expected
    assert est.recommended_psu_watts >= est.estimated_watts


@pytest.mark.case("CP-06", req="RF-05", rule="REG-05", title="Valores exactos de la formula y redondeo comercial")
def test_power_exact_values(ctx):
    est = PowerEstimator().estimate_demand(ctx.c("Ryzen 5 7600"), ctx.c("RTX 4060 OC"))
    assert (est.estimated_watts, est.recommended_psu_watts) == (350, 450)
    est = PowerEstimator().estimate_demand(ctx.c("i5-13600K"), ctx.c("RTX 4090"))
    assert (est.estimated_watts, est.recommended_psu_watts) == (844, 850)
    assert PowerEstimator.round_to_commercial(451) == 500
    assert PowerEstimator.round_to_commercial(1600) == 1600
    assert PowerEstimator.round_to_commercial(1650) == 1700    # fuera de tabla: siguiente centena


@pytest.mark.case("CP-06", req="RF-05", rule="REG-05", title="PSU: limite exacto = PASS; por debajo = WARN/WARNING; nunca FAIL")
def test_psu_boundary_and_never_fail():
    cpu, gpu = fake("CPU", tdp_watts=100), fake("GPU", tdp_watts=100)      # (100+100+100)*1.25 = 375
    pe = PowerEstimator()
    est = pe.estimate_demand(cpu, gpu)
    assert est.estimated_watts == 375
    assert pe.check_psu_capacity(est, fake("PSU", wattage=375)).status == "PASS"
    low = pe.check_psu_capacity(est, fake("PSU", wattage=374))
    assert (low.status, low.severity) == ("WARN", "WARNING")
    tiny = pe.check_psu_capacity(est, fake("PSU", wattage=100))
    assert tiny.status != "FAIL"


@pytest.mark.case("CP-06", req="RF-05", rule="REG-05", title="La interfaz indica que el TDP no es consumo medido; sin CPU/GPU no evalua")
def test_power_disclaimer_and_missing(ctx):
    pe = PowerEstimator()
    est = pe.estimate_demand(ctx.c("Ryzen 5 7600"), ctx.c("RTX 4060 OC"))
    log = pe.check_psu_capacity(est, ctx.c("CX550"))
    assert TDP_DISCLAIMER in log.message and TDP_DISCLAIMER in est.warnings[0]
    none = pe.estimate_demand(None, ctx.c("RTX 4060 OC"))
    assert none.estimated_watts is None and pe.check_psu_capacity(none, ctx.c("CX550")).status == "WARN"
    no_psu = pe.check_psu_capacity(est, None)
    assert no_psu.status == "WARN" and "450" in no_psu.message


@pytest.mark.case("CP-06", req="RF-05", rule="REG-05", title="Notas de incertidumbre de CPU/GPU se propagan al resultado")
def test_uncertainty_notes(ctx):
    notes = PowerEstimator.collect_uncertainty_notes([ctx.c("i5-13600K"), ctx.c("RTX 4090"), ctx.c("CX550")])
    assert len(notes) == 2 and any("turbo" in n for n in notes)


# ------------------------------------------------------------------ RF-06
@pytest.mark.case("CP-08", req="RF-06", title="Balance cualitativo segun resolucion y uso")
@pytest.mark.parametrize("cpu,gpu,res,work,status", [
    ("Ryzen 7 7800X3D", "RTX 4060 OC", "1080p", "gaming", "cpu_heavy"),    # gap 2-5 = -3 < -1
    ("Ryzen 5 5600", "RTX 4090", "1080p", "gaming", "gpu_heavy"),          # gap 3 > 1
    ("Ryzen 5 7600", "RTX 4060 Ti", "1080p", "gaming", "balanced"),        # gap 0
    ("Ryzen 5 7600", "RTX 4090", "4K", "gaming", "balanced"),              # gap 2 <= 3
    ("Ryzen 5 7600", "RTX 4090", "1080p", "gaming", "gpu_heavy"),          # mismo par, otra resolucion
    ("Ryzen 7 7800X3D", "RTX 4060 OC", "1080p", "workstation", "cpu_heavy")])  # gap -3 < -2
def test_balance(ctx, cpu, gpu, res, work, status):
    prof = ctx.comps.get_balance_profile(res, work)
    out = BalanceEvaluator().evaluate(ctx.c(cpu), ctx.c(gpu), prof)
    assert out["status"] == status
    assert "%" not in out["summary"] and "no es una medicion" in out["summary"]


@pytest.mark.case("CP-08", req="RF-06", title="Balance: limites exactos del perfil y casos no evaluables")
def test_balance_boundaries_and_not_evaluable(ctx):
    prof = {"workload_type": "gaming", "target_resolution": "1080p", "min_gap": -1, "max_gap": 1}
    ev = BalanceEvaluator()
    cpu = lambda t: fake("CPU", performance_tier=t)
    gpu = lambda t: fake("GPU", performance_tier=t)
    assert ev.evaluate(cpu(3), gpu(4), prof)["status"] == "balanced"      # gap == max_gap
    assert ev.evaluate(cpu(3), gpu(5), prof)["status"] == "gpu_heavy"     # gap == max_gap + 1
    assert ev.evaluate(cpu(3), gpu(2), prof)["status"] == "balanced"      # gap == min_gap
    assert ev.evaluate(cpu(4), gpu(2), prof)["status"] == "cpu_heavy"     # gap == min_gap - 1
    assert ev.evaluate(None, gpu(3), prof)["status"] == "not_evaluable"
    assert ev.evaluate(cpu(3), gpu(3), None)["status"] == "not_evaluable"
    assert ev.evaluate(cpu(None), gpu(3), prof)["status"] == "not_evaluable"
    assert ev.evaluate(cpu(3), gpu(None), prof)["status"] == "not_evaluable"
