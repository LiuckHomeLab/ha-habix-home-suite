import json, re
from pathlib import Path
ROOT=Path(__file__).parents[1]
def test_panel_versions_aligned_and_aliases():
    const=(ROOT/'custom_components/jarvis_setup/const.py').read_text()
    version=re.search(r'VERSION = "([^"]+)"',const).group(1)
    manifest=json.loads((ROOT/'custom_components/jarvis_setup/manifest.json').read_text())
    js=(ROOT/'custom_components/jarvis_setup/frontend/jarvis-setup-panel.js').read_text()
    assert manifest['version']==version
    assert f'Habix Home Suite v{version}' in js
    assert f'PANEL_TAG = "habix-home-suite-panel-{version.replace(".","-")}"' in js
    assert 'habix-home-suite-panel-0-5-0' in js
    assert 'connectedCallback() { this._render(); }' in js
    assert 'Timeout caricamento pannello' in js
