from html.parser import HTMLParser
from pathlib import Path

from jinja2 import Environment, FileSystemLoader


class HelpParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.controls = {}
        self.labels = {}
        self.modal = False
        self.button = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('input', 'select') and attrs.get('name', '').startswith('momentum_'):
            self.controls[attrs['name']] = attrs
        if tag == 'label' and attrs.get('for', '').startswith('momentum_'):
            self.labels[attrs['for']] = attrs
        if attrs.get('id') == 'momentumInfoModal':
            self.modal = True
        if tag == 'button' and attrs.get('data-bs-target') == '#momentumInfoModal':
            self.button = attrs.get('type') == 'button' and attrs.get('data-bs-toggle') == 'modal'


def test_all_momentum_controls_have_contextual_help():
    path = Path(__file__).resolve().parents[2] / 'scenarios' / 'BacktestWeb' / 'templates'
    template = Environment(loader=FileSystemLoader(path), autoescape=True).get_template('_tab_momentum.html')
    html = template.render(config={})
    parser = HelpParser()
    parser.feed(html)
    assert len(parser.controls) == 23
    assert parser.controls.keys() == parser.labels.keys()
    for key, control in parser.controls.items():
        assert control['data-bs-toggle'] == 'tooltip', key
        assert control['title'].strip(), key
        assert parser.labels[key]['title'].strip(), key
    assert len({c['title'] for c in parser.controls.values()}) == 23
    assert parser.modal and parser.button
    for example in ('Cruce de cero:', 'Cruce de su media:', 'Confirmación de EMA del precio:', 'Salida complementaria:'):
        assert example in html
