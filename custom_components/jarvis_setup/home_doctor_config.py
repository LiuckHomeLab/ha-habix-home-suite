"""Configurazione Home Doctor user-friendly dentro Habix (logica pura).

Legge/scrive le opzioni esistenti di Home Doctor preservando ogni
chiave non mostrata nella pagina.
"""

from __future__ import annotations

import datetime
import re
from typing import Any

HOME_DOCTOR_DOMAIN = "home_doctor"

DOMAIN_HOURS = (
    ("unavailable_hours_light", "💡 Luci"),
    ("unavailable_hours_switch", "🔌 Interruttori"),
    ("unavailable_hours_sensor", "🌡️ Sensori"),
    ("unavailable_hours_binary_sensor", "🚪 Sensori di apertura e movimento"),
    ("unavailable_hours_media_player", "📺 Lettori multimediali"),
    ("unavailable_hours_climate", "❄️ Clima"),
    ("unavailable_hours_cover", "🪟 Tapparelle e tende"),
    ("unavailable_hours_lock", "🔐 Serrature"),
    ("unavailable_hours_camera", "📹 Telecamere"),
)

BOOL_KEYS = (
    "notify_enabled", "weekly_report_enabled", "backup_enabled",
    "backup_offsite_required", "backup_emergency_kit_confirmed",
    "unused_integrations_enabled", "marketplace_unused_enabled",
    "setup_check_enabled", "health_check_enabled",
    "system_resources_enabled",
)
# chiave -> (minimo, massimo, etichetta italiana per gli errori)
NUMBER_KEYS = {
    "backup_max_age_days": (0, 365, "Età massima backup"),
    "backup_min_retention_copies": (0, 365, "Copie minime backup"),
    "unavailable_hours": (1, 720, "Dispositivo non raggiungibile"),
    "battery_threshold": (1, 100, "Batteria scarica"),
    "stale_automation_days": (0, 3650, "Automazione ferma"),
    "update_days": (0, 365, "Aggiornamento in attesa"),
    "system_cpu_threshold": (50, 100, "Processore"),
    "system_ram_threshold": (50, 100, "Memoria"),
    "system_sustain_minutes": (0, 120, "Durata sotto sforzo"),
    "system_disk_threshold": (50, 100, "Disco pieno"),
    "system_disk_critical": (50, 100, "Disco critico"),
    "system_temperature_threshold": (40, 120, "Temperatura processore"),
    **{key: (0, 720, label) for key, label in DOMAIN_HOURS},
}
ENTITY_KEYS = (
    "system_cpu_entity", "system_ram_entity", "system_disk_entity",
    "system_temperature_entity",
)
SHOWN_KEYS = (
    *BOOL_KEYS, *NUMBER_KEYS, *ENTITY_KEYS,
    "notify_targets", "excluded_entities",
    "weekly_report_day", "weekly_report_time",
)

_DEFAULTS: dict[str, Any] = {
    "notify_enabled": False, "weekly_report_enabled": False,
    "backup_enabled": True, "backup_offsite_required": True,
    "backup_emergency_kit_confirmed": False,
    "unused_integrations_enabled": True,
    "marketplace_unused_enabled": True, "setup_check_enabled": True,
    "health_check_enabled": True, "system_resources_enabled": True,
    "backup_max_age_days": 3, "backup_min_retention_copies": 0,
    "unavailable_hours": 24, "battery_threshold": 20,
    "stale_automation_days": 90, "update_days": 14,
    "system_cpu_threshold": 90, "system_ram_threshold": 90,
    "system_sustain_minutes": 10, "system_disk_threshold": 85,
    "system_disk_critical": 95, "system_temperature_threshold": 80,
    "notify_targets": [], "excluded_entities": [],
    "weekly_report_day": "6", "weekly_report_time": "10:00:00",
    **{key: 0 for key, _ in DOMAIN_HOURS},
    **{key: None for key in ENTITY_KEYS},
}

_ENTITY_RE = re.compile(r"^[a-z][a-z0-9_]*\.[a-z0-9_]+$")


def _effective(options: dict, data: dict, key: str) -> Any:
    if key in (options or {}):
        return options[key]
    if key in (data or {}):
        return data[key]
    return _DEFAULTS.get(key)


def _number(value: Any, default: int) -> int:
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return default


def home_doctor_view(options: dict, data: dict) -> dict[str, Any]:
    """Valori effettivi per la pagina, in forma semplice."""
    view: dict[str, Any] = {}
    for key in BOOL_KEYS:
        view[key] = bool(_effective(options, data, key))
    for key in NUMBER_KEYS:
        view[key] = _number(_effective(options, data, key), _DEFAULTS[key])
    for key in ENTITY_KEYS:
        value = _effective(options, data, key)
        view[key] = value if isinstance(value, str) and value else ""
    view["notify_targets"] = list(_effective(options, data, "notify_targets") or [])
    view["excluded_entities"] = list(
        _effective(options, data, "excluded_entities") or [])
    day = str(_effective(options, data, "weekly_report_day"))
    view["weekly_report_day"] = day if day in "0123456" and len(day) == 1 else "6"
    try:
        view["weekly_report_time"] = datetime.time.fromisoformat(
            str(_effective(options, data, "weekly_report_time")).strip()
        ).strftime("%H:%M")
    except ValueError:
        view["weekly_report_time"] = "10:00"
    view["domain_hours"] = [{"key": k, "label": label} for k, label in DOMAIN_HOURS]
    return view


def _targets(value: Any) -> list[str] | None:
    if not isinstance(value, list):
        return None
    out = []
    for item in value:
        if not isinstance(item, str) or not item.startswith("notify.") \
                or not _ENTITY_RE.match(item):
            return None
        if item not in out:
            out.append(item)
    return out


def _entities(value: Any) -> list[str] | None:
    if not isinstance(value, list):
        return None
    out = []
    for item in value:
        if not isinstance(item, str) or not _ENTITY_RE.match(item):
            return None
        if item not in out:
            out.append(item)
    return out


def validate_home_doctor(values: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    """Valida i valori della pagina; ritorna (puliti, errore italiano)."""
    if not isinstance(values, dict):
        return {}, "Valori non validi."
    clean: dict[str, Any] = {}
    for key in BOOL_KEYS:
        if not isinstance(values.get(key), bool):
            return {}, "Interruttori non validi."
        clean[key] = values[key]
    for key, (low, high, label) in NUMBER_KEYS.items():
        value = values.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) \
                or int(value) != value or not low <= value <= high:
            return {}, f"{label}: scegli un numero tra {low} e {high}."
        clean[key] = int(value)
    if clean["system_disk_critical"] < clean["system_disk_threshold"]:
        return {}, "Il disco critico deve essere almeno quanto il disco pieno."
    targets = _targets(values.get("notify_targets"))
    if targets is None:
        return {}, "Destinatari non validi."
    clean["notify_targets"] = targets
    excluded = _entities(values.get("excluded_entities"))
    if excluded is None:
        return {}, "Dispositivi da ignorare non validi."
    clean["excluded_entities"] = excluded
    for key in ENTITY_KEYS:
        value = values.get(key)
        if value in ("", None):
            clean[key] = None
        elif isinstance(value, str) and value.startswith("sensor.") \
                and _ENTITY_RE.match(value):
            clean[key] = value
        else:
            return {}, "Sensore di sistema non valido."
    day = str(values.get("weekly_report_day"))
    if day not in "0123456" or len(day) != 1:
        return {}, "Giorno del riepilogo non valido."
    clean["weekly_report_day"] = day
    try:
        clean["weekly_report_time"] = datetime.time.fromisoformat(
            str(values.get("weekly_report_time")).strip()).isoformat()
    except ValueError:
        return {}, "Orario del riepilogo non valido."
    if (clean["notify_enabled"] or clean["weekly_report_enabled"]) \
            and not clean["notify_targets"]:
        return {}, "Scegli chi avvisare."
    return clean, None


def merge_home_doctor_options(current_options: dict,
                              clean: dict[str, Any]) -> dict[str, Any]:
    """Nuove opzioni: chiavi mostrate aggiornate, resto preservato."""
    merged = dict(current_options or {})
    for key in SHOWN_KEYS:
        if key in clean:
            merged[key] = clean[key]
    return merged
