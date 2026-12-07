"""Загрузка требований заказчика и каталога конфигураций из JSON."""
from __future__ import annotations

import json
from pathlib import Path
from typing import List, Tuple

from .engine import HardwareConfig, Requirement


def load_case(path: str | Path) -> Tuple[Requirement, List[HardwareConfig]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return parse_case(data)


def parse_case(data: dict) -> Tuple[Requirement, List[HardwareConfig]]:
    req = Requirement(**data["requirement"])
    catalog = [HardwareConfig(**item) for item in data["catalog"]]
    return req, catalog
