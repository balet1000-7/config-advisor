-- Обезличенные учебные данные
INSERT INTO consultants (full_name, role) VALUES
 ('Консультант-архитектор К1', 'архитектор решений'),
 ('Консультант-аналитик К2',  'системный аналитик'),
 ('Инженер внедрения И1',     'инженер внедрения');

INSERT INTO clients (client_name, industry, is_kii_subject) VALUES
 ('Заказчик 001 (логистика)', 'транспорт и логистика', TRUE),
 ('Заказчик 002 (медцентр)',  'здравоохранение',       TRUE),
 ('Заказчик 003 (торговля)',  'розничная торговля',    FALSE);

INSERT INTO projects (project_code, client_id, consultant_id, stage, created_at) VALUES
 ('PRJ-2026-014', 1, 1, 'approval',      '2026-10-12'),
 ('PRJ-2026-015', 2, 2, 'design',        '2026-10-20'),
 ('PRJ-2026-016', 3, 1, 'commissioning', '2026-09-28');

INSERT INTO requirements (project_id, workload, vcpu, ram_gb, storage_tb, nodes,
  high_availability, import_substitution, budget_rub, rack_power_limit_w) VALUES
 (1, 'database', 48, 384, 8.0, 2, TRUE,  TRUE,  7000000, 2000),
 (2, 'vdi',      96, 768, 6.0, 3, TRUE,  TRUE,  12000000, 3500),
 (3, 'web',      24, 128, 2.0, 2, FALSE, FALSE, 3000000, NULL);

INSERT INTO hw_configs (config_code, title, cpu_cores, ram_gb, storage_tb, raid_level,
  psu_count, psu_rated_w, psu_class, price_rub, in_registry) VALUES
 ('SRV-A', 'Сервер 2U, 2x16 ядер, 512 ГБ',   32,  512,  9.6, 'RAID10', 2,  800, 'Platinum', 2900000, TRUE),
 ('SRV-B', 'Сервер 2U, 2x24 ядра, 768 ГБ',   48,  768, 12.0, 'RAID6',  2, 1200, 'Titanium', 3400000, TRUE),
 ('SRV-C', 'Сервер 1U, 1x32 ядра, 384 ГБ',   32,  384,  7.2, 'RAID5',  2,  800, 'Gold',     1900000, TRUE),
 ('SRV-D', 'Сервер 2U зарубежный, 2x28 ядер', 56, 1024, 15.0, 'RAID10', 2, 1100, 'Platinum', 3100000, FALSE),
 ('SRV-E', 'Сервер начального уровня, 1x16',  16,  256,  4.0, 'RAID1',  1,  550, 'Gold',      950000, TRUE);

INSERT INTO components (component_type, model_name, power_w) VALUES
 ('cpu',  'Процессор 16 ядер', 205), ('cpu', 'Процессор 24 ядра', 250),
 ('ram',  'Модуль DDR5 32 ГБ', 5),   ('disk', 'SSD SAS 1,92 ТБ', 9),
 ('disk', 'SSD SAS 3,84 ТБ', 8),     ('board', 'Плата и вентиляторы 2U', 90),
 ('nic',  'Сетевой адаптер 2x25 GbE', 25),
 ('board', 'Плата и вентиляторы 2U, усиленное охлаждение', 110);

INSERT INTO config_components (config_id, component_id, quantity) VALUES
 (1, 1, 2), (1, 3, 16), (1, 4, 8), (1, 6, 1), (1, 7, 1),
 (2, 2, 2), (2, 3, 24), (2, 5, 12), (2, 8, 1), (2, 7, 1);

INSERT INTO recommendations (project_id, config_id, rank_no, score, useful_w, grid_w, explanation) VALUES
 (1, 2, 1, 90.26, 595.7, 664.8, 'Решающий критерий — запас ресурсов; альтернатива SRV-A близка'),
 (1, 1, 2, 90.00, 473.9, 546.5, 'Решающий критерий — стоимость');

INSERT INTO commissioning_tasks (project_id, task_text, status, due_date) VALUES
 (1, 'Обновить микропрограммы BMC, BIOS и контроллера RAID', 'todo', '2026-12-15'),
 (1, 'Провести нагрузочный прогон (burn-in) не менее 24 ч',   'todo', '2026-12-17'),
 (3, 'Настроить мониторинг температуры, БП и SMART',          'done', '2026-11-20');
