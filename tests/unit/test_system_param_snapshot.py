from scenarios.BacktestWeb.system_param_snapshot import extract_system_parameters


class _FrameworkBase:
    @property
    def equity(self):
        return 1000

    def init(self):
        pass


class _Strategy(_FrameworkBase):
    cash = 10000
    rsi_period = 14
    intervalo = "1d"
    start_date = "2026-01-01"


def test_inherited_property_is_not_copied_to_config():
    params = extract_system_parameters(_Strategy)
    assert "equity" not in params
    assert "init" not in params
    assert params["cash"] == 10000
    assert params["rsi_period"] == 14


def test_inherited_framework_data_is_not_copied_to_config():
    class FrameworkData:
        pass

    class FrameworkBase:
        public_framework_data = FrameworkData()
        internal_data = type("_abc_data", (), {})()

    class Strategy(FrameworkBase):
        cash = 10000
        rsi_period = 14
        start_date = "2026-01-01"
        intervalo = "1d"

    params = extract_system_parameters(Strategy)
    assert "public_framework_data" not in params
    assert "internal_data" not in params
    assert params["cash"] == 10000


def test_declared_strategy_parameters_are_preserved_when_overriding_base():
    class FrameworkBase:
        rsi_period = 9

    class Strategy(FrameworkBase):
        rsi_period = 21

    assert extract_system_parameters(Strategy) == {"rsi_period": 21}


def test_internal_runtime_object_declared_on_system_is_not_a_parameter():
    class _abc_data:
        pass

    class Strategy:
        cash = 10000
        rsi_period = 14
        start_date = "2026-01-01"
        intervalo = "1d"
        ema_fast_series = _abc_data()

    params = extract_system_parameters(Strategy)
    assert "ema_fast_series" not in params
    assert params["cash"] == 10000
