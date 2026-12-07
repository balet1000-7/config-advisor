"""Ядро СППР «ConfigAdvisor»: подбор конфигурации компьютерной системы.

Вариант 22 (ОКВЭД 62.02). Модуль выполняет:
  1) проверку жёстких ограничений требований заказчика к конфигурации;
  2) энергетический расчёт: полезная и потребляемая мощность с учётом КПД;
  3) многокритериальное ранжирование допустимых вариантов (взвешенная сумма);
  4) формирование объяснимой рекомендации и чек-листа подготовки к эксплуатации.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple

# КПД блоков питания по программе 80 PLUS, категория 230V Internal Redundant
# (точки: доля нагрузки -> КПД). Между точками — линейная интерполяция.
PSU_EFFICIENCY: Dict[str, List[Tuple[float, float]]] = {
    "Gold":     [(0.10, 0.80), (0.20, 0.88), (0.50, 0.92), (1.00, 0.88)],
    "Platinum": [(0.10, 0.84), (0.20, 0.90), (0.50, 0.94), (1.00, 0.91)],
    "Titanium": [(0.10, 0.90), (0.20, 0.94), (0.50, 0.96), (1.00, 0.91)],
}

# Весовые коэффициенты критериев по профилю нагрузки (сумма = 1).
WEIGHTS: Dict[str, Dict[str, float]] = {
    "database": {"cost": 0.25, "perf": 0.30, "reliab": 0.25, "energy": 0.20},
    "web":      {"cost": 0.35, "perf": 0.25, "reliab": 0.15, "energy": 0.25},
    "vdi":      {"cost": 0.25, "perf": 0.35, "reliab": 0.15, "energy": 0.25},
    "file":     {"cost": 0.35, "perf": 0.15, "reliab": 0.30, "energy": 0.20},
}
CLOSE_GAP = 2.0          # разница баллов, при которой альтернативы считаются близкими
CRITERIA_NAMES = {"cost": "стоимость", "perf": "запас ресурсов",
                  "reliab": "надёжность", "energy": "энергопотребление"}

HEADROOM = 0.20          # запас ресурсов на рост нагрузки, доля
UPS_EFFICIENCY = 0.95    # КПД онлайн-ИБП в режиме двойного преобразования
HOURS_PER_YEAR = 8760


@dataclass
class Requirement:
    project_code: str
    workload: str                 # database | web | vdi | file
    vcpu: int                     # требуемое число ядер на кластер
    ram_gb: int
    storage_tb: float             # полезный объём хранения
    nodes: int = 1                # число серверов в решении
    high_availability: bool = False
    import_substitution: bool = False
    budget_rub: float = 0.0       # 0 — без ограничения
    rack_power_limit_w: float = 0.0  # 0 — без ограничения
    load_factor: float = 0.7      # средняя загрузка оборудования

    def validate(self) -> None:
        if self.workload not in WEIGHTS:
            raise ValueError(f"workload: неизвестный профиль '{self.workload}'")
        for name in ("vcpu", "ram_gb", "storage_tb", "nodes"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name}: значение должно быть положительным")
        if not 0 < self.load_factor <= 1:
            raise ValueError("load_factor: допустимый диапазон (0; 1]")


@dataclass
class HardwareConfig:
    code: str
    title: str
    cpu_cores: int
    ram_gb: int
    storage_tb: float
    raid: str
    psu_count: int
    psu_rated_w: float
    psu_class: str
    price_rub: float
    in_registry: bool
    components_w: Dict[str, float] = field(default_factory=dict)


@dataclass
class PowerBalance:
    useful_w: float          # полезная мощность на стороне постоянного тока
    psu_load: float          # доля нагрузки одного блока питания
    psu_eff: float           # КПД блока питания в рабочей точке
    consumed_w: float        # потребляемая мощность сервера из сети
    grid_w: float            # потребление с учётом КПД ИБП
    losses_w: float          # потери (тепловыделение) в БП и ИБП
    total_eff: float         # общий КПД цепочки ИБП -> БП
    energy_kwh_year: float   # годовое потребление решения


@dataclass
class Recommendation:
    rank: int
    config_code: str
    score: float
    contributions: Dict[str, float]
    power: PowerBalance
    total_price_rub: float
    text: str


def psu_efficiency(psu_class: str, load: float) -> float:
    """КПД блока питания при заданной доле нагрузки (интерполяция 80 PLUS)."""
    if psu_class not in PSU_EFFICIENCY:
        raise ValueError(f"psu_class: неизвестный класс '{psu_class}'")
    points = PSU_EFFICIENCY[psu_class]
    load = min(max(load, points[0][0]), points[-1][0])
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        if x1 <= load <= x2:
            return round(y1 + (y2 - y1) * (load - x1) / (x2 - x1), 4)
    return points[-1][1]


def power_balance(cfg: HardwareConfig, req: Requirement) -> PowerBalance:
    """Полезная и потребляемая мощность решения с учётом КПД БП и ИБП."""
    useful = sum(cfg.components_w.values()) * req.load_factor
    active_psu = cfg.psu_count            # в схеме 1+1 оба БП делят нагрузку
    psu_load = useful / (cfg.psu_rated_w * active_psu)
    eff = psu_efficiency(cfg.psu_class, psu_load)
    consumed = useful / eff
    grid = consumed / UPS_EFFICIENCY
    energy = grid * req.nodes * HOURS_PER_YEAR / 1000
    return PowerBalance(
        useful_w=round(useful, 1), psu_load=round(psu_load, 3), psu_eff=eff,
        consumed_w=round(consumed, 1), grid_w=round(grid, 1),
        losses_w=round(grid - useful, 1), total_eff=round(useful / grid, 4),
        energy_kwh_year=round(energy, 0))


def check_constraints(cfg: HardwareConfig, req: Requirement) -> List[str]:
    """Возвращает список нарушенных ограничений (пустой — вариант допустим)."""
    reasons: List[str] = []
    k = 1 + HEADROOM
    if cfg.cpu_cores * req.nodes < req.vcpu * k:
        reasons.append("недостаточно процессорных ядер с учётом запаса 20 %")
    if cfg.ram_gb * req.nodes < req.ram_gb * k:
        reasons.append("недостаточно оперативной памяти с учётом запаса 20 %")
    # в отказоустойчивом решении каждый узел хранит полную реплику данных
    storage = cfg.storage_tb if req.high_availability else cfg.storage_tb * req.nodes
    if storage < req.storage_tb * k:
        reasons.append("недостаточно полезного объёма хранения с учётом запаса 20 %")
    if req.high_availability and (cfg.psu_count < 2 or cfg.raid == "RAID0"):
        reasons.append("нет резервирования БП 1+1 или отказоустойчивого RAID")
    if req.import_substitution and not cfg.in_registry:
        reasons.append("оборудование отсутствует в реестре российской продукции")
    if req.budget_rub and cfg.price_rub * req.nodes > req.budget_rub:
        reasons.append("превышен бюджет проекта")
    if req.rack_power_limit_w:
        grid = power_balance(cfg, req).grid_w * req.nodes
        if grid > req.rack_power_limit_w:
            reasons.append("превышен лимит мощности стойки")
    return reasons


def _normalize(values: Dict[str, float], higher_is_better: bool) -> Dict[str, float]:
    """Линейная нормализация метода SAW: v/max для выгоды, min/v для затрат."""
    if higher_is_better:
        top = max(values.values())
        return {key: v / top for key, v in values.items()}
    low = min(values.values())
    return {key: low / v for key, v in values.items()}


def _reliability(cfg: HardwareConfig) -> float:
    raid_score = {"RAID0": 0.0, "RAID1": 0.6, "RAID5": 0.6,
                  "RAID6": 0.8, "RAID10": 1.0}.get(cfg.raid, 0.3)
    return 0.5 * min(cfg.psu_count, 2) / 2 + 0.5 * raid_score


def recommend(req: Requirement, catalog: List[HardwareConfig]
              ) -> Tuple[List[Recommendation], Dict[str, List[str]]]:
    """Ранжирует допустимые конфигурации и возвращает отклонённые с причинами."""
    req.validate()
    feasible: List[HardwareConfig] = []
    rejected: Dict[str, List[str]] = {}
    for cfg in catalog:
        reasons = check_constraints(cfg, req)
        if reasons:
            rejected[cfg.code] = reasons
        else:
            feasible.append(cfg)
    if not feasible:
        return [], rejected

    power = {c.code: power_balance(c, req) for c in feasible}
    perf = {c.code: min(c.cpu_cores * req.nodes / req.vcpu,
                        c.ram_gb * req.nodes / req.ram_gb) for c in feasible}
    norm = {
        "cost": _normalize({c.code: c.price_rub for c in feasible}, False),
        "perf": _normalize(perf, True),
        "reliab": _normalize({c.code: _reliability(c) for c in feasible}, True),
        "energy": _normalize({k: p.grid_w for k, p in power.items()}, False),
    }
    weights = WEIGHTS[req.workload]
    scored = []
    for cfg in feasible:
        contrib = {crit: round(100 * w * norm[crit][cfg.code], 2)
                   for crit, w in weights.items()}
        scored.append((round(sum(contrib.values()), 2), cfg, contrib))
    scored.sort(key=lambda item: (-item[0], item[1].price_rub))

    result = []
    for rank, (score, cfg, contrib) in enumerate(scored, start=1):
        p = power[cfg.code]
        main = max(contrib, key=contrib.get)
        text = (f"{rank}. {cfg.title}: {score} балла; решающий критерий — "
                f"{CRITERIA_NAMES[main]}. Полезная мощность {p.useful_w} Вт, "
                f"потребление из сети {p.grid_w} Вт на сервер "
                f"(КПД цепочки {p.total_eff:.1%}).")
        result.append(Recommendation(rank, cfg.code, score, contrib, p,
                                     cfg.price_rub * req.nodes, text))
    if len(result) > 1 and result[0].score - result[1].score < CLOSE_GAP:
        result[0].text += (f" Альтернатива {result[1].config_code} отстаёт менее чем "
                           f"на {CLOSE_GAP:g} балла: окончательный выбор согласуется "
                           f"консультантом с заказчиком.")
    return result, rejected


def commissioning_checklist(req: Requirement, cfg: HardwareConfig,
                            p: PowerBalance) -> List[str]:
    """Чек-лист подготовки выбранной системы к эксплуатации."""
    items = ["Обновить микропрограммы BMC, BIOS и контроллера RAID",
             f"Инициализировать массив {cfg.raid} и проверить состояние дисков",
             "Провести нагрузочный прогон (burn-in) не менее 24 ч",
             f"Подобрать ИБП не менее {round(p.grid_w * req.nodes / 0.7, -1):.0f} Вт "
             f"(загрузка ИБП не выше 70 %)",
             "Настроить мониторинг температуры, БП и SMART в системе мониторинга",
             "Настроить резервное копирование конфигураций и данных"]
    if req.import_substitution:
        items.append("Установить ОС из реестра российского ПО (Astra Linux, РЕД ОС, ALT)")
    if req.high_availability:
        items.append("Проверить переключение при отключении одного БП и одного узла")
    return items
