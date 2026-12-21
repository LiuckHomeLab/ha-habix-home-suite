"""Configurazione Rifiuti user-friendly dentro Habix (logica pura).

Legge/scrive le opzioni esistenti di Waste Collection Calendar
(dominio legacy ``serit_rifiuti``) preservando ogni chiave non
mostrata nella pagina: calendario, comune, zona, PDF, giorni di
reset e chiavi legacy restano intatti.
"""

from __future__ import annotations

import datetime
from typing import Any

WASTE_DOMAIN = "serit_rifiuti"

WASTE_TYPES = ("umido", "carta", "secco", "vetro", "plastica", "lattine", "verde")
TYPE_LABELS = {
    "umido": "🍌 Umido", "carta": "📄 Carta", "secco": "🗑️ Secco",
    "vetro": "🍾 Vetro", "plastica": "♻️ Plastica",
    "lattine": "🥫 Lattine", "verde": "🌿 Verde",
}

# Chiavi mostrate nella pagina Habix: solo queste vengono riscritte.
SHOWN_KEYS = (
    "notify_enabled", "notify_time", "notify_targets", "notify_when_empty",
    "calendar_change_notify_enabled",
    "bin_out_types", "bin_reminder_enabled", "bin_reminder_time",
    "bin_return_types", "bin_return_reminder_enabled",
    "bin_return_reminder_time", "bin_reminder_targets",
    "diapers_enabled", "diapers_types", "diapers_note",
    "diapers_confirm_enabled",
)

_DEFAULTS: dict[str, Any] = {
    "notify_enabled": False,
    "notify_time": "20:00:00",
    "notify_targets": [],
    "notify_when_empty": True,
    "calendar_change_notify_enabled": True,
    "bin_out_types": list(WASTE_TYPES),
    "bin_return_types": ["secco", "umido", "vetro"],
    "bin_reminder_enabled": False,
    "bin_reminder_time": "21:30:00",
    "bin_return_reminder_enabled": False,
    "bin_return_reminder_time": "19:00:00",
    "bin_reminder_targets": [],
    # Pannolini: spenti di default, nessuna raccolta preselezionata.
    "diapers_enabled": False,
    "diapers_types": [],
    "diapers_note": "",
    "diapers_confirm_enabled": True,
}


def _effective(options: dict, data: dict, key: str) -> Any:
    if key in (options or {}):
        return options[key]
    if key in (data or {}):
        return data[key]
    return _DEFAULTS.get(key)


def _time(value: Any, default: str) -> str:
    try:
        return datetime.time.fromisoformat(str(value).strip()).strftime("%H:%M")
    except (ValueError, AttributeError):
        return default[:5]


def waste_view(options: dict, data: dict) -> dict[str, Any]:
    """Valori effettivi per la pagina, in forma semplice."""
    legacy = _effective(options, data, "bin_types")
    out = _effective(options, data, "bin_out_types")
    if "bin_out_types" not in (options or {}) and "bin_out_types" not in (data or {}) and legacy is not None:
        out = legacy
    ret = _effective(options, data, "bin_return_types")
    if "bin_return_types" not in (options or {}) and "bin_return_types" not in (data or {}) and legacy is not None:
        ret = legacy
    return {
        "notify_enabled": bool(_effective(options, data, "notify_enabled")),
        "notify_time": _time(_effective(options, data, "notify_time"), "20:00:00"),
        "notify_targets": list(_effective(options, data, "notify_targets") or []),
        "notify_when_empty": bool(_effective(options, data, "notify_when_empty")),
        "calendar_change_notify_enabled": bool(
            _effective(options, data, "calendar_change_notify_enabled")),
        "bin_out_types": [t for t in (out or []) if t in WASTE_TYPES],
        "bin_reminder_enabled": bool(_effective(options, data, "bin_reminder_enabled")),
        "bin_reminder_time": _time(_effective(options, data, "bin_reminder_time"), "21:30:00"),
        "bin_return_types": [t for t in (ret or []) if t in WASTE_TYPES],
        "bin_return_reminder_enabled": bool(
            _effective(options, data, "bin_return_reminder_enabled")),
        "bin_return_reminder_time": _time(
            _effective(options, data, "bin_return_reminder_time"), "19:00:00"),
        "bin_reminder_targets": list(_effective(options, data, "bin_reminder_targets") or []),
        "diapers_enabled": bool(_effective(options, data, "diapers_enabled")),
        "diapers_types": [t for t in (_effective(options, data, "diapers_types") or []) if t in WASTE_TYPES],
        "diapers_note": str(_effective(options, data, "diapers_note") or ""),
        "diapers_confirm_enabled": bool(
            _effective(options, data, "diapers_confirm_enabled")),
        "comune": _effective(options, data, "comune") or "",
        "zona": _effective(options, data, "zona") or "",
        "calendario": _effective(options, data, "calendario") or "",
        "types": [{"value": t, "label": TYPE_LABELS[t]} for t in WASTE_TYPES],
    }


def _valid_time(value: Any) -> str | None:
    try:
        return datetime.time.fromisoformat(str(value).strip()).isoformat()
    except (ValueError, AttributeError):
        return None


def _targets(value: Any) -> list[str] | None:
    if not isinstance(value, list):
        return None
    out = []
    for item in value:
        if not isinstance(item, str) or not item.startswith("notify.") or len(item) < 8:
            return None
        if item not in out:
            out.append(item)
    return out


def validate_waste(values: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    """Valida i valori della pagina; ritorna (puliti, errore italiano)."""
    if not isinstance(values, dict):
        return {}, "Valori non validi."
    clean: dict[str, Any] = {}
    for key in ("notify_enabled", "notify_when_empty",
                "calendar_change_notify_enabled", "bin_reminder_enabled",
                "bin_return_reminder_enabled", "diapers_enabled",
                "diapers_confirm_enabled"):
        if not isinstance(values.get(key), bool):
            return {}, "Interruttori non validi."
        clean[key] = values[key]
    for key in ("notify_time", "bin_reminder_time", "bin_return_reminder_time"):
        parsed = _valid_time(values.get(key))
        if parsed is None:
            return {}, "Orario non valido."
        clean[key] = parsed
    for key in ("notify_targets", "bin_reminder_targets"):
        targets = _targets(values.get(key))
        if targets is None:
            return {}, "Destinatari non validi."
        clean[key] = targets
    for key in ("bin_out_types", "bin_return_types", "diapers_types"):
        types = values.get(key)
        if not isinstance(types, list) or any(t not in WASTE_TYPES for t in types):
            return {}, "Tipi di rifiuto non validi."
        clean[key] = [t for t in WASTE_TYPES if t in types]
    note = values.get("diapers_note")
    if note is None:
        note = ""
    if not isinstance(note, str) or len(note.strip()) > 120:
        return {}, "Nota pannolini non valida."
    clean["diapers_note"] = note.strip()
    if clean["diapers_enabled"] and not clean["diapers_types"]:
        return {}, "Scegli con quali raccolte puoi mettere fuori i pannolini."
    if clean["notify_enabled"] and not clean["notify_targets"]:
        return {}, "Scegli chi avvisare la sera prima."
    if (clean["bin_reminder_enabled"] or clean["bin_return_reminder_enabled"]) \
            and not clean["bin_reminder_targets"]:
        return {}, "Scegli chi avvisare per i bidoni."
    return clean, None


def merge_waste_options(current_options: dict, clean: dict[str, Any]) -> dict[str, Any]:
    """Nuove opzioni: chiavi mostrate aggiornate, resto preservato."""
    merged = dict(current_options or {})
    for key in SHOWN_KEYS:
        if key in clean:
            merged[key] = clean[key]
    return merged
