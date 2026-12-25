"""KZE Scalable Railway Gate Prediction Engine (3-Equation Model).

Legacy logic backup: app/src/main/python/main_legacy_backup_v3.py
Architecture doc:    ARCHITECTURE_SCALABLE_GATES.md

Every manned railway gate is defined by a config record anchored to an official
Indian Railways station code, both adjacent stations (for junction safety), and
a signed distance offset `x` (km) from the anchor station:

Equation 1 — Signed Position:
    gate_pos         = anchor_km + (sign * x)
    train_km         = cur_stn_km + km_ahead
    distance_to_gate = gate_pos - train_km

Equation 2 — Live / Non-Stop Distance Decision:
    CLOSED  <=>  -effective_clear_km < distance_to_gate <= close_km
    OPEN    <=>  otherwise

Equation 3 — ETA / Stale Time-Window Decision (mod 1440):
    travel_min   = (x / v_kmph) * 60
    r_adjusted   = r - s
    time_to_gate = r_adjusted + (sign * travel_min) [+ halt_min if EXIT_SIDE]
    Time window  = [anchor_eta - travel_min - b_before, anchor_eta - travel_min + b_after]  (ENTRY_SIDE)
                   [anchor_eta - b_before,              anchor_etd + b_after]               (AT_STATION)
                   [anchor_etd + travel_min - b_before, anchor_etd + travel_min + b_after]  (EXIT_SIDE)

Multi-Train Aggregation:
    state(G) = CLOSED if any corridor train votes CLOSED for G, else OPEN.
"""

from datetime import datetime, timedelta
import glob
import json
import os
import re
import sys

try:
    import requests
except ImportError:  # Allows pure-logic unit tests without requests installed
    requests = None

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

try:
    from prettytable import PrettyTable
except ImportError:
    PrettyTable = None


UNKNOWN_TRAIN_TEXT = (
    "We dont have any info of this train, spot this train and identify gate status yourself."
)

GATE_CONFIGS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate_configs")
DEFAULT_DISTRICT_ID = "kasaragod"


class OutputCapture:
    def __init__(self, output_capture):
        self.output_capture = output_capture

    def write(self, message):
        self.output_capture(message)

    def flush(self):
        pass


def _log(tag, message):
    try:
        from java import jclass
        jclass("android.util.Log").d(str(tag), str(message))
    except Exception:
        pass


def list_available_districts(configs_dir=None):
    """Discover all valid district JSON files under gate_configs/<state>/<district>.json."""
    base_dir = configs_dir or GATE_CONFIGS_DIR
    districts = []
    if not os.path.isdir(base_dir):
        return districts
    for json_path in sorted(glob.glob(os.path.join(base_dir, "**", "*.json"), recursive=True)):
        try:
            with open(json_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict) or not isinstance(data.get("gates"), list):
                _log("GatesConfig", f"Skipping invalid config (missing gates list): {json_path}")
                continue
            district_id = str(data.get("district_id") or os.path.splitext(os.path.basename(json_path))[0]).strip().lower()
            districts.append(
                {
                    "district_id": district_id,
                    "district": data.get("district", district_id.title()),
                    "state": data.get("state", ""),
                    "path": json_path,
                    "gate_count": len(data["gates"]),
                }
            )
        except Exception as exc:
            _log("GatesConfig", f"Skipping unreadable config {json_path}: {exc}")
    return districts


def load_district_config(district_id=DEFAULT_DISTRICT_ID, configs_dir=None):
    """Load district config (corridors + gates) from gate_configs/."""
    target = str(district_id or DEFAULT_DISTRICT_ID).strip().lower()
    for entry in list_available_districts(configs_dir=configs_dir):
        if entry["district_id"] == target:
            with open(entry["path"], "r", encoding="utf-8") as fh:
                cfg = json.load(fh)
            cfg["gates"] = sorted(cfg.get("gates") or [], key=lambda g: g.get("order", 999))
            return cfg
    raise FileNotFoundError(f"District gate config not found for '{target}' in {configs_dir or GATE_CONFIGS_DIR}")


def load_gates_config(district_id=DEFAULT_DISTRICT_ID, configs_dir=None):
    """Return sorted gate list for the selected district."""
    return load_district_config(district_id=district_id, configs_dir=configs_dir)["gates"]


# ---------------------------------------------------------------------------
# Pure helper utilities (station matching, time math, distance extraction)
# ---------------------------------------------------------------------------

def normalize_station_name(name):
    return re.sub(r"[^A-Za-z0-9\s]", " ", str(name or "")).upper().strip()


def matches_station(station_name, station_code, target_code, target_pattern=None):
    if target_code and str(station_code or "").strip().upper() == str(target_code).strip().upper():
        return True
    cleaned = normalize_station_name(station_name)
    if not cleaned:
        return False
    if target_pattern:
        return bool(re.search(target_pattern, cleaned))
    return False


def parse_hhmm_to_min(hhmm):
    if hhmm is None:
        return None
    text = str(hhmm).strip()
    if not re.match(r"^\d{1,2}:\d{2}$", text):
        return None
    try:
        dt = datetime.strptime(text, "%H:%M")
        return dt.hour * 60 + dt.minute
    except ValueError:
        return None


def in_window_min(t_min, start_min, end_min):
    """Check if t_min lies inside [start_min, end_min] on a 24-hour clock."""
    t_mod = int(round(t_min)) % 1440
    s_mod = int(round(start_min)) % 1440
    e_mod = int(round(end_min)) % 1440
    if s_mod <= e_mod:
        return s_mod <= t_mod <= e_mod
    return t_mod >= s_mod or t_mod <= e_mod


def is_time_in_window(current_time, start_time, end_time):
    if start_time <= end_time:
        return start_time <= current_time <= end_time
    return current_time >= start_time or current_time <= end_time


def safe_float(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text or text.upper() == "N/A":
        return None
    try:
        return float(text)
    except ValueError:
        match = re.search(r"-?\d+(?:\.\d+)?", text)
        return float(match.group(0)) if match else None


def parse_status_age(raw_status):
    """Return (is_live, is_na, mins_ago, display_label)."""
    text = str(raw_status if raw_status is not None else "N/A").strip()
    lower = text.lower()
    if "as of few seconds ago" in lower:
        return True, False, 0, "As of few seconds ago"
    if not text or text.upper() == "N/A":
        return False, True, None, "N/A"
    digits = re.findall(r"\d+", text)
    if digits:
        mins = int(digits[0])
        return False, False, mins, f"{mins} mins ago"
    return False, False, None, text


def extract_km_ahead(data):
    """Extract km travelled past current_station_name from readable_message."""
    info_list = data.get("current_location_info") or []
    messages = [
        str(item.get("readable_message", ""))
        for item in info_list
        if isinstance(item, dict)
    ]
    joined = " ".join(messages)
    lower = joined.lower()
    match = re.search(r"\b(\d+(?:\.\d+)?)\s+kilometers?\s+ahead\s+of\b", lower)
    if match:
        return float(match.group(1)), joined
    return 0.0, joined


def build_route_timeline(data):
    """Flatten previous + current + upcoming stations (including non_stops)."""
    entries = []

    def add_entry(station_obj, is_stop, group_name):
        if not isinstance(station_obj, dict):
            return
        dist = safe_float(station_obj.get("distance_from_source"))
        entries.append(
            {
                "station_code": str(station_obj.get("station_code") or "").strip().upper(),
                "station_name": str(station_obj.get("station_name") or "").strip(),
                "distance_from_source": dist,
                "eta": station_obj.get("eta"),
                "etd": station_obj.get("etd"),
                "halt": safe_float(station_obj.get("halt")),
                "is_stop": is_stop,
                "group": group_name,
            }
        )

    for st in data.get("previous_stations") or []:
        add_entry(st, True, "previous")
        for ns in (st.get("non_stops") or []) if isinstance(st, dict) else []:
            add_entry(ns, False, "previous")

    cur_code = str(data.get("current_station_code") or "").strip().upper()
    cur_name = str(data.get("current_station_name") or "").strip()
    cur_dist = safe_float(data.get("distance_from_source"))
    if cur_code or cur_name:
        entries.append(
            {
                "station_code": cur_code,
                "station_name": cur_name,
                "distance_from_source": cur_dist,
                "eta": data.get("eta"),
                "etd": data.get("etd"),
                "halt": safe_float(data.get("halt")),
                "is_stop": True,
                "group": "current",
            }
        )

    for st in data.get("upcoming_stations") or []:
        # RailYatri lists non_stops before the upcoming stopping station they precede.
        for ns in (st.get("non_stops") or []) if isinstance(st, dict) else []:
            add_entry(ns, False, "upcoming")
        add_entry(st, True, "upcoming")

    return entries


def find_station_entry(entries, code, pattern):
    """Find best matching station entry, preferring upcoming/current over previous."""
    matches = [
        e for e in entries
        if matches_station(e["station_name"], e["station_code"], code, pattern)
    ]
    if not matches:
        return None
    for preferred in ("current", "upcoming", "previous"):
        for e in matches:
            if e["group"] == preferred:
                return e
    return matches[0]


def get_effective_speed_kmph(data):
    speed = safe_float(data.get("avg_speed"))
    if speed is not None and 15.0 <= speed <= 160.0:
        return speed
    train_name = str(data.get("train_name") or "").upper()
    if any(k in train_name for k in ("MEMU", "PASSENGER", "LOCAL", "DEMU")):
        return 35.0
    return 50.0


def parse_halt_minutes(anchor_entry):
    halt = anchor_entry.get("halt")
    if halt is not None and halt >= 0:
        return halt
    eta_m = parse_hhmm_to_min(anchor_entry.get("eta"))
    etd_m = parse_hhmm_to_min(anchor_entry.get("etd"))
    if eta_m is not None and etd_m is not None:
        return (etd_m - eta_m) % 1440
    return 2.0


def resolve_direction_label(entries, gate):
    """Human-readable travel direction inferred from anchor -> neighbor ordering."""
    anchor = find_station_entry(entries, gate["anchor_station_code"], gate.get("anchor_name_pattern"))
    prev_st = find_station_entry(entries, gate.get("prev_station_code"), gate.get("prev_name_pattern"))
    next_st = find_station_entry(entries, gate.get("next_station_code"), gate.get("next_name_pattern"))
    if not anchor or anchor["distance_from_source"] is None:
        return ""
    if next_st and next_st["distance_from_source"] is not None:
        if next_st["distance_from_source"] > anchor["distance_from_source"]:
            return f" (toward {next_st['station_name'].title()})"
        if prev_st and prev_st["station_name"]:
            return f" (toward {prev_st['station_name'].title()})"
    elif prev_st and prev_st["distance_from_source"] is not None:
        if prev_st["distance_from_source"] > anchor["distance_from_source"]:
            return f" (toward {prev_st['station_name'].title()})"
    return ""


# ---------------------------------------------------------------------------
# The Unified 3-Equation Gate Evaluator
# ---------------------------------------------------------------------------

def evaluate_gate_for_train(gate, data, now_min):
    """Evaluate a single gate against a single train's RailYatri JSON snapshot.

    Returns dict:
        {
            "state": "OPEN" | "CLOSED",
            "reason": str,
            "is_relevant": bool,
            "is_live": bool,
            "is_na": bool,
            "mins_ago": int | None,
            "status_label": str,
        }
    """
    is_live, is_na, mins_ago, status_label = parse_status_age(data.get("status_as_of"))
    entries = build_route_timeline(data)
    anchor = find_station_entry(entries, gate["anchor_station_code"], gate.get("anchor_name_pattern"))

    if anchor is None or anchor["distance_from_source"] is None:
        return {
            "state": "OPEN",
            "reason": "",
            "is_relevant": False,
            "is_live": is_live,
            "is_na": is_na,
            "mins_ago": mins_ago,
            "status_label": status_label,
        }

    # Route branch check: ensure the train uses the gate's segment when both neighbors exist
    prev_st = find_station_entry(entries, gate.get("prev_station_code"), gate.get("prev_name_pattern"))
    next_st = find_station_entry(entries, gate.get("next_station_code"), gate.get("next_name_pattern"))
    anchor_km = anchor["distance_from_source"]
    x = float(gate.get("offset_km", 0.0))
    direction_from_anchor = gate.get("direction_from_anchor", "AT")

    # Resolve sign in {-1, 0, +1} dynamically from train travel order
    if x <= 0.3 or direction_from_anchor == "AT":
        sign = 0
        role = "AT_STATION"
    else:
        neighbor = next_st if direction_from_anchor == "TOWARD_NEXT" else prev_st
        other_neighbor = prev_st if direction_from_anchor == "TOWARD_NEXT" else next_st
        if neighbor and neighbor["distance_from_source"] is not None:
            sign = 1 if neighbor["distance_from_source"] > anchor_km else -1
        elif other_neighbor and other_neighbor["distance_from_source"] is not None:
            sign = -1 if other_neighbor["distance_from_source"] > anchor_km else 1
        else:
            # Insufficient segment info for an offset gate on this branch
            return {
                "state": "OPEN",
                "reason": "",
                "is_relevant": False,
                "is_live": is_live,
                "is_na": is_na,
                "mins_ago": mins_ago,
                "status_label": status_label,
            }
        role = "ENTRY_SIDE" if sign < 0 else "EXIT_SIDE"

    dir_suffix = resolve_direction_label(entries, gate)
    speed_kmph = get_effective_speed_kmph(data)
    travel_min = (x / speed_kmph) * 60.0 if x > 0 else 0.0
    clear_km = float(gate.get("clear_buffer_km", 2.0 if x <= 0.3 else 1.0))
    close_km_live = float(gate.get("non_stop_close_km_live", 5.0))
    close_km_stale = float(gate.get("non_stop_close_km_stale", 10.0))
    b_before = float(gate.get("close_before_min", 3))
    b_after = float(gate.get("close_after_min", 3))
    b_before_stop = float(gate.get("upcoming_close_min_live", 10))
    b_exit_live = float(gate.get("exit_upcoming_close_min_live", 1))

    cur_stn_km = safe_float(data.get("distance_from_source"))
    km_ahead, cur_info_text = extract_km_ahead(data)
    train_km = (cur_stn_km + km_ahead) if cur_stn_km is not None else None

    # Equation 1 — Signed Gate Position
    gate_pos = anchor_km + (sign * x)
    distance_to_gate = (gate_pos - train_km) if train_km is not None else None

    # Determine adaptive closing distance window for Equation 2
    if is_live or is_na:
        close_km = close_km_live
    elif mins_ago is not None and mins_ago >= 5:
        close_km = close_km_stale
    elif mins_ago is not None and mins_ago > 0:
        close_km = min(close_km_stale, close_km_live + (speed_kmph * mins_ago / 60.0))
    else:
        close_km = close_km_live

    ns_info = data.get("next_stoppage_info") or {}
    ns_name = str(ns_info.get("next_stoppage") or "")
    ns_code = str(ns_info.get("next_stoppage_code") or "")
    ns_diff_digits = re.findall(r"\d+", str(ns_info.get("next_stoppage_time_diff") or ""))
    reaches_in = int(ns_diff_digits[0]) if ns_diff_digits else None

    cur_matches_anchor = matches_station(
        data.get("current_station_name"),
        data.get("current_station_code"),
        gate["anchor_station_code"],
        gate.get("anchor_name_pattern"),
    )
    next_matches_anchor = matches_station(
        ns_name,
        ns_code,
        gate["anchor_station_code"],
        gate.get("anchor_name_pattern"),
    )

    is_relevant = False
    state = "OPEN"
    reason = ""
    anchor_label = gate.get("anchor_station_name", gate["anchor_station_code"]).title()

    # ------------------------------------------------------------------
    # Case A: Train is currently AT the anchor station
    # ------------------------------------------------------------------
    if cur_matches_anchor:
        is_relevant = True
        if is_live:
            # Equation 2 — Live Distance Decision
            if distance_to_gate is not None and -clear_km < distance_to_gate <= close_km:
                state = "CLOSED"
                if km_ahead <= 0.1:
                    reason = f"Train is at {anchor_label} station{dir_suffix}"
                else:
                    reason = f"Train is crossing {gate['name']} ({km_ahead:g} km ahead){dir_suffix}"
            else:
                state = "OPEN"
                if role == "ENTRY_SIDE":
                    reason = f"Train passed {gate['name']} before {anchor_label}{dir_suffix}"
                else:
                    reason = f"Train departed from {anchor_label} and passed the gate{dir_suffix}"
        else:
            # If departed far enough past gate, open immediately
            if (
                distance_to_gate is not None
                and distance_to_gate <= -clear_km
                and "departed" in cur_info_text.lower()
            ):
                state = "OPEN"
                reason = f"Train may have already passed {gate['name']}{dir_suffix}"
            elif role == "ENTRY_SIDE":
                state = "OPEN"
                reason = f"Train already reached {anchor_label}, passed {gate['name']}{dir_suffix}"
            else:
                # Equation 3 — Stale Time Window
                eta_m = parse_hhmm_to_min(data.get("eta"))
                etd_m = parse_hhmm_to_min(data.get("etd"))
                if role == "AT_STATION":
                    w_start = (eta_m - b_before) if eta_m is not None else (etd_m - b_before if etd_m is not None else None)
                    w_end = (etd_m + b_after) if etd_m is not None else (eta_m + 6 if eta_m is not None else None)
                else:  # EXIT_SIDE
                    w_start = (etd_m + travel_min - b_before) if etd_m is not None else (eta_m + travel_min - b_before if eta_m is not None else None)
                    w_end = (etd_m + travel_min + b_after) if etd_m is not None else (eta_m + travel_min + 6 if eta_m is not None else None)

                if w_start is not None and w_end is not None:
                    if in_window_min(now_min, w_start, w_end):
                        state = "CLOSED"
                        reason = f"Train may be at or crossing {gate['name']}{dir_suffix}"
                    else:
                        state = "OPEN"
                        reason = f"Train may have passed {gate['name']}{dir_suffix}"
                else:
                    state = "CLOSED"
                    reason = f"Train may still be at {anchor_label}. Check info{dir_suffix}"

    # ------------------------------------------------------------------
    # Case B: Anchor station is the NEXT scheduled stop
    # ------------------------------------------------------------------
    elif next_matches_anchor and anchor["is_stop"]:
        is_relevant = True
        eta_m = parse_hhmm_to_min(anchor.get("eta"))
        etd_m = parse_hhmm_to_min(anchor.get("etd"))
        halt_min = parse_halt_minutes(anchor)

        if reaches_in is not None:
            # Equation 3 — Adjusted ETA to Gate
            s = mins_ago if mins_ago is not None else 0
            r_adj = reaches_in - s
            if role == "ENTRY_SIDE":
                time_to_gate = r_adj - travel_min
            elif role == "AT_STATION":
                time_to_gate = r_adj
            else:  # EXIT_SIDE
                time_to_gate = r_adj + halt_min + travel_min

            if is_live or is_na:
                if role == "EXIT_SIDE":
                    if r_adj <= b_exit_live:
                        state = "CLOSED"
                        reason = f"Train is arriving {anchor_label} in {reaches_in} mins{dir_suffix}"
                    else:
                        state = "OPEN"
                        reason = f"Train yet to reach {anchor_label} ({reaches_in} mins away){dir_suffix}"
                elif -b_after <= time_to_gate <= b_before_stop:
                    state = "CLOSED"
                    reason = f"Train reaches {anchor_label} in {reaches_in} mins{dir_suffix}"
                else:
                    state = "OPEN"
                    reason = f"Train arrives {anchor_label} in {reaches_in} mins{dir_suffix}"
            else:
                # Stale update: combine adjusted ETA and scheduled time window
                if -b_after <= time_to_gate <= b_before_stop:
                    if role == "ENTRY_SIDE" and r_adj <= 0 and eta_m is not None:
                        w_start = eta_m - travel_min - b_before
                        w_end = eta_m - travel_min + b_after
                        if in_window_min(now_min, w_start, w_end):
                            state = "CLOSED"
                            reason = f"Train may be crossing {gate['name']}{dir_suffix}"
                        else:
                            state = "OPEN"
                            reason = f"Train probably passed {gate['name']}{dir_suffix}"
                    else:
                        state = "CLOSED"
                        reason = f"Train may be approaching {gate['name']} (was {reaches_in}m away {s}m ago){dir_suffix}"
                elif eta_m is not None:
                    if role == "AT_STATION":
                        w_start = eta_m - b_before
                        w_end = (etd_m + b_after) if etd_m is not None else (eta_m + 6)
                    elif role == "ENTRY_SIDE":
                        w_start = eta_m - travel_min - b_before
                        w_end = eta_m - travel_min + b_after
                    else:
                        base_dep = etd_m if etd_m is not None else (eta_m + halt_min)
                        w_start = base_dep + travel_min - b_before
                        w_end = base_dep + travel_min + b_after

                    if in_window_min(now_min, w_start, w_end):
                        state = "CLOSED"
                        reason = f"Train may be at or crossing {gate['name']}{dir_suffix}"
                    else:
                        state = "OPEN"
                        reason = f"Train outside closure window for {gate['name']}{dir_suffix}"
                else:
                    state = "OPEN"
                    reason = f"Train not yet near {gate['name']}{dir_suffix}"
        elif eta_m is not None:
            # Fallback to pure time window when reaches_in is unavailable
            if role == "AT_STATION":
                w_start = eta_m - b_before
                w_end = (etd_m + b_after) if etd_m is not None else (eta_m + 6)
            elif role == "ENTRY_SIDE":
                w_start = eta_m - travel_min - b_before
                w_end = eta_m - travel_min + b_after
            else:
                base_dep = etd_m if etd_m is not None else (eta_m + halt_min)
                w_start = base_dep + travel_min - b_before
                w_end = base_dep + travel_min + b_after

            if in_window_min(now_min, w_start, w_end):
                state = "CLOSED"
                reason = f"Train may be at or crossing {gate['name']}{dir_suffix}"

    # ------------------------------------------------------------------
    # Case C: Non-stop train (or train between earlier/later stations)
    # ------------------------------------------------------------------
    elif anchor["group"] == "upcoming" and distance_to_gate is not None:
        if -clear_km < distance_to_gate <= close_km:
            is_relevant = True
            state = "CLOSED"
            if is_live or is_na:
                reason = f"Train is {max(0.0, distance_to_gate):.1f} km from {gate['name']}{dir_suffix}"
            else:
                reason = f"Train was {max(0.0, distance_to_gate):.1f} km from {gate['name']} ({mins_ago} mins ago){dir_suffix}"

    return {
        "state": state,
        "reason": reason,
        "is_relevant": is_relevant,
        "is_live": is_live,
        "is_na": is_na,
        "mins_ago": mins_ago,
        "status_label": status_label,
    }


def _pick_status_as_of(evals, closed_trains):
    """Return freshest status_as_of text across the given evaluation results."""
    if not evals:
        return "N/A (mins)"
    if any(ev["is_live"] for ev in evals):
        time_text = "As of few seconds ago"
    else:
        ages = [ev["mins_ago"] for ev in evals if ev["mins_ago"] is not None]
        time_text = f"{min(ages)} (mins)" if ages else "N/A (mins)"

    if closed_trains:
        return f"{time_text} - ({', '.join(closed_trains)})"
    return time_text


def evaluate_all_gates(gates, train_snapshots, now_min):
    """Aggregate Equation 1-3 votes across all active corridor trains."""
    results = []
    relevant_train_numbers = []

    for gate in gates:
        closed_evals = []
        open_evals = []
        closed_trains = []
        first_closed_reason = None
        last_open_reason = None

        for train_number, data in train_snapshots:
            ev = evaluate_gate_for_train(gate, data, now_min)
            if ev["is_relevant"]:
                relevant_train_numbers.append(train_number)

            if ev["state"] == "CLOSED":
                closed_evals.append(ev)
                closed_trains.append(train_number)
                if first_closed_reason is None:
                    first_closed_reason = ev["reason"]
            else:
                if ev["is_relevant"]:
                    open_evals.append(ev)
                    if ev["reason"]:
                        last_open_reason = ev["reason"]

        if closed_evals:
            gate_state = "CLOSED"
            gate_reason = first_closed_reason or f"Train approaching or crossing {gate['name']}"
            status_as_of = _pick_status_as_of(closed_evals, closed_trains)
        else:
            gate_state = "OPEN"
            gate_reason = last_open_reason or f"No active train near {gate['name']}"
            status_as_of = _pick_status_as_of(open_evals, [])

        results.append(
            {
                "gate": gate,
                "state": gate_state,
                "reason": gate_reason,
                "status_as_of": status_as_of,
            }
        )

    return results, relevant_train_numbers


# ---------------------------------------------------------------------------
# Schedule fetching & caching (preserves existing endpoints and cache format)
# ---------------------------------------------------------------------------

def _http_get_text(url, timeout=12):
    response = requests.get(url, timeout=timeout)
    if response.status_code == 200:
        return response.text
    return None


def _http_get_json(url, timeout=12):
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    return response.json()


def _cleanup_old_cache(cache_dir_path, today_str):
    if not cache_dir_path or not os.path.isdir(cache_dir_path):
        return
    for filepath in glob.glob(os.path.join(cache_dir_path, "train_details_cache_*.json")):
        basename = os.path.basename(filepath)
        parts = basename.split("_")
        if len(parts) >= 4 and parts[3] != today_str:
            try:
                os.remove(filepath)
            except OSError:
                pass


def _parse_etrain_trains(html_or_flag, cache_file_path, target_time, from_or_to, order, existing_numbers, output_capture):
    trains = []
    if html_or_flag is not True:
        soup = BeautifulSoup(html_or_flag, "html.parser")
        rows = soup.select("tr")[1:]
        days_map = {"Su": 7, "Mo": 8, "Tu": 9, "We": 10, "Th": 11, "Fr": 12, "Sa": 13}
        target_day = datetime.today().strftime("%a")[:2]
        if target_day not in days_map:
            return []
        target_day_index = days_map[target_day]

        for row in rows:
            columns = row.find_all("td")
            if len(columns) < 14:
                continue
            first_col = columns[0].text.strip()
            if first_col in ("Su", "Mo", "Tu", "We", "Th", "Fr"):
                continue
            if columns[target_day_index].text.strip() != "Y":
                continue
            if order != "primary" and first_col in existing_numbers:
                continue
            trains.append(
                {
                    "number": first_col,
                    "name": columns[1].text.strip(),
                    "source": columns[2].text.strip(),
                    "departure": columns[3].text.strip(),
                    "destination": columns[4].text.strip(),
                    "arrival": columns[5].text.strip(),
                    "Travel_Time": columns[6].text.strip(),
                }
            )
        try:
            with open(cache_file_path, "w", encoding="utf-8") as fh:
                json.dump(trains, fh, indent=4)
        except OSError as exc:
            _log("CacheWriteError", exc)
    else:
        try:
            with open(cache_file_path, "r", encoding="utf-8") as fh:
                trains = json.load(fh)
        except Exception as exc:
            _log("CacheReadError", exc)
            return []

    filtered = []
    for train in trains:
        try:
            dep_str = train.get("departure", "")
            arr_str = train.get("arrival", "")
            if not (dep_str and ":" in dep_str and len(dep_str) == 5):
                continue
            if not (arr_str and ":" in arr_str and len(arr_str) == 5):
                continue
            dep_t = datetime.strptime(dep_str, "%H:%M").time()
            arr_t = datetime.strptime(arr_str, "%H:%M").time()

            if order == "primary":
                base_t = dep_t if from_or_to == "from" else arr_t
                early = (datetime.combine(datetime.today(), base_t) - timedelta(minutes=60)).time()
                late = (datetime.combine(datetime.today(), base_t) + timedelta(minutes=30)).time()
                if is_time_in_window(target_time, early, late):
                    filtered.append(train)
            else:
                if train.get("number") in existing_numbers:
                    continue
                base_t = arr_t if from_or_to == "from" else dep_t
                early = (datetime.combine(datetime.today(), base_t) - timedelta(minutes=90)).time()
                late = (datetime.combine(datetime.today(), base_t) + timedelta(minutes=60)).time()
                if is_time_in_window(target_time, early, late):
                    filtered.append(train)
        except ValueError as exc:
            output_capture.write(f"Error parsing time for train {train.get('name', '')}: {exc}")

    return filtered


def _collect_corridor_trains(cache_dir_path, today_str, target_time, output_capture, corridors, district_id=DEFAULT_DISTRICT_ID):
    queries = []
    for corridor in corridors:
        from_stn = corridor["from"]
        to_stn = corridor["to"]
        order = corridor.get("order", "primary")
        queries.append(("from", order, f"https://etrain.info/trains/{from_stn}-to-{to_stn}?date={today_str}"))
        queries.append(("to", order, f"https://etrain.info/trains/{to_stn}-to-{from_stn}?date={today_str}"))

    collected = []
    seen_primary_from = set()
    seen_primary_to = set()
    any_source_ok = False

    for from_or_to, order, url in queries:
        prefix = "" if district_id == DEFAULT_DISTRICT_ID else f"{district_id}_"
        filename = f"train_details_cache_{today_str}_{prefix}{order}_{from_or_to}.json"
        cache_path = os.path.join(cache_dir_path, filename)
        if os.path.exists(cache_path):
            html_or_flag = True
            any_source_ok = True
        else:
            try:
                html_or_flag = _http_get_text(url)
                if html_or_flag:
                    any_source_ok = True
            except Exception as exc:
                _log("EtrainFetchError", f"{url}: {exc}")
                html_or_flag = None

        if not html_or_flag:
            continue

        existing = seen_primary_from if from_or_to == "from" else seen_primary_to
        matched = _parse_etrain_trains(
            html_or_flag, cache_path, target_time, from_or_to, order, existing, output_capture
        )
        if order == "primary":
            for t in matched:
                existing.add(t["number"])
        collected.extend(matched)

    if not any_source_ok:
        output_capture.write("Failed to retrieve train information.")

    # Deduplicate by train number while preserving order
    unique_numbers = []
    seen = set()
    for t in collected:
        num = str(t.get("number") or "").strip()
        if num and num not in seen:
            seen.add(num)
            unique_numbers.append(num)
    return unique_numbers


def _fetch_train_live_data(train_number, corridor_stops=(), anchor_code="", anchor_name=""):
    """Fetch live RailYatri JSON, stepping start_day up to 3 when needed."""
    def get_day(day):
        url = f"https://livestatus.railyatri.in/api/v3/train_eta_data/{train_number}/1.json?start_day={day}"
        return _http_get_json(url)

    day = 0
    data = get_day(day)
    days_iterated = 0

    while days_iterated < 3 and (
        "Train hasn't started yet" in str(data.get("new_message", "N/A"))
        or "Incorrect Start Day" in str(data.get("new_message", "N/A"))
        or "Train hasn't started yet" in str(data.get("title", "N/A"))
        or "Incorrect Start Day" in str(data.get("title", "N/A"))
    ):
        day += 1
        days_iterated += 1
        data = get_day(day)

    if days_iterated < 3 and corridor_stops:
        cur_name = str(data.get("current_station_name", "N/A"))
        cur_dist = safe_float(data.get("distance_from_source"))
        next_stop = str((data.get("next_stoppage_info") or {}).get("next_stoppage", "N/A"))
        if not any(stop in (cur_name + next_stop) for stop in corridor_stops):
            if cur_name != "N/A" or next_stop != "N/A":
                for st in data.get("upcoming_stations") or []:
                    if not isinstance(st, dict):
                        continue
                    st_name = str(st.get("station_name", "")).upper()
                    st_code = str(st.get("station_code", "")).upper()
                    if (anchor_code and st_code == anchor_code.upper()) or (anchor_name and anchor_name.upper() in st_name):
                        anchor_dist = safe_float(st.get("distance_from_source"))
                        if cur_dist is not None and anchor_dist is not None and (anchor_dist - cur_dist) > 500 and days_iterated < 3:
                            day += 1
                            days_iterated += 1
                            data = get_day(day)
                        break

    _log(f"Days iterated for {train_number}", str(day))
    return data


def _build_train_table_rows(train_snapshots):
    rows = []
    has_unknown = False
    unknown_numbers = []

    for train_number, data in train_snapshots:
        train_name = str(data.get("train_name") or "N/A")
        cur_loc = str(data.get("current_station_name") or "N/A")
        ns_info = data.get("next_stoppage_info") or {}
        upcoming = str(ns_info.get("next_stoppage") or "N/A")
        diff_digits = re.findall(r"\d+", str(ns_info.get("next_stoppage_time_diff") or ""))
        time_to_us = diff_digits[0] if diff_digits else "N/A"

        info_msgs = [
            str(info.get("readable_message", "N/A"))
            for info in (data.get("current_location_info") or [])
            if isinstance(info, dict)
        ]
        info_str = str(info_msgs)
        if cur_loc == "N/A" and upcoming == "N/A" and info_str == "[]":
            info_str = UNKNOWN_TRAIN_TEXT
            has_unknown = True
            unknown_numbers.append(train_number)

        rows.append([train_number, train_name, cur_loc, upcoming, time_to_us, info_str])

    return rows, has_unknown, unknown_numbers


def _render_html(gate_results, has_unknown, no_trains=False):
    blocks = []
    if no_trains:
        for res in gate_results:
            name = res["gate"]["name"]
            blocks.append(f"Gate Status: <font color='green'>{name} is OPEN 🟢</font><br>")
        blocks.append("Reason: <font color='green'>No train for at least 25 minutes</font><br>")
        for res in gate_results:
            tag = res["gate"].get("html_tag", res["gate"]["gate_id"])
            blocks.append(f"Status as of ({tag}):      <font color='green'></font><br>")
    else:
        for res in gate_results:
            name = res["gate"]["name"]
            state = res["state"]
            color = "green" if state == "OPEN" else "red"
            symbol = "🟢" if state == "OPEN" else "🔴"
            blocks.append(
                f"Gate Status: <font color='{color}'>{name} is {state} {symbol}</font><br>\n"
                f"Reason:      <font color='{color}'>{res['reason']}</font><br>\n"
                f"Status as of:      <font color='{color}'>{res['status_as_of']}</font><br>\n"
                f"<font color='gray'></font><br>"
            )

    warning_html = (
        "Note:    <font color='red'>There is at least one train with unknown info. "
        "Spot it and identify the gate status yourself.</font><br>"
        if has_unknown
        else ""
    )
    return (
        "<html>\n<body>\n"
        + "\n".join(blocks)
        + "\n<font color='gray'></font><br>\n"
        + "More Details for your plan:<br>\n"
        + warning_html
        + "<font color='blue'>This does not account for goods trains and maintenance schedules.</font>\n"
        + "<font color='gray'></font><br>\n"
        + "</body>\n</html>"
    )


def _render_table_json(rows):
    field_names = ["Number", "Name", "Location", "Upcoming", "Time to US(m)", "Reason Info"]
    header = {field: field for field in field_names}
    items = [header] + [dict(zip(field_names, row)) for row in rows]
    return json.dumps(items, indent=4)


# ---------------------------------------------------------------------------
# Chaquopy Entry Point (preserves exact Java-Python contract)
# ---------------------------------------------------------------------------

def run_application(output_capture, cache_dir, district_id=DEFAULT_DISTRICT_ID):
    _log("CacheDirPath", f"Cache directory path: {cache_dir}")
    _log("Entered", f"Run Application ({district_id})")

    previous_stdout = sys.stdout
    sys.stdout = OutputCapture(output_capture)

    try:
        now = datetime.now()
        today_str = now.strftime("%Y%m%d")
        now_time = now.time()
        now_min = now.hour * 60 + now.minute

        _cleanup_old_cache(cache_dir, today_str)
        district_cfg = load_district_config(district_id=district_id)
        gates = district_cfg["gates"]
        corridors = district_cfg.get("corridors") or []
        corridor_stops = district_cfg.get("corridor_stops_fallback") or []
        anchor_code = district_cfg.get("anchor_fallback_code", "")
        anchor_name = district_cfg.get("anchor_fallback_name", "")
        train_numbers = _collect_corridor_trains(
            cache_dir, today_str, now_time, output_capture, corridors, district_id=district_cfg["district_id"]
        )

        if not train_numbers:
            idle_results = [
                {"gate": g, "state": "OPEN", "reason": "No train for at least 25 minutes", "status_as_of": ""}
                for g in gates
            ]
            output_capture.write(_render_html(idle_results, has_unknown=False, no_trains=True))
            return []

        train_snapshots = []
        for train_number in train_numbers:
            try:
                _log("Currently checking for", train_number)
                data = _fetch_train_live_data(
                    train_number,
                    corridor_stops=corridor_stops,
                    anchor_code=anchor_code,
                    anchor_name=anchor_name,
                )
                if isinstance(data, dict):
                    train_snapshots.append((train_number, data))
            except Exception as exc:
                _log("TrainFetchError", f"{train_number}: {exc}")

        gate_results, relevant_trains = evaluate_all_gates(gates, train_snapshots, now_min)
        table_rows, has_unknown, unknown_numbers = _build_train_table_rows(train_snapshots)

        output_capture.write(_render_html(gate_results, has_unknown=has_unknown, no_trains=False))
        output_capture.write(_render_table_json(table_rows))

        return sorted(set(relevant_trains + unknown_numbers))
    finally:
        sys.stdout = previous_stdout
