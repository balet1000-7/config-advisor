# ConfigAdvisor — СППР выбора конфигурации компьютерной системы

Учебная практика, вариант 22 (ОКВЭД 62.02), профиль ИСППР 09.03.04.

Компонент проверяет требования заказчика, рассчитывает полезную и потребляемую
мощность конфигураций с учётом КПД блоков питания и ИБП, ранжирует допустимые
варианты взвешенной суммой критериев и формирует чек-лист подготовки к эксплуатации.

## Запуск

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e . pytest
pytest -v                                         # модульные тесты
python3 -m config_advisor.cli --input data/sample_case.json
python3 -m config_advisor.cli --serve --port 8080 # HTTP: /health, /api/recommendations
```

## Структура

- `src/config_advisor/` — ядро (engine.py), загрузка данных, CLI и HTTP-сервис
- `tests/` — модульные тесты pytest
- `sql/` — схема БД PostgreSQL, учебные данные, запросы, администрирование
- `Dockerfile`, `docker-compose.yml`, `deploy/` — контейнеризация, nginx, Ansible
- `docs/diagrams/` — диаграммы BPMN, ER, DFD, архитектуры
