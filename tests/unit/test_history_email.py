import unittest
from html.parser import HTMLParser

from scenarios.BacktestWeb.history_columns import project_history_row
from scenarios.BacktestWeb.history_email import render_tracking_report


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.headers = []
        self.rows = []
        self.tag = None

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.rows.append([])
        elif tag in ('td', 'th'):
            self.tag = tag
            self.rows[-1].append('')
        elif tag == 'br' and self.tag:
            self.rows[-1][-1] += '\n'

    def handle_endtag(self, tag):
        if tag == self.tag:
            self.tag = None

    def handle_data(self, data):
        if self.tag:
            self.rows[-1][-1] += data


class TestTrackingEmail(unittest.TestCase):
    def test_exact_tracking_order_and_semantics(self):
        summary = dict(accredited=True, return_pct=4.5, history_indicators=dict(
            momentum=-1, momentum_ema=0, momentum_difference_pp=-1,
            momentum_change_pp=0.1, momentum_ema_change_pp=0,
        ))
        state = dict(last_close=100, as_of='2026-12-29T00:00:00',
                     open_positions=[dict(size=2, stop=90), dict(size=3, stop=None)],
                     pending_signals=[dict(Tipo='VENTA')])
        first = project_history_row(summary, state, symbol='A&B',
                                    last_change='2026-12-24 00:00:00')
        second = project_history_row({}, dict(state, open_positions=[], pending_signals=[]),
                                     symbol='Z')
        plain, rich = render_tracking_report([('1d', first), ('1d', second)],
                                              'Informe <prueba>', 'Omitido <X>')
        parser = TableParser()
        parser.feed(rich)
        header, one, two = parser.rows
        self.assertEqual(header, ['SÍMBOLO', 'CIERRE', 'MOM', 'EMA-MOM', 'Δ MOM (pp)', 'RENT.',
                                  'ÚLTIMO CAMBIO', 'ESTADO', 'STOP LOSS', 'DIST. SL'])
        self.assertEqual(one, ['A&B', '100.00', '-1.00% ↑', '0.00% →', '-1.00', '+4.50%',
                               '2026-12-24', 'Dentro\n2 uds.\n3 uds.\nVENTA pendiente',
                               'SL 90.00\nsin stop', '10.00%\nN/D'])
        self.assertEqual(two, ['Z*', '100.00', 'N/D', 'N/D', 'N/D', 'N/D',
                               '—', 'Fuera', 'N/D', 'N/D'])
        self.assertIn('color:#198754;">-1.00% ↑', rich)
        self.assertIn('color:#6c757d;">0.00% →', rich)
        self.assertIn('color:#dc3545;">-1.00', rich)
        self.assertIn('Informe &lt;prueba&gt;', rich)
        self.assertIn('Omitido &lt;X&gt;', rich)
        self.assertIn('A&amp;B', rich)
        self.assertIn('Omitido <X>', plain)
        self.assertIn('A&B | 100.00 | -1.00% ↑', plain)

    def test_intraday_date_and_unavailable_state(self):
        row = project_history_row(dict(return_pct=0), None, symbol='OLD',
                                  last_change='2026-12-29 12:30:00', legacy_position='Dentro')
        plain, rich = render_tracking_report([('1h', row)], 'Header')
        self.assertIn('2026-12-29 12:30:00', rich)
        self.assertIn('Sin estado final acreditado', plain)
        self.assertIn('0.00%', plain)
        self.assertNotIn('↑', rich)

    def test_negative_direction_with_positive_value(self):
        row = project_history_row(dict(history_indicators=dict(momentum=2, momentum_change_pp=-1)),
                                  None, symbol='TEST')
        _, rich = render_tracking_report([('1d', row)], 'Header')
        self.assertIn('color:#dc3545;">2.00% ↓', rich)
