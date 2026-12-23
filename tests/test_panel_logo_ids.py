"""Regressione: id gradiente SVG dei loghi univoci per istanza.

Bug 0.4.1: la card di un'integrazione «da configurare» è duplicata
nella sezione nascosta su desktop, quindi lo stesso logo compariva due
volte con lo stesso id gradiente ``habix-grad-<dominio>`` e si
renderizzava incompleto (solo tratti ambra). Ogni chiamata a ``_logo``
deve generare un id diverso, in qualunque rendering.
"""

import re
from pathlib import Path

PANEL = (Path(__file__).parents[1] / "custom_components" / "jarvis_setup"
         / "frontend" / "jarvis-setup-panel.js")


def test_gradient_id_unique_per_logo_instance():
    js = PANEL.read_text(encoding="utf-8")
    # Un solo punto che genera gradienti: tutte le istanze (header,
    # catalogo, pagine configurazione, sezioni duplicate) passano da lì.
    assert js.count("<linearGradient") == 1
    gid = re.search(r"const gid = `([^`]+)`;", js)
    assert gid, "assegnazione gid non trovata"
    # L'id non può dipendere solo dal dominio: serve il contatore
    # progressivo, incrementato a ogni logo generato.
    assert gid.group(1) != "habix-grad-${domain}"
    assert "++habixLogoSeq" in gid.group(1)
    assert re.search(r"^let habixLogoSeq = 0;$", js, re.M)


def test_habix_shortcuts_logo_in_catalog():
    js = PANEL.read_text(encoding="utf-8")
    assert "habix_shortcuts:" in js
    assert "M15 38 A38 38 0 0 1 72 22" in js
    assert 'k === "c"' in js
