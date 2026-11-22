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
    assert "r.ultima_operacion_fecha" in template
