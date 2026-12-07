"""Модульные тесты ядра СППР «ConfigAdvisor» (pytest)."""
from copy import deepcopy
from pathlib import Path

import pytest

from config_advisor.catalog import load_case
from config_advisor.engine import (Requirement, commissioning_checklist,
                                   power_balance, psu_efficiency, recommend)

CASE = Path(__file__).resolve().parents[1] / "data" / "sample_case.json"


@pytest.fixture
def case():
    return load_case(CASE)


def test_tc01_psu_efficiency_interpolation():
    """TC-01: КПД БП Titanium в точке 80 PLUS и между точками."""
    assert psu_efficiency("Titanium", 0.50) == pytest.approx(0.96)
    assert psu_efficiency("Titanium", 0.35) == pytest.approx(0.95)
    assert psu_efficiency("Platinum", 0.05) == pytest.approx(0.84)  # ниже 10 %


def test_tc02_power_balance_srv_b(case):
    """TC-02: полезная и потребляемая мощность сервера SRV-B."""
    req, catalog = case
    cfg = next(c for c in catalog if c.code == "SRV-B")
    p = power_balance(cfg, req)
    assert p.useful_w == pytest.approx(595.7)
    assert p.consumed_w == pytest.approx(631.6, abs=0.1)
    assert p.grid_w == pytest.approx(664.8, abs=0.1)
    assert p.consumed_w > p.useful_w and 0 < p.total_eff < 1


def test_tc03_constraints_reject_with_reasons(case):
    """TC-03: отклонение по реестру, объёму хранения и резервированию."""
    req, catalog = case
    _, rejected = recommend(req, catalog)
    assert set(rejected) == {"SRV-C", "SRV-D", "SRV-E"}
    assert any("реестре" in r for r in rejected["SRV-D"])
    assert any("резервирования" in r for r in rejected["SRV-E"])


def test_tc04_ranking_and_close_alternative(case):
    """TC-04: ранжирование и пометка близкой альтернативы для консультанта."""
    req, catalog = case
    recs, _ = recommend(req, catalog)
    assert [r.config_code for r in recs] == ["SRV-B", "SRV-A"]
    assert recs[0].score >= recs[1].score
    assert sum(recs[0].contributions.values()) == pytest.approx(recs[0].score)
    assert "согласуется консультантом" in recs[0].text


def test_tc05_profile_changes_decision(case):
    """TC-05: для веб-профиля при тех же данных лидирует более дешёвый SRV-A."""
    req, catalog = case
    web = deepcopy(req)
    web.workload = "web"
    recs, _ = recommend(web, catalog)
    assert recs[0].config_code == "SRV-A"


def test_tc06_rack_power_limit(case):
    """TC-06: лимит мощности стойки 1200 Вт исключает SRV-B (2 x 664,8 Вт)."""
    req, catalog = case
    req.rack_power_limit_w = 1200
    recs, rejected = recommend(req, catalog)
    assert "превышен лимит мощности стойки" in rejected["SRV-B"]
    assert [r.config_code for r in recs] == ["SRV-A"]


def test_tc07_invalid_requirement(case):
    """TC-07: некорректные входные данные вызывают ValueError."""
    _, catalog = case
    bad = Requirement("PRJ-X", "mainframe", vcpu=8, ram_gb=16, storage_tb=1)
    with pytest.raises(ValueError, match="workload"):
        recommend(bad, catalog)
    bad = Requirement("PRJ-X", "web", vcpu=0, ram_gb=16, storage_tb=1)
    with pytest.raises(ValueError, match="vcpu"):
        recommend(bad, catalog)


def test_tc08_checklist(case):
    """TC-08: чек-лист содержит пункты импортозамещения и отказоустойчивости."""
    req, catalog = case
    recs, _ = recommend(req, catalog)
    cfg = next(c for c in catalog if c.code == recs[0].config_code)
    items = commissioning_checklist(req, cfg, recs[0].power)
    assert any("реестра российского ПО" in i for i in items)
    assert any("одного БП" in i for i in items)
