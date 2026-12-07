-- 1. Перечень проектов с заказчиком, консультантом и требованиями
SELECT p.project_code, c.client_name, k.full_name AS consultant, r.workload,
       r.vcpu, r.ram_gb, r.nodes, r.import_substitution AS import_subst
FROM projects p
JOIN clients c      ON c.client_id = p.client_id
JOIN consultants k  ON k.consultant_id = p.consultant_id
JOIN requirements r ON r.project_id = p.project_id
ORDER BY p.project_code;

-- 2. Полезная мощность конфигураций по составу компонентов (связь M:N)
SELECT h.config_code, SUM(cc.quantity * cm.power_w) AS nameplate_w,
       ROUND(SUM(cc.quantity * cm.power_w) * 0.7, 1) AS useful_w_k07
FROM hw_configs h
JOIN config_components cc ON cc.config_id = h.config_id
JOIN components cm        ON cm.component_id = cc.component_id
GROUP BY h.config_code ORDER BY h.config_code;

-- 3. Утверждение рекомендации консультантом и перевод проекта на стадию подготовки
UPDATE recommendations SET approved_by = 1
WHERE project_id = 1 AND rank_no = 1
RETURNING project_id, rank_no, config_id, score, approved_by;
UPDATE projects SET stage = 'commissioning' WHERE project_code = 'PRJ-2026-014'
RETURNING project_code, stage;

-- 4. Сводка задач подготовки к эксплуатации по проектам
SELECT p.project_code, COUNT(t.task_id) AS tasks,
       COUNT(*) FILTER (WHERE t.status = 'done') AS done
FROM projects p LEFT JOIN commissioning_tasks t ON t.project_id = p.project_id
GROUP BY p.project_code ORDER BY p.project_code;
