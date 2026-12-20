-- SpecMatch v1.1 - Esquema SQLite (21 tablas). Generado a partir de SpecMatch_Modelo_ER.dbml
PRAGMA foreign_keys = ON;

CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,                -- bcrypt con salt; nunca texto plano ni cifrado reversible
  role TEXT NOT NULL DEFAULT 'admin' CHECK (role = 'admin'),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE components (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  category TEXT NOT NULL CHECK (category IN ('CPU','Motherboard','RAM','GPU','PSU','Case','Storage')),
  brand TEXT NOT NULL,
  model TEXT NOT NULL,
  reference_price_mxn INTEGER CHECK (reference_price_mxn IS NULL OR reference_price_mxn >= 0),
  is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE (category, brand, model),
  UNIQUE (id, category)
);
CREATE INDEX ix_components_category ON components(category);

CREATE TABLE component_spec_sources (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  component_id INTEGER NOT NULL REFERENCES components(id) ON DELETE CASCADE,
  source_type TEXT NOT NULL CHECK (source_type IN ('manufacturer','technical_document','other')),
  source_url TEXT NOT NULL,
  spec_version TEXT,
  verified_at TEXT NOT NULL,
  uncertainty_notes TEXT
);

CREATE TABLE cpu_specs (
  component_id INTEGER PRIMARY KEY REFERENCES components(id) ON DELETE CASCADE,
  socket TEXT NOT NULL,
  max_memory_mhz INTEGER,
  tdp_watts INTEGER NOT NULL CHECK (tdp_watts > 0),
  performance_tier INTEGER CHECK (performance_tier IS NULL OR performance_tier BETWEEN 1 AND 5)
);

CREATE TABLE cpu_memory_types (
  cpu_id INTEGER NOT NULL REFERENCES cpu_specs(component_id) ON DELETE CASCADE,
  memory_type TEXT NOT NULL CHECK (memory_type IN ('DDR4','DDR5')),
  PRIMARY KEY (cpu_id, memory_type)
);

CREATE TABLE motherboard_specs (
  component_id INTEGER PRIMARY KEY REFERENCES components(id) ON DELETE CASCADE,
  socket TEXT NOT NULL,
  chipset TEXT NOT NULL,
  form_factor TEXT NOT NULL CHECK (form_factor IN ('ATX','mATX','ITX')),
  memory_type TEXT NOT NULL CHECK (memory_type IN ('DDR4','DDR5')),
  max_memory_mhz INTEGER,
  max_memory_gb INTEGER,
  memory_slots INTEGER
);

CREATE TABLE ram_specs (
  component_id INTEGER PRIMARY KEY REFERENCES components(id) ON DELETE CASCADE,
  memory_type TEXT NOT NULL CHECK (memory_type IN ('DDR4','DDR5')),
  capacity_gb INTEGER NOT NULL CHECK (capacity_gb > 0),
  modules_per_kit INTEGER NOT NULL DEFAULT 1 CHECK (modules_per_kit > 0),
  frequency_mhz INTEGER NOT NULL CHECK (frequency_mhz > 0),
  module_type TEXT NOT NULL CHECK (module_type IN ('DIMM','SO-DIMM'))
);

CREATE TABLE gpu_specs (
  component_id INTEGER PRIMARY KEY REFERENCES components(id) ON DELETE CASCADE,
  length_mm INTEGER NOT NULL CHECK (length_mm > 0),
  tdp_watts INTEGER NOT NULL CHECK (tdp_watts > 0),
  pcie_version TEXT,
  performance_tier INTEGER CHECK (performance_tier IS NULL OR performance_tier BETWEEN 1 AND 5)
);

CREATE TABLE psu_specs (
  component_id INTEGER PRIMARY KEY REFERENCES components(id) ON DELETE CASCADE,
  wattage INTEGER NOT NULL CHECK (wattage > 0),
  efficiency_rating TEXT
);

CREATE TABLE case_specs (
  component_id INTEGER PRIMARY KEY REFERENCES components(id) ON DELETE CASCADE,
  max_gpu_length_mm INTEGER NOT NULL CHECK (max_gpu_length_mm > 0)
);

CREATE TABLE storage_specs (
  component_id INTEGER PRIMARY KEY REFERENCES components(id) ON DELETE CASCADE,
  storage_type TEXT NOT NULL,
  capacity_gb INTEGER NOT NULL CHECK (capacity_gb > 0),
  interface TEXT NOT NULL,
  form_factor TEXT NOT NULL
);

CREATE TABLE case_form_factors (
  case_id INTEGER NOT NULL REFERENCES case_specs(component_id) ON DELETE CASCADE,
  form_factor TEXT NOT NULL CHECK (form_factor IN ('ATX','mATX','ITX')),
  PRIMARY KEY (case_id, form_factor)
);

CREATE TABLE motherboard_cpu_support (
  motherboard_id INTEGER NOT NULL REFERENCES motherboard_specs(component_id) ON DELETE CASCADE,
  cpu_model_id INTEGER NOT NULL REFERENCES cpu_specs(component_id) ON DELETE CASCADE,
  is_supported INTEGER NOT NULL DEFAULT 1 CHECK (is_supported IN (0,1)),
  minimum_bios TEXT,
  maximum_bios TEXT,
  PRIMARY KEY (motherboard_id, cpu_model_id)
);

CREATE TABLE balance_profiles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  target_resolution TEXT NOT NULL CHECK (target_resolution IN ('1080p','1440p','4K')),
  workload_type TEXT NOT NULL CHECK (workload_type IN ('gaming','workstation','general')),
  min_gap INTEGER NOT NULL,
  max_gap INTEGER NOT NULL,
  rationale TEXT NOT NULL,
  CHECK (min_gap <= max_gap),
  UNIQUE (target_resolution, workload_type)
);

CREATE TABLE builds (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
  name TEXT NOT NULL,
  target_resolution TEXT NOT NULL CHECK (target_resolution IN ('1080p','1440p','4K')),
  workload_type TEXT NOT NULL CHECK (workload_type IN ('gaming','workstation','general')),
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE build_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  build_id INTEGER NOT NULL REFERENCES builds(id) ON DELETE CASCADE,
  component_id INTEGER NOT NULL,
  category TEXT NOT NULL,
  quantity INTEGER NOT NULL DEFAULT 1,
  UNIQUE (build_id, component_id),
  FOREIGN KEY (component_id, category) REFERENCES components(id, category),
  CHECK (quantity > 0),
  CHECK (category NOT IN ('CPU','Motherboard','GPU','PSU','Case') OR quantity = 1)
);
CREATE UNIQUE INDEX ux_build_single_category ON build_items(build_id, category)
  WHERE category IN ('CPU','Motherboard','GPU','PSU','Case');

CREATE TABLE compatibility_rules (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  code TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  severity TEXT NOT NULL CHECK (severity IN ('CRITICAL','WARNING','INFO')),
  description TEXT NOT NULL,
  is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1))
);

CREATE TABLE validation_runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  build_id INTEGER NOT NULL REFERENCES builds(id) ON DELETE CASCADE,
  overall_status TEXT NOT NULL CHECK (overall_status IN ('PASS','WARN','FAIL')),
  estimated_watts INTEGER,
  recommended_psu_watts INTEGER,
  balance_summary TEXT,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE validation_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id INTEGER NOT NULL REFERENCES validation_runs(id) ON DELETE CASCADE,
  rule_id INTEGER NOT NULL REFERENCES compatibility_rules(id),
  component_id INTEGER REFERENCES components(id),
  status TEXT NOT NULL CHECK (status IN ('PASS','FAIL','WARN')),
  severity TEXT NOT NULL CHECK (severity IN ('CRITICAL','WARNING','INFO')),
  message TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE test_cases (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  code TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  description TEXT,
  input_data TEXT,
  expected_result TEXT NOT NULL,
  actual_result TEXT,
  execution_status TEXT NOT NULL DEFAULT 'NOT_RUN' CHECK (execution_status IN ('NOT_RUN','PASSED','FAILED')),
  executed_at TEXT
);

CREATE TABLE rule_test_cases (
  rule_id INTEGER NOT NULL REFERENCES compatibility_rules(id) ON DELETE CASCADE,
  test_case_id INTEGER NOT NULL REFERENCES test_cases(id) ON DELETE CASCADE,
  PRIMARY KEY (rule_id, test_case_id)
);
