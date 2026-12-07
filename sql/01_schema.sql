-- Логическая схема БД СППР «ConfigAdvisor» (вариант 22, ОКВЭД 62.02)
DROP TABLE IF EXISTS commissioning_tasks, recommendations, config_components,
    components, hw_configs, requirements, projects, clients, consultants CASCADE;

CREATE TABLE consultants (
    consultant_id  SERIAL PRIMARY KEY,
    full_name      VARCHAR(120) NOT NULL,
    role           VARCHAR(60)  NOT NULL
);

CREATE TABLE clients (
    client_id      SERIAL PRIMARY KEY,
    client_name    VARCHAR(150) NOT NULL,
    industry       VARCHAR(80),
    is_kii_subject BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE projects (
    project_id     SERIAL PRIMARY KEY,
    project_code   VARCHAR(20) NOT NULL UNIQUE,
    client_id      INTEGER NOT NULL REFERENCES clients(client_id),
    consultant_id  INTEGER NOT NULL REFERENCES consultants(consultant_id),
    stage          VARCHAR(30) NOT NULL DEFAULT 'survey'
                   CHECK (stage IN ('survey','design','approval','commissioning','closed')),
    created_at     DATE NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE requirements (
    requirement_id       SERIAL PRIMARY KEY,
    project_id           INTEGER NOT NULL UNIQUE REFERENCES projects(project_id),
    workload             VARCHAR(20) NOT NULL,
    vcpu                 INTEGER NOT NULL CHECK (vcpu > 0),
    ram_gb               INTEGER NOT NULL CHECK (ram_gb > 0),
    storage_tb           NUMERIC(6,2) NOT NULL CHECK (storage_tb > 0),
    nodes                SMALLINT NOT NULL DEFAULT 1,
    high_availability    BOOLEAN NOT NULL DEFAULT FALSE,
    import_substitution  BOOLEAN NOT NULL DEFAULT FALSE,
    budget_rub           NUMERIC(12,2),
    rack_power_limit_w   NUMERIC(8,1)
);

CREATE TABLE hw_configs (
    config_id      SERIAL PRIMARY KEY,
    config_code    VARCHAR(20) NOT NULL UNIQUE,
    title          VARCHAR(150) NOT NULL,
    cpu_cores      INTEGER NOT NULL,
    ram_gb         INTEGER NOT NULL,
    storage_tb     NUMERIC(6,2) NOT NULL,
    raid_level     VARCHAR(10) NOT NULL,
    psu_count      SMALLINT NOT NULL,
    psu_rated_w    NUMERIC(7,1) NOT NULL,
    psu_class      VARCHAR(12) NOT NULL,
    price_rub      NUMERIC(12,2) NOT NULL,
    in_registry    BOOLEAN NOT NULL
);

CREATE TABLE components (
    component_id   SERIAL PRIMARY KEY,
    component_type VARCHAR(20) NOT NULL,
    model_name     VARCHAR(120) NOT NULL,
    power_w        NUMERIC(7,1) NOT NULL CHECK (power_w >= 0)
);

-- Ассоциативная таблица связи M:N «конфигурация — компонент»
CREATE TABLE config_components (
    config_id      INTEGER REFERENCES hw_configs(config_id) ON DELETE CASCADE,
    component_id   INTEGER REFERENCES components(component_id),
    quantity       SMALLINT NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (config_id, component_id)
);

CREATE TABLE recommendations (
    recommendation_id SERIAL PRIMARY KEY,
    project_id     INTEGER NOT NULL REFERENCES projects(project_id),
    config_id      INTEGER NOT NULL REFERENCES hw_configs(config_id),
    rank_no        SMALLINT NOT NULL,
    score          NUMERIC(5,2) NOT NULL,
    useful_w       NUMERIC(8,1),
    grid_w         NUMERIC(8,1),
    explanation    TEXT,
    approved_by    INTEGER REFERENCES consultants(consultant_id),
    UNIQUE (project_id, rank_no)
);

CREATE TABLE commissioning_tasks (
    task_id        SERIAL PRIMARY KEY,
    project_id     INTEGER NOT NULL REFERENCES projects(project_id),
    task_text      VARCHAR(200) NOT NULL,
    status         VARCHAR(15) NOT NULL DEFAULT 'todo'
                   CHECK (status IN ('todo','in_progress','done')),
    due_date       DATE
);
