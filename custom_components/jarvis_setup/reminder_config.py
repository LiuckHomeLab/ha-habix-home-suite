"""Configurazione Reminder Hub user-friendly dentro Habix (logica pura).

La finestra di recupero vive nelle opzioni dell'entry Reminder Hub;
la visibilità dei destinatari vive nello store di Reminder Hub e viene
scritta tramite il suo comando websocket, mai toccando lo store da qui.
"""

from __future__ import annotations

import re
from typing import Any

REMINDER_DOMAIN = "reminder_hub"
CATCH_UP_CHOICES = (0, 6, 12, 24, 48, 72)
_SERVICE_RE = re.compile(r"^[a-z0-9_]+$")


def reminder_view(options: dict, data: dict) -> dict[str, Any]:
    value = (options or {}).get("catch_up_hours",
                                 (data or {}).get("catch_up_hours", 12))
    try:
        hours = int(value)
    except (TypeError, ValueError):
        hours = 12
    if hours not in CATCH_UP_CHOICES:
        # Valore libero impostato dal flusso HA: mostralo com'è se sensato.
        hours = max(0, min(72, hours))
    return {"catch_up_hours": hours}


def validate_reminder(values: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    if not isinstance(values, dict):
        return {}, "Valori non validi."
    hours = values.get("catch_up_hours")
    if isinstance(hours, bool) or not isinstance(hours, (int, float)) \
            or int(hours) != hours or int(hours) not in CATCH_UP_CHOICES:
        return {}, "Recupero dopo riavvio: scegli Non recuperare, 6, 12, 24, 48 o 72 ore."
    recipients = values.get("recipient_visibility") or {}
    if not isinstance(recipients, dict):
        return {}, "Destinatari non validi."
    clean_visibility: dict[str, bool] = {}
    for service, visible in recipients.items():
        name = str(service or "").strip().lower().removeprefix("notify.")
        if not _SERVICE_RE.match(name) or not isinstance(visible, bool):
            return {}, "Destinatario non valido."
        clean_visibility[name] = visible
    return {"catch_up_hours": int(hours),
            "recipient_visibility": clean_visibility}, None


def merge_reminder_options(current_options: dict,
                           clean: dict[str, Any]) -> dict[str, Any]:
    merged = dict(current_options or {})
    merged["catch_up_hours"] = clean["catch_up_hours"]
    return merged
