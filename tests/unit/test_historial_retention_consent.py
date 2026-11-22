"""La autorizacion de borrado nunca se obtiene por defecto ni por snapshot."""

from pathlib import Path

import pytest

from scenarios.BacktestWeb.routes.config_helpers import _build_config_params_from_form_data


def test_sin_marcar_casilla_se_conserva_el_historial():
    cfg = _build_config_params_from_form_data({'tandas_historial_max': '10'}, [])
    assert cfg['tandas_historial_max'] == 10
    assert cfg['historial_retencion_autorizada'] == 'False'


def test_autorizacion_explicita():
    cfg = _build_config_params_from_form_data({
        'tandas_historial_max': '3', 'historial_retencion_autorizada': 'True',
    }, [])
    assert cfg['tandas_historial_max'] == 3
    assert cfg['historial_retencion_autorizada'] == 'True'


def test_autorizacion_invalida_se_rechaza():
    with pytest.raises(ValueError, match='Autorizacion'):
        _build_config_params_from_form_data({
            'tandas_historial_max': '10', 'historial_retencion_autorizada': 'random',
        }, [])


def test_los_snapshots_no_transportan_autorizacion():
    source = (Path(__file__).resolve().parents[2]
              / 'scenarios/BacktestWeb/routes/main_bp.py').read_text(encoding='utf8')
    assert "snapshot_config.pop('historial_retencion_autorizada', None)" in source
    assert "runtime_config['historial_retencion_autorizada'] = 'False'" in source
