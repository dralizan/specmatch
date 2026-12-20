# SpecMatch · Prototipo (v1.0)

Validador web de compatibilidad de hardware de PC: reglas de socket, BIOS, memoria, factor de forma y longitud de GPU,
estimación de demanda eléctrica (PSU) y orientación cualitativa de balance CPU/GPU.
Producto transversal de Ingeniería de Software (INGE00031).

**Stack:** Python 3 · Flask · SQLite · HTML/CSS/JavaScript sin dependencias · pytest.

## Ejecución

```bash
pip install -r requirements.txt
python manage.py create-admin admin@specmatch.local      # pide la contraseña (mín. 10 caracteres)
python manage.py run --port 5000                          # http://127.0.0.1:5000
```

La primera ejecución crea `specmatch.db` con las 21 tablas y el catálogo semilla de 30 componentes.
El **configurador** y el **catálogo** son de consulta interna sin cuenta; la **administración** (`/admin`) exige sesión de administrador.
Variables opcionales: `SPECMATCH_DB` (ruta de la base), `SPECMATCH_SECRET_KEY` (clave de sesión), `SPECMATCH_ADMIN_PASSWORD`.

## Pruebas

```bash
python -m pytest tests -q                         # 128 pruebas, incluye pruebas en navegador (Chrome/Playwright)
python -m pytest tests -q --cov=app               # cobertura
python manage.py sync-tests                       # vuelca tests/resultados.json en test_cases / rule_test_cases
```

Las pruebas de navegador usan Playwright y se omiten automáticamente si no hay navegador (`pip install playwright`).
Cada prueba lleva un marcador `@pytest.mark.case("CP-xx", req="RF-xx", rule="REG-xx")`; al terminar, `tests/resultados.json`
registra requisito ↔ caso ↔ resultado (base de la matriz de trazabilidad).

## Arquitectura (capas)

| Capa | Módulos |
|---|---|
| Presentación | `app/templates`, `app/static` (configurador, catálogo, administración) |
| Aplicación | `app/routes.py` (Flask, API JSON), `app/__init__.py` (fábrica, cabeceras de seguridad) |
| Lógica de negocio | `app/services/engine.py` (REG-01…REG-05, filtro RF-02), `power.py`, `balance.py`, `catalog.py`, `auth.py`, `report.py` |
| Persistencia | `app/repositories.py`, `app/schema.sql`, `app/db.py`, `app/seed*.py` |

Las reglas viven en código (`engine.py`); la tabla `compatibility_rules` solo guarda metadatos y el estado activo.

## Reglas implementadas

| Regla | Criterio | Resultado |
|---|---|---|
| REG-01 | socket CPU = socket placa | FAIL / CRITICAL |
| REG-02 | soporte CPU–placa documentado; BIOS mínima | FAIL si no soportado; WARN/WARNING si exige BIOS; WARN/INFO si no hay dato |
| REG-03 | tipo DDR, frecuencia, capacidad, módulos, formato | FAIL por tipo/capacidad/módulos; WARN/INFO por frecuencia o datos faltantes |
| REG-04A | factor de forma de la placa ∈ gabinete | FAIL / CRITICAL |
| REG-04B | longitud GPU ≤ máximo del gabinete | FAIL / CRITICAL |
| REG-05 | (TDP CPU + TDP GPU + 100 W) × 1.25 vs PSU | WARN/WARNING; nunca FAIL |

Estado global: FAIL > WARN > PASS.

## Seguridad (RNF-03)

Contraseñas con **hash bcrypt** (salt por contraseña; es un hash, no cifrado reversible) · consultas SQL parametrizadas ·
lista blanca de campos/tipos/rangos en el alta de componentes · bloqueo tras 5 intentos fallidos de acceso ·
cabeceras CSP/`nosniff`/`X-Frame-Options`, sin scripts ni estilos en línea y contenido dinámico insertado con `textContent` ·
las rutas de administración exigen sesión y `Content-Type: application/json` (mitigación CSRF junto con cookie `SameSite=Lax`).

## Limitaciones conocidas

* El catálogo de 30 componentes se contrastó con las fichas públicas de los fabricantes el 2026-12-19; las fichas cambian por revisión de hardware o variante, así que debe recontrastarse antes de un uso real. Quedan como valores de referencia la potencia de la RTX 4060 OC (115 W) y de la RTX 4090 (450 W), y la BIOS mínima del Ryzen 5 5600 en la B550M DS3H se registra como F14 (revisiones 1.0–1.3; F1 en las 1.5/1.7). Cada registro lo declara en `uncertainty_notes`.
* `performance_tier` y los umbrales de `balance_profiles` son criterios heurísticos académicos, no mediciones.
* TDP no equivale a consumo medido; los precios son valores de referencia, no precios en tiempo real.
* No se captura la versión de BIOS instalada: REG-02 emite una advertencia informativa con la BIOS mínima.
* Servidor de desarrollo de Flask; para producción usar un servidor WSGI, HTTPS y una `SPECMATCH_SECRET_KEY` fija.
