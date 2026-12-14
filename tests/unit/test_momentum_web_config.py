from pathlib import Path
import re

import pytest
from jinja2 import Environment, FileSystemLoader

from scenarios.BacktestWeb.routes.config_helpers import (
    MOMENTUM_BOOLEAN_FIELDS, _normalize_momentum_config,
)
from scenarios.BacktestWeb.routes.helpers import _build_strategy_short_title_from_params


def test_legacy_defaults_are_inactive():
    cfg = _normalize_momentum_config({})
    assert cfg['momentum_period'] == 14
    assert cfg['momentum_ema_period'] == 9
    assert all(cfg[key] == 'False' for key in MOMENTUM_BOOLEAN_FIELDS)
    assert all(value == 'off' for key, value in cfg.items()
               if key.startswith(('momentum_buy_', 'momentum_sell_')))


def test_normalization_preserves_inactive_preferences():
    cfg = _normalize_momentum_config({
        'momentum_active': False, 'momentum_period': '21',
        'momentum_ema_period': 7, 'momentum_buy_positive': 'signal',
        'momentum_sell_negative': 'filter', 'momentum_global_ascending': True,
    })
    assert cfg['momentum_active'] == 'False'
    assert cfg['momentum_period'] == 21 and cfg['momentum_ema_period'] == 7
    assert cfg['momentum_buy_positive'] == 'signal'
    assert cfg['momentum_sell_negative'] == 'filter'
    assert cfg['momentum_global_ascending'] == 'True'
    assert _normalize_momentum_config(cfg) == cfg


@pytest.mark.parametrize('key,value', [
    ('momentum_period', 0), ('momentum_period', '1.5'),
    ('momentum_ema_period', -1), ('momentum_ema_period', True),
    ('momentum_buy_positive', 'unknown'), ('momentum_sell_negative', None),
    ('momentum_active', 'unknown'),
])
def test_invalid_momentum_config_rejected(key, value):
    with pytest.raises(ValueError, match=key):
        _normalize_momentum_config({key: value})


def test_strategy_title_only_includes_enabled_momentum():
    assert _build_strategy_short_title_from_params({}) == 'BASE'
    assert _build_strategy_short_title_from_params({'momentum_active': 'False'}) == 'BASE'
    assert _build_strategy_short_title_from_params({'momentum_active': True, 'rsi': True}) == 'RSI+MOM'


@pytest.mark.parametrize('config', [{}, {
    'momentum_active': True, 'momentum_period': 21, 'momentum_ema_period': 7,
    'momentum_buy_positive': 'signal', 'momentum_global_ascending': 'True',
}])
def test_template_matches_all_config_keys(config):
    path = Path(__file__).resolve().parents[2] / 'scenarios' / 'BacktestWeb' / 'templates'
    template = Environment(loader=FileSystemLoader(path), autoescape=True).get_template('_tab_momentum.html')
    html = template.render(config=config)
    expected = _normalize_momentum_config(config)
    names = re.findall(r'name="(momentum_[^"]+)"', html)
    assert sorted(names) == sorted(expected)
    for key in MOMENTUM_BOOLEAN_FIELDS:
        field = re.search(r'<input[^>]*name="' + key + r'"[^>]*>', html).group()
        assert ('checked' in field) == (expected[key] == 'True')
    for key in ('momentum_period', 'momentum_ema_period'):
        field = re.search(r'<input[^>]*name="' + key + r'"[^>]*>', html).group()
        assert f'value="{expected[key]}"' in field
    for key, value in expected.items():
        if key.startswith(('momentum_buy_', 'momentum_sell_')):
            field = re.search(r'<select[^>]*name="' + key + r'"[^>]*>(.*?)</select>', html, re.S).group(1)
            assert re.search(r'value="' + value + r'"\s+selected', field)
