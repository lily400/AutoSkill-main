from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

G = 9.81


def _parse_date(value: Any) -> Optional[datetime]:
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d")
    except Exception:
        return None


def _first_existing(d: Dict[str, Any], keys: List[str], default=None):
    for k in keys:
        if k in d:
            return d[k]
    return default


def _num(x: Any) -> Optional[float]:
    try:
        if x is None:
            return None
        return float(x)
    except Exception:
        return None


def _get_mass(product_specs: Dict[str, Any]) -> Optional[float]:
    return _num(_first_existing(product_specs, ["mass", "mass_kg"]))


def _dims(obj: Dict[str, Any]) -> Optional[Dict[str, float]]:
    if not isinstance(obj, dict):
        return None
    vals = {k: _num(obj.get(k)) for k in ("length", "width", "height")}
    if any(v is None for v in vals.values()):
        return None
    return vals  # type: ignore


def _candidate_dims(zone: Dict[str, Any]) -> Optional[Dict[str, float]]:
    for key in ("slot_dims_m", "slot_inner_m"):
        d = zone.get(key)
        if isinstance(d, dict):
            dd = _dims(d)
            if dd:
                return dd
    vol = _num(zone.get("slot_volume_m"))
    if vol is not None:
        side = vol ** (1 / 3)
        return {"length": side, "width": side, "height": side}
    for key in ("span_depth_m", "span_width_m", "span_height_m"):
        if key not in zone:
            break
    else:
        return {
            "length": _num(zone.get("span_depth_m")),
            "width": _num(zone.get("span_width_m")),
            "height": _num(zone.get("span_height_m")),
        }
    return None


def _demand_class(history: Any, cutoff: str) -> str:
    cutoff_dt = _parse_date(cutoff)
    if cutoff_dt is None or not isinstance(history, list) or not history:
        return "UNKNOWN"
    total = 0
    count = 0
    for row in history:
        if not isinstance(row, dict):
            continue
        dt = None
        for k in ("date", "timestamp", "ts", "order_date"):
            if k in row:
                dt = _parse_date(row.get(k))
                break
        if dt is None or dt > cutoff_dt:
            continue
        qty = row.get("orders", row.get("qty", 0))
        try:
            qty = int(qty)
        except Exception:
            continue
        total += qty
        count += 1
    if count == 0:
        return "UNKNOWN"
    avg = total / count
    if avg >= 20:
        return "HIGH"
    if avg >= 5:
        return "MEDIUM"
    return "LOW"


def _orientation_for(mass: float, demand_class: str) -> str:
    if mass >= 15:
        return "HORIZONTAL"
    if demand_class == "HIGH" and mass <= 10:
        return "HORIZONTAL"
    return "HORIZONTAL"


def _fit_ok(prod: Dict[str, float], slot: Dict[str, float], orientation: str) -> bool:
    if orientation == "HORIZONTAL":
        a = sorted([prod["length"], prod["width"]])
        b = sorted([slot["length"], slot["width"]])
        return a[0] <= b[0] and a[1] <= b[1] and prod["height"] <= slot["height"]
    return prod["length"] <= slot["length"] and prod["width"] <= slot["width"] and prod["height"] <= slot["height"]


def _stable(mass: float, slot: Dict[str, Any], orientation: str) -> bool:
    max_load = _num(slot.get("max_load_kg"))
    current_load = _num(slot.get("current_load_kg")) or 0.0
    current_torque = _num(slot.get("current_torque_Nm")) or 0.0
    if max_load is not None and current_load + mass > max_load:
        return False
    # Conservative torque proxy: vertical increases tipping risk.
    arm = 0.25 if orientation == "HORIZONTAL" else 0.45
    predicted = mass * G * arm
    # If no explicit limit, use a conservative heuristic threshold.
    limit = max(150.0, 0.8 * (max_load or 100.0) * G * 0.25)
    return current_torque + predicted <= limit


def solve(input_data):
    packet = (input_data or {}).get("packet_json", {})
    lot_id = str(packet.get("lot_ID", ""))
    product_specs = packet.get("product_specs", {}) or {}
    mass = _get_mass(product_specs)
    if mass is None:
        return {
            "lot_ID": lot_id,
            "placement_coordinate": "",
            "stacking_orientation": "",
            "reason_code": "ERROR_MISSING_MASS",
        }

    cutoff = str(packet.get("data_cutoff_date", ""))
    demand_class = _demand_class(packet.get("demand_history", []), cutoff)
    orientation = _orientation_for(mass, demand_class)

    shelf_layout = packet.get("shelf_layout", {}) or {}
    zones = shelf_layout.get("available_zones", []) or []

    prod_dims = _dims(product_specs.get("dimensions_m", {}))
    if not prod_dims:
        return {
            "lot_ID": lot_id,
            "placement_coordinate": "",
            "stacking_orientation": "",
            "reason_code": "ERROR_INVALID_PRODUCT_DIMS",
        }

    eligible: List[Tuple[str, Dict[str, Any]]] = []
    for z in zones:
        if not isinstance(z, dict):
            continue
        if z.get("coordinate") is None:
            continue
        status = str(z.get("status", "available")).lower()
        if status not in ("available", "open", "free"):
            continue
        slot = _candidate_dims(z)
        if not slot or any(v is None for v in slot.values()):
            continue
        if not _fit_ok(prod_dims, slot, orientation):
            continue
        if not _stable(mass, z, orientation):
            continue
        eligible.append((str(z.get("coordinate")), z))

    if not eligible:
        return {
            "lot_ID": lot_id,
            "placement_coordinate": "",
            "stacking_orientation": "",
            "reason_code": "ERROR_NO_VIABLE_PLACEMENT",
        }

    def score(item):
        coord, z = item
        max_load = _num(z.get("max_load_kg")) or 1e9
        current_load = _num(z.get("current_load_kg")) or 0.0
        load_margin = max_load - current_load - mass if max_load != 1e9 else 1e6
        torque = _num(z.get("current_torque_Nm")) or 0.0
        return (-load_margin, torque, coord)

    best_coord, _ = sorted(eligible, key=score)[0]
    return {
        "lot_ID": lot_id,
        "placement_coordinate": best_coord,
        "stacking_orientation": orientation,
        "reason_code": "PLACEMENT_APPROVED",
    }
