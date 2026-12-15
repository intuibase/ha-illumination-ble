"""Generate HA translations and the standalone card's locale data."""
import json
from pathlib import Path
import re
from translations_source import LOCALIZATIONS

root = Path(__file__).resolve().parents[1] / 'custom_components/illumination_ble'
(root / 'locales.json').write_text(json.dumps(LOCALIZATIONS, ensure_ascii=False, indent=2) + '\n')
for language, locale in LOCALIZATIONS.items():
    c = locale['config']
    step = {'title': c['title'], 'description': c['description'], 'data': {'devices': c['devices'], 'create_dashboard': c['dashboard'], 'dashboard_name': c['dashboard_name']}}
    errors = {key: c[key] for key in ('no_devices_selected', 'no_devices_found', 'device_not_found')}
    data = {'title': 'I Illumination', 'config': {'flow_title': 'I Illumination · {name}', 'step': {'user': step}, 'error': errors, 'abort': {'already_configured': c['already_configured']}},
            'options': {'step': {'init': step}, 'error': errors},
            'entity': {'select': {'speed': {'name': locale['card']['speed']}},
                       'light': {'lights': {'state_attributes': {'effect': {'state': locale['effects']}}}}},
            'exceptions': {key: {'message': value} for key, value in locale['exceptions'].items()}}
    (root / 'translations' / f'{language}.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    if language == 'en':
        (root / 'strings.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
card = root / 'www/illumination-light-card.js'
source = re.sub(r'/\* locales:start \*/.*?/\* locales:end \*/\n?', '', card.read_text(), flags=re.DOTALL)
block = '/* locales:start */\nconst LOCALIZATIONS = ' + json.dumps(LOCALIZATIONS, ensure_ascii=False, separators=(',', ':')) + ';\n/* locales:end */\n'
card.write_text(block + source)
