"""Catalogo semilla de SpecMatch (30 componentes) y datos de referencia.

Los valores se contrastaron con las fichas publicas de los fabricantes el 2026-12-19. Cada componente
lleva su fuente (component_spec_sources) y una nota de incertidumbre: las fichas cambian por revision
de hardware o variante, por lo que antes de usar el sistema fuera del contexto academico deben
volver a contrastarse contra la ficha vigente.
"""

CAPTURE_DATE = "2026-12-19"
SPEC_NOTE = ("Valores contrastados con la ficha publica del fabricante en la fecha de captura. "
             "Pueden variar segun la revision de hardware o la variante del fabricante.")

SOURCE_ROOTS = {
    "AMD": "https://www.amd.com/en/products/specifications.html",
    "Intel": "https://www.intel.com/content/www/us/en/ark.html",
    "NVIDIA": "https://www.nvidia.com/en-us/geforce/graphics-cards/",
    "ASUS": "https://www.asus.com/motherboards-components/",
    "Gigabyte": "https://www.gigabyte.com/Motherboard",
    "MSI": "https://www.msi.com/Motherboards",
    "Kingston": "https://www.kingston.com/en/memory/gaming",
    "Corsair": "https://www.corsair.com/",
    "G.Skill": "https://www.gskill.com/products/1/165/Desktop-Memory",
    "Sapphire": "https://www.sapphiretech.com/",
    "Cooler Master": "https://www.coolermaster.com/",
    "NZXT": "https://nzxt.com/",
    "Samsung": "https://semiconductor.samsung.com/consumer-storage/",
    "Western Digital": "https://www.westerndigital.com/",
    "Crucial": "https://www.crucial.com/ssd",
}

# URL oficial de producto / especificaciones por modelo (aportadas por el autor tras contrastar cada ficha el 2026-12-19)
SOURCE_URLS = {
    "Ryzen 5 5600":
        "https://www.amd.com/es/support/downloads/drivers.html/processors/ryzen/ryzen-5000-series/amd-ryzen-5-5600.html",
    "Core i5-12400F":
        "https://www.intel.com/content/www/us/en/products/sku/134587/intel-core-i512400f-processor-18m-cache-up-to-4-40-ghz/specifications.html",
    "Ryzen 5 7600":
        "https://www.amd.com/es/products/processors/desktops/ryzen/7000-series/amd-ryzen-5-7600.html",
    "Core i5-13600K":
        "https://www.intel.com/content/www/us/en/products/sku/230493/intel-core-i513600k-processor-24m-cache-up-to-5-10-ghz/specifications.html",
    "Ryzen 7 7800X3D":
        "https://www.amd.com/es/products/processors/desktops/ryzen/7000-series/amd-ryzen-7-7800x3d.html",
    "H510":
        "https://support.nzxt.com/hc/es-es/articles/37464879064347-Especificaciones-de-la-Serie-H510",
    "MasterBox NR200P":
        "https://www.coolermaster.com/es-global/products/masterbox-nr200p.html",
    "MasterBox Q300L":
        "https://www.coolermaster.com/en-global/products/masterbox-q300l.html",
    "4000D Airflow":
        "https://www.corsair.com/es/es/p/pc-cases/cc-9011200-ww/4000",
    "Dual GeForce RTX 4060 OC 8GB":
        "https://www.asus.com/mx/motherboards-components/graphics-cards/dual/dual-rtx4060-o8g/techspec/",
    "GeForce RTX 4060 Ti VENTUS 2X BLACK 8G OC":
        "https://mx.msi.com/Graphics-Card/GeForce-RTX-4060-Ti-VENTUS-2X-BLACK-8G-OC/Specification",
    "PULSE Radeon RX 7800 XT 16GB":
        "https://www.sapphiretech.com/es-es/consumer/pulse-radeon-rx-7800-xt-16g-gddr6",
    "TUF Gaming GeForce RTX 4070 Ti SUPER 16GB":
        "https://www.asus.com/mx/motherboards-components/graphics-cards/tuf-gaming/tuf-rtx4070tis-16g-gaming/techspec/",
    "GeForce RTX 4090 GAMING OC 24GB":
        "https://www.gigabyte.com/mx/Graphics-Card/GV-N4090GAMING-OC-24GD-rev-10-11/sp",
    "TUF Gaming B550-PLUS":
        "https://www.asus.com/mx/motherboards-components/motherboards/tuf-gaming/tuf-gaming-b550-plus/techspec/",
    "B550M DS3H":
        "https://www.gigabyte.com/mx/Motherboard/B550M-DS3H-rev-10-11-12-13/sp",
    "PRO B760M-A DDR4":
        "https://www.msi.com/Motherboard/PRO-B760M-A-DDR4/Specification",
    "B650 AORUS ELITE AX":
        "https://www.gigabyte.com/mx/Motherboard/B650-AORUS-ELITE-AX-rev-10-11/sp",
    "MAG Z790 TOMAHAWK WIFI":
        "https://mx.msi.com/Motherboard/MAG-Z790-TOMAHAWK-WIFI/Specification",
    "CX550":
        "https://www.corsair.com/us/en/p/psu/cp-9020277-na/cx-series-cx550-550-watt-80-plus-bronze-atx-power-supply-cp-9020277-na",
    "MWE 650 Bronze V2":
        "https://www.coolermaster.com/en-global/products/mwe-650-bronze-v2.html",
    "RM750e":
        "https://www.corsair.com/us/en/p/psu/cp-9020295-na/rme-series-rm750e-fully-modular-low-noise-atx-power-supply-cp-9020295-na",
    "RM1000x":
        "https://www.corsair.com/us/en/p/psu/cp-9020271-na/rmx-series-rm1000x-fully-modular-power-supply-cp-9020271-na",
    "Fury Beast 16GB (2x8GB) DDR4-3200":
        "https://www.kingston.com/en/memory/search?partid=KF432C16BBK2%2F16WP",
    "Vengeance LPX 32GB (2x16GB) DDR4-3600":
        "https://www.corsair.com/ww/es/p/memory/cmk32gx4m2d3600c16/vengeancea-lpx-32gb-2-x-16gb-ddr4-dram-3600mhz-c16-memory-kit-black-cmk32gx4m2d3600c16",
    "Fury Beast 32GB (2x16GB) DDR5-5600":
        "https://www.kingston.com/es/memory/search?partId=KF556C40BBK2-32",
    "Trident Z5 RGB 64GB (2x32GB) DDR5-6000":
        "https://www.gskill.com/product/165/374/1682577043/F5-6000J3636F32GX2-TZ5RK",
    "980 1TB NVMe":
        "https://semiconductor.samsung.com/consumer-storage/internal-ssd/980/",
    "Blue SN580 1TB NVMe":
        "https://www.westerndigital.com/products/internal-drives/wd-blue-sn580-nvme-ssd",
    "MX500 1TB SATA":
        "https://www.crucial.com/ssd/mx500/ct1000mx500ssd1",
}

# (categoria, marca, modelo, precio_ref_mxn, specs, extras, nota_incertidumbre_adicional)
# extras: memory_types (CPU), form_factors (Case)
CATALOG = [
    # ---------------- CPU (5) ----------------
    ("CPU", "AMD", "Ryzen 5 5600", 2400,
     dict(socket="AM4", max_memory_mhz=3200, tdp_watts=65, performance_tier=2),
     dict(memory_types=["DDR4"]), None),
    ("CPU", "Intel", "Core i5-12400F", 2600,
     dict(socket="LGA1700", max_memory_mhz=4800, tdp_watts=65, performance_tier=2),
     dict(memory_types=["DDR4", "DDR5"]),
     "TDP = Processor Base Power; el consumo maximo en turbo es mayor (hasta 117 W). Frecuencia maxima: DDR5-4800 / DDR4-3200."),
    ("CPU", "AMD", "Ryzen 5 7600", 4300,
     dict(socket="AM5", max_memory_mhz=5200, tdp_watts=65, performance_tier=3),
     dict(memory_types=["DDR5"]), None),
    ("CPU", "Intel", "Core i5-13600K", 6500,
     dict(socket="LGA1700", max_memory_mhz=5600, tdp_watts=125, performance_tier=4),
     dict(memory_types=["DDR4", "DDR5"]),
     "TDP = Processor Base Power; el consumo maximo en turbo es considerablemente mayor (181 W). Frecuencia maxima: DDR5-5600 / DDR4-3200."),
    ("CPU", "AMD", "Ryzen 7 7800X3D", 7900,
     dict(socket="AM5", max_memory_mhz=5200, tdp_watts=120, performance_tier=5),
     dict(memory_types=["DDR5"]), None),
    # ---------------- Motherboard (5) ----------------
    ("Motherboard", "ASUS", "TUF Gaming B550-PLUS", 2900,
     dict(socket="AM4", chipset="B550", form_factor="ATX", memory_type="DDR4",
          max_memory_mhz=4600, max_memory_gb=128, memory_slots=4), {},
     "Frecuencia maxima OC: 4600 MHz con Ryzen 5000/3000 (hasta 4800 MHz con Ryzen 4000 G-Series); se registra el valor para Ryzen 5000."),
    ("Motherboard", "Gigabyte", "B550M DS3H", 1800,
     dict(socket="AM4", chipset="B550", form_factor="mATX", memory_type="DDR4",
          max_memory_mhz=4733, max_memory_gb=128, memory_slots=4), {},
     ("BIOS minima para Ryzen 5 5600: F14 en las revisiones 1.0/1.1/1.2/1.3 y F1 en las revisiones 1.5/1.7; "
      "se registra F14 (caso conservador) porque el catalogo no distingue la revision de la placa.")),
    ("Motherboard", "MSI", "PRO B760M-A DDR4", 2700,
     dict(socket="LGA1700", chipset="B760", form_factor="mATX", memory_type="DDR4",
          max_memory_mhz=5333, max_memory_gb=128, memory_slots=4), {},
     ("Soporte del Core i5-13600K sin actualizacion de BIOS requerida segun el fabricante; pendiente de confirmar contra la version "
      "inicial exacta de BIOS de la unidad, por eso no se registra en motherboard_cpu_support.")),
    ("Motherboard", "Gigabyte", "B650 AORUS ELITE AX", 4800,
     dict(socket="AM5", chipset="B650", form_factor="ATX", memory_type="DDR5",
          max_memory_mhz=8000, max_memory_gb=256, memory_slots=4), {}, None),
    ("Motherboard", "MSI", "MAG Z790 TOMAHAWK WIFI", 5600,
     dict(socket="LGA1700", chipset="Z790", form_factor="ATX", memory_type="DDR5",
          max_memory_mhz=7200, max_memory_gb=256, memory_slots=4), {},
     "Frecuencia maxima OC publicada como 7200+ MHz; se registra 7200 MHz."),
    # ---------------- RAM (4) ----------------
    ("RAM", "Kingston", "Fury Beast 16GB (2x8GB) DDR4-3200", 700,
     dict(memory_type="DDR4", capacity_gb=16, modules_per_kit=2, frequency_mhz=3200, module_type="DIMM"), {}, None),
    ("RAM", "Corsair", "Vengeance LPX 32GB (2x16GB) DDR4-3600", 1400,
     dict(memory_type="DDR4", capacity_gb=32, modules_per_kit=2, frequency_mhz=3600, module_type="DIMM"), {}, None),
    ("RAM", "Kingston", "Fury Beast 32GB (2x16GB) DDR5-5600", 1800,
     dict(memory_type="DDR5", capacity_gb=32, modules_per_kit=2, frequency_mhz=5600, module_type="DIMM"), {}, None),
    ("RAM", "G.Skill", "Trident Z5 RGB 64GB (2x32GB) DDR5-6000", 4200,
     dict(memory_type="DDR5", capacity_gb=64, modules_per_kit=2, frequency_mhz=6000, module_type="DIMM"), {}, None),
    # ---------------- GPU (5) ----------------
    ("GPU", "ASUS", "Dual GeForce RTX 4060 OC 8GB", 5200,
     dict(length_mm=227, tdp_watts=115, pcie_version="4.0", performance_tier=2), {},
     "Longitud segun la variante del fabricante; potencia de 115 W es un valor de referencia pendiente de confirmacion especifica del fabricante."),
    ("GPU", "MSI", "GeForce RTX 4060 Ti VENTUS 2X BLACK 8G OC", 7200,
     dict(length_mm=199, tdp_watts=160, pcie_version="4.0", performance_tier=3), {},
     "Variante VENTUS 2X BLACK 8G OC segun la ficha oficial de MSI Mexico (160 W, 199 mm); la variante sin OC puede diferir."),
    ("GPU", "Sapphire", "PULSE Radeon RX 7800 XT 16GB", 10500,
     dict(length_mm=280, tdp_watts=266, pcie_version="4.0", performance_tier=4), {},
     "Potencia = Total Board Power de la ficha; la variante PULSE puede diferir ligeramente en longitud."),
    ("GPU", "ASUS", "TUF Gaming GeForce RTX 4070 Ti SUPER 16GB", 18500,
     dict(length_mm=305, tdp_watts=285, pcie_version="4.0", performance_tier=4), {},
     "Longitud de 305 mm para esta variante; la variante OG tiene dimensiones diferentes."),
    ("GPU", "Gigabyte", "GeForce RTX 4090 GAMING OC 24GB", 38000,
     dict(length_mm=340, tdp_watts=450, pcie_version="4.0", performance_tier=5), {},
     ("Longitud segun la variante del fabricante; potencia de 450 W es un valor de referencia "
      "pendiente de confirmacion especifica del fabricante.")),
    # ---------------- PSU (4) ----------------
    ("PSU", "Corsair", "CX550", 1100, dict(wattage=550, efficiency_rating="80 PLUS Bronze"), {}, None),
    ("PSU", "Cooler Master", "MWE 650 Bronze V2", 1300, dict(wattage=650, efficiency_rating="80 PLUS Bronze"), {}, None),
    ("PSU", "Corsair", "RM750e", 2200, dict(wattage=750, efficiency_rating="80 PLUS Gold"), {},
     "Corsair publica varias revisiones con distinto numero de parte; no se asigna SKU y se documenta la URL consultada."),
    ("PSU", "Corsair", "RM1000x", 3600, dict(wattage=1000, efficiency_rating="80 PLUS Gold"), {},
     "Corsair publica varias revisiones con distinto numero de parte; no se asigna SKU y se documenta la URL consultada."),
    # ---------------- Case (4) ----------------
    ("Case", "NZXT", "H510", 1600, dict(max_gpu_length_mm=381), dict(form_factors=["ATX", "mATX", "ITX"]), None),
    ("Case", "Cooler Master", "MasterBox NR200P", 2400, dict(max_gpu_length_mm=330), dict(form_factors=["ITX"]),
     ("Admite placas Mini-ITX y Mini-DTX (esta ultima fuera del alcance del catalogo). "
      "La longitud maxima de GPU depende de la configuracion de ventiladores/radiador.")),
    ("Case", "Cooler Master", "MasterBox Q300L", 1000, dict(max_gpu_length_mm=360), dict(form_factors=["mATX", "ITX"]), None),
    ("Case", "Corsair", "4000D Airflow", 1900, dict(max_gpu_length_mm=360), dict(form_factors=["ATX", "mATX", "ITX"]),
     "Admite tambien E-ATX (maximo 305 x 277 mm), factor de forma fuera del alcance del catalogo."),
    # ---------------- Storage (3) ----------------
    ("Storage", "Samsung", "980 1TB NVMe", 1500,
     dict(storage_type="SSD", capacity_gb=1000, interface="NVMe PCIe 3.0", form_factor="M.2 2280"), {}, None),
    ("Storage", "Western Digital", "Blue SN580 1TB NVMe", 1300,
     dict(storage_type="SSD", capacity_gb=1000, interface="NVMe PCIe 4.0", form_factor="M.2 2280"), {}, None),
    ("Storage", "Crucial", "MX500 1TB SATA", 1700,
     dict(storage_type="SSD", capacity_gb=1000, interface="SATA III", form_factor='2.5"'), {}, None),
]

# Soporte CPU-placa documentado (motherboard, cpu, is_supported, minimum_bios, maximum_bios).
# Las combinaciones del mismo socket que no aparecen aqui producen WARN/INFO (no verificado).
CPU_SUPPORT = [
    ("TUF Gaming B550-PLUS", "Ryzen 5 5600", 1, None, None),
    ("B550M DS3H", "Ryzen 5 5600", 1, "F14", None),
    ("PRO B760M-A DDR4", "Core i5-12400F", 1, None, None),
    ("MAG Z790 TOMAHAWK WIFI", "Core i5-12400F", 1, None, None),
    ("MAG Z790 TOMAHAWK WIFI", "Core i5-13600K", 1, None, None),
    ("B650 AORUS ELITE AX", "Ryzen 5 7600", 1, None, None),
    ("B650 AORUS ELITE AX", "Ryzen 7 7800X3D", 1, None, None),
]

RULES = [
    ("REG-01", "Socket CPU-placa", "CRITICAL",
     "El socket del procesador debe coincidir con el de la placa base."),
    ("REG-02", "Soporte de CPU y BIOS", "CRITICAL",
     "Verifica en motherboard_cpu_support que la placa documente soporte para el procesador; si exige BIOS minima emite una advertencia informativa."),
    ("REG-03", "Memoria RAM", "CRITICAL",
     "Tipo DDR4/DDR5 coherente entre RAM, placa y CPU; frecuencia, capacidad total, modulos y formato (DIMM) segun los datos disponibles."),
    ("REG-04A", "Factor de forma", "CRITICAL",
     "El factor de forma de la placa debe estar soportado por el gabinete."),
    ("REG-04B", "Longitud de GPU", "CRITICAL",
     "La longitud de la GPU no debe exceder el maximo admitido por el gabinete."),
    ("REG-05", "Capacidad de la PSU", "WARNING",
     "Demanda estimada = (TDP CPU + TDP GPU + 100 W) x 1.25 comparada con la potencia de la PSU. Genera advertencia, nunca fallo automatico."),
]

# (uso, resolucion, min_gap, max_gap, justificacion)   gap = tier_GPU - tier_CPU
BALANCE_PROFILES = [
    ("gaming", "1080p", -1, 1, "Resolucion baja: el CPU pesa mas; la diferencia debe ser pequena."),
    ("gaming", "1440p", -1, 2, "Carga repartida; se tolera una GPU algo superior."),
    ("gaming", "4K", 0, 3, "Resolucion alta: la GPU domina; se tolera una GPU claramente superior."),
    ("workstation", "1080p", -2, 1, "Cargas multihilo: el CPU debe igualar o superar a la GPU."),
    ("workstation", "1440p", -2, 1, "Igual que 1080p; la resolucion influye poco."),
    ("workstation", "4K", -1, 2, "Algo mas de peso en GPU por visualizacion."),
    ("general", "1080p", -2, 2, "Uso mixto: tolerancia amplia."),
    ("general", "1440p", -2, 2, "Uso mixto: tolerancia amplia."),
    ("general", "4K", -1, 3, "Uso mixto con pantalla de alta resolucion."),
]
