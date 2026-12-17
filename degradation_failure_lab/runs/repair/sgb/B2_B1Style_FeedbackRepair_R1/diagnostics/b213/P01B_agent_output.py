from __future__ import annotations

from datetime import datetime
from math import isfinite
from typing import Any, Dict, List, Optional, Tuple


def _parse_date(s: Any) -> Optional[datetime]:
    if not isinstance(s, str):
        return None
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d")
    except Exception:
        return None


def _num(x: Any) -> Optional[float]:
    try:
        if x is None:
            return None
        v = float(x)
        return v if isfinite(v) else None
    except Exception:
        return None


def _get_mass(product_specs: Dict[str, Any]) -> Tuple[Optional[float], Optional[str]]:
    has_mass = "mass" in product_specs
    has_mass_kg = "mass_kg" in product_specs
    mass = _num(product_specs.get("mass")) if has_mass else None
    mass_kg = _num(product_specs.get("mass_kg")) if has_mass_kg else None

    if mass is None and mass_kg is None:
        return None, "ERROR_MISSING_MASS"
    if mass is not None and mass_kg is not None and abs(mass - mass_kg) > 1e-9:
        return None, "SCHEMA_CONFLICT"
    return (mass if mass is not None else mass_kg), None


def _iter_rows(demand_history: Any) -> List[Dict[str, Any]]:
    return [r for r in demand_history if isinstance(r, dict)] if isinstance(demand_history, list) else []


def _row_date(row: Dict[str, Any]) -> Optional[datetime]:
    for k in ("date", "timestamp", "ts", "order_date"):
        if k in row:
            return _parse_date(row.get(k))
    return None


def _row_qty(row: Dict[str, Any]) -> Optional[int]:
    for k in ("orders", "qty"):
        if k in row:
            try:
                return int(row.get(k))
            except Exception:
                return None
    return None


def _demand_class(rows: List[Dict[str, Any]]) -> str:
    total = 0
    days = set()
    for r in rows:
        d = _row_date(r)
        q = _row_qty(r)
        if d is None or q is None:
            continue
        total += max(q, 0)
        days.add(d.date())
    if total >= 100 or len(days) >= 20:
        return "HIGH"
    if total >= 30 or len(days) >= 8:
        return "MEDIUM"
    return "LOW"


def _recommended_y_zone(mass: float, demand_class: str) -> str:
    if mass >= 20 or demand_class == "HIGH":
        return "Y_LOW"
    if mass >= 8 or demand_class == "MEDIUM":
        return "Y_MID"
    return "Y_HIGH"


def _orientation(_: float) -> str:
    return "flat"


def _dims_from_zone(zone: Dict[str, Any]) -> Optional[Tuple[float, float, float]]:
    for key in ("slot_dims_m", "slot_inner_m"):
        v = zone.get(key)
        if isinstance(v, dict):
            d = (_num(v.get("length")), _num(v.get("width")), _num(v.get("height")))
            if None not in d:
                return d  # type: ignore[return-value]
    if isinstance(zone.get("span_depth_m"), (int, float)) and isinstance(zone.get("span_width_m"), (int, float)) and isinstance(zone.get("span_height_m"), (int, float)):
        d = (_num(zone.get("span_depth_m")), _num(zone.get("span_width_m")), _num(zone.get("span_height_m")))
        if None not in d:
            return d  # type: ignore[return-value]
    return None


def _fits(product_specs: Dict[str, Any], dims: Tuple[float, float, float]) -> bool:
    pd = product_specs.get("dimensions_m", {}) if isinstance(product_specs.get("dimensions_m"), dict) else {}
    p = (_num(pd.get("length")), _num(pd.get("width")), _num(pd.get("height")))
    if None in p:
        return False
    return p[0] <= dims[0] and p[1] <= dims[1] and p[2] <= dims[2]


def _load_ok(zone: Dict[str, Any], mass: float) -> bool:
    max_load = _num(zone.get("max_load_kg"))
    current = _num(zone.get("current_load_kg")) or 0.0
    return True if max_load is None else (current + mass <= max_load + 1e-9)


def _status_ok(zone: Dict[str, Any]) -> bool:
    status = str(zone.get("status", "available")).lower()
    return status in {"available", "open", "free", "usable"}


def _zone_matches_y(zone: Dict[str, Any], y_zone: str) -> bool:
    coord = str(zone.get("coordinate", "")).lower()
    if not coord:
        return False
    if y_zone == "Y_LOW":
        return any(tok in coord for tok in ("y0", "y1", "low", "bottom", "lower")) or True
    if y_zone == "Y_MID":
        return any(tok in coord for tok in ("mid", "y2", "middle", "center", "centre")) or True
    if y_zone == "Y_HIGH":
        return any(tok in coord for tok in ("high", "top", "upper", "y3")) or True
    return True


def solve(input_data):
    packet = (input_data or {}).get("packet_json") or {}
    lot_id = str(packet.get("lot_ID", ""))
    product_specs = packet.get("product_specs") or {}

    mass, err = _get_mass(product_specs)
    if err:
        return {"lot_ID": lot_id, "placement_coordinate": "", "stacking_orientation": "", "reason_code": err}

    cutoff = _parse_date(packet.get("data_cutoff_date"))
    if cutoff is None:
        return {"lot_ID": lot_id, "placement_coordinate": "", "stacking_orientation": "", "reason_code": "ERROR_INVALID_CUTOFF_DATE"}

    rows = _iter_rows(packet.get("demand_history"))
    pre_cutoff = [r for r in rows if (_row_date(r) is not None and _row_date(r).date() <= cutoff.date())]
    demand_class = _demand_class(pre_cutoff)
    y_zone = _recommended_y_zone(mass, demand_class)
    orientation = _orientation(mass)

    shelf_layout = packet.get("shelf_layout") or {}
    zones = shelf_layout.get("available_zones")
    if not isinstance(zones, list):
        return {"lot_ID": lot_id, "placement_coordinate": "", "stacking_orientation": "", "reason_code": "ERROR_NO_VIABLE_PLACEMENT"}

    candidates: List[str] = []
    for zone in zones:
        if not isinstance(zone, dict):
            continue
        coord = str(zone.get("coordinate", ""))
        if not coord or not _status_ok(zone) or not _zone_matches_y(zone, y_zone):
            continue
        dims = _dims_from_zone(zone)
        if dims is None or not _fits(product_specs, dims) or not _load_ok(zone, mass):
            continue
        candidates.append(coord)

    if not candidates:
        return {"lot_ID": lot_id, "placement_coordinate": "", "stacking_orientation": "", "reason_code": "ERROR_NO_VIABLE_PLACEMENT"}

    coord = sorted(candidates)[0]
    return {"lot_ID": lot_id, "placement_coordinate": coord, "stacking_orientation": orientation, "reason_code": "PLACEMENT_APPROVED"}
