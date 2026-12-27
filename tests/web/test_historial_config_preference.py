from pathlib import Path

import pytest

from scenarios.BacktestWeb.routes.config_helpers import _build_config_params_from_form_data


def test_default_historial_is_ten():
    result = _build_config_params_from_form_data({}, [])
    assert result["tandas_historial_max"] == 10


@pytest.mark.parametrize("n", range(1, 11))
def test_historial_accepts_limits(n):
    result = _build_config_params_from_form_data({"tandas_historial_max": str(n)}, [])
    assert result["tandas_historial_max"] == n


@pytest.mark.parametrize("bad", ["0", "11", "1.5", "foo", "-1", ""])
def test_historial_rejects_invalid_limits(bad):
    with pytest.raises(ValueError, match="entre 1 y 10"):
        _build_config_params_from_form_data({"tandas_historial_max": bad}, [])


def test_historial_template_keeps_actions_and_count():
    template = (Path(__file__).resolve().parents[2] / "scenarios" / "BacktestWeb" / "templates" / "_tab_historial.html").read_text(encoding="utf-8")
    assert 'aria-label="Activos con resultados:' in template
    assert "verConfiguracion(" in template
    assert "main.export_tanda" in template
    assert "confirmDelete(" in template
    assert "datos.ultima_operacion_fecha" not in template
    assert "hist_date(value, r.intervalo" in template
    assert "data-history-column" in template


def test_execution_model_selected_and_runtime_metadata_not_user_config():
    result = _build_config_params_from_form_data({
        'execution_model': 'close_close', '_execution_state': 'fake',
        'execution_model_version': 'fake', '_history_metrics': 'fake', '_history_indicators': 'fake',
    }, [])
    assert result['execution_model'] == 'close_close'
    assert '_execution_state' not in result and 'execution_model_version' not in result
    assert '_history_metrics' not in result and '_history_indicators' not in result
    assert _build_config_params_from_form_data({}, [])['execution_model'] == 'close_open'
    with pytest.raises(ValueError, match='Modelo de ejecucion'):
        _build_config_params_from_form_data({'execution_model': 'invalid'}, [])
