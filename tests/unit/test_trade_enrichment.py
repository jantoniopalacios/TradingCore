"""Pruebas offline del contrato de enriquecimiento FUND-01A."""
from datetime import date, datetime, timedelta, timezone
import csv
import json
from pathlib import Path

import pandas as pd
import pytest

from trading_engine.fundamentals.trade_enrichment import (
    ENRICHMENT_COLUMNS, METRIC_COLUMNS, TradeEnricher,
)
from trading_engine.utils.Calculos_Financieros import calcular_fullratio_OHLCV


AV = "earnings_reported_eps"
YAHOO = "income_stmt_diluted_eps+earnings_dates_reported_date"
STAMP = datetime(2026, 12, 3, 10, tzinfo=timezone.utc)
EPS_COLUMNS = ["symbol", "fiscal_date", "reported_date", "metric", "value",
               "provider", "source_type", "updated_at"]
PRICE_COLUMNS = ["Date", "Close", "High", "Low", "Open", "Volume", "Symbol"]
QUARTERS = [item.date() for item in pd.date_range("2019-03-31", periods=23, freq="QE")]
CUTOFF = QUARTERS[-1] + timedelta(days=40)


def eps_row(fiscal, *, value=1.0, reported=None, symbol="ABC", provider="alpha_vantage",
            origin=None, updated="2026-11-30"):
    return {
        "symbol": symbol, "fiscal_date": fiscal.isoformat(),
        "reported_date": (fiscal + timedelta(days=30)).isoformat() if reported is None else reported,
        "metric": "diluted_eps", "value": value, "provider": provider,
        "source_type": origin if origin is not None else (AV if provider == "alpha_vantage" else YAHOO),
        "updated_at": updated,
    }


def price_row(day, close=80.0, symbol="ABC"):
    return dict(zip(PRICE_COLUMNS, [day.isoformat(), close, close, close, close, 100, symbol]))


def write_csv(path, columns, rows, sep):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, delimiter=sep)
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def caches(tmp_path):
    fundamental = tmp_path / "Fundamentals"
    fundamental.mkdir()
    return fundamental, tmp_path


def write_eps(caches, rows, symbol="ABC"):
    write_csv(caches[0] / f"{symbol}.csv", EPS_COLUMNS, rows, ";")


def write_prices(caches, rows, symbol="ABC"):
    write_csv(caches[1] / f"{symbol}_1d_MAX.csv", PRICE_COLUMNS, rows, ",")


def enrich(caches, cutoff=CUTOFF, symbol="ABC"):
    return TradeEnricher(*caches, reconstructed_at=STAMP).enrich(symbol, cutoff)


def context(result):
    return json.loads(result["Fund_Contexto"])


def full_fixture(caches):
    rows = [eps_row(day, value=2.0 if i == 22 else 1.0) for i, day in enumerate(QUARTERS)]
    prices = [price_row(day, 100 if i == 22 else 80) for i, day in enumerate(QUARTERS)]
    prices += [price_row(CUTOFF - timedelta(days=1), 50), price_row(CUTOFF, 999)]
    write_eps(caches, rows)
    write_prices(caches, prices)
    return rows, prices


def test_contract_complete_and_formulas_match_existing_calculation(caches):
    rows, prices = full_fixture(caches)
    result = enrich(caches)
    assert tuple(result) == ENRICHMENT_COLUMNS
    assert len(ENRICHMENT_COLUMNS) == 23
    assert len(set(ENRICHMENT_COLUMNS)) == 23
    assert result["Fund_Estado"] == "RECONSTRUIDO_COMPLETO"
    assert result["EPS_Diluido"] == 2
    assert result["LTM_EPS"] == 5
    assert result["LTM_EPS_Pct"] == 25
    assert result["PER"] == 10
    assert result["PER_M5Y"] == 20
    assert result["PER_vs_M5Y_Pct"] == -50
    assert result["MoS"] == 75
    assert result["Full_Ratio"] == 7.5
    assert result["Fund_Fecha_Precio"] == (CUTOFF - timedelta(days=1)).isoformat()
    assert result["Fund_Precio_Referencia"] == 50
    assert result["Fund_Reconstruido_UTC"] == STAMP.isoformat()
    info = context(result)
    assert info["reconstruccion_no_point_in_time"] is True
    assert len(info["registros_eps"]) == 23
    assert len(info["per_trimestrales"]) == 20
    assert len(info["dependencias_eps"]["PER_M5Y"]) == 23
    assert info["metricas_ausentes"] == {}
    assert info["registros_eps"][-1]["precision_actualizacion"] == "dia"
    assert "REPORTED_EPS_NO_EQUIVALENCIA_DILUIDO_ACREDITADA" in result["Fund_Observaciones"]
    # Comparar en la fecha del cierre usado, con un caso sin ambiguedad temporal.
    legacy_eps = pd.DataFrame(rows).rename(columns={"symbol": "Symbol", "fiscal_date": "fiscalDateEnding",
                                                     "reported_date": "reportedDate", "value": "Diluted EPS"})
    legacy_prices = pd.DataFrame(prices)
    legacy = calcular_fullratio_OHLCV(legacy_prices, legacy_eps)
    last = legacy.loc[pd.Timestamp(CUTOFF - timedelta(days=1))]
    for new, old in zip(METRIC_COLUMNS[1:], ["LTM EPS", "LTM EPS %", "PER", "PER M5Y",
                                              "% PER vs PER M5Y", "Margen de seguridad", "Full Ratio"]):
        assert result[new] == last[old]


@pytest.mark.parametrize("delay", [0, 1, 100])
def test_publication_same_day_or_future_excluded(caches, delay):
    fiscal = date(2025, 6, 30)
    cut = date(2025, 8, 1)
    rows = [eps_row(date(2025, 3, 31), value=1),
            eps_row(fiscal, value=999, reported=(cut + timedelta(days=delay)).isoformat())]
    write_eps(caches, rows)
    result = enrich(caches, cut)
    assert result["EPS_Diluido"] == 1
    assert result["Fund_Periodo_Fiscal"] == "2025-03-31"
    assert len(context(result)["registros_eps"]) == 1


def test_out_of_order_publication_does_not_fill_window(caches):
    rows = [eps_row(day) for day in QUARTERS[-5:]]
    rows[-3]["reported_date"] = (CUTOFF + timedelta(days=1)).isoformat()
    write_eps(caches, rows)
    result = enrich(caches)
    assert result["EPS_Diluido"] == 1
    assert result["LTM_EPS"] == ""
    assert result["LTM_EPS_Pct"] == ""


def test_appending_future_valid_rows_does_not_change_previous_result(caches):
    rows, prices = full_fixture(caches)
    before = enrich(caches)
    fiscal = QUARTERS[-1] + timedelta(days=91)
    rows.append(eps_row(fiscal, value=1000))
    # More recent provider with an overlapping period, but only published later.
    rows.append(eps_row(QUARTERS[-1], provider="yahoo", value=2000,
                        reported=(CUTOFF + timedelta(days=2)).isoformat()))
    prices.append(price_row(CUTOFF + timedelta(days=1), 123456))
    write_eps(caches, rows)
    write_prices(caches, prices)
    assert enrich(caches) == before


def test_anomalous_fiscal_publication_and_missing_dates(caches):
    fiscal = date(2025, 6, 30)
    write_eps(caches, [eps_row(date(2025, 3, 31), value=7),
                       eps_row(fiscal, reported="2025-06-27"),
                       eps_row(date(2025, 9, 30), reported="")])
    result = enrich(caches, date(2025, 11, 1))
    assert result["EPS_Diluido"] == 7
    assert "PUBLICACION_ANTERIOR_AL_CIERRE" in result["Fund_Observaciones"]
    assert "FECHA_EPS_INVALIDA" in result["Fund_Observaciones"]


def test_publication_equal_to_fiscal_allowed_later_with_warning(caches):
    fiscal = date(2025, 6, 30)
    write_eps(caches, [eps_row(fiscal, reported=fiscal.isoformat())])
    assert enrich(caches, fiscal)["EPS_Diluido"] == ""
    result = enrich(caches, fiscal + timedelta(days=1))
    assert result["EPS_Diluido"] == 1
    assert "PUBLICACION_IGUAL_AL_CIERRE" in result["Fund_Observaciones"]


def test_no_mix_and_conflicts_are_traced(caches):
    rows, prices = full_fixture(caches)
    rows.append(eps_row(QUARTERS[-1], provider="yahoo", value=99))
    write_eps(caches, rows)
    result = enrich(caches)
    assert result["Fund_Proveedor"] == "alpha_vantage"
    assert result["EPS_Diluido"] == 2
    assert result["PER_M5Y"] == 20
    assert "CONFLICTO_EPS_ENTRE_PROVEEDORES" in result["Fund_Observaciones"]
    info = context(result)["seleccion_eps"]
    assert {row["proveedor"] for row in info["conflictos"][0]["alternativas"]} == {"alpha_vantage", "yahoo"}
    assert {row["proveedor"] for row in context(result)["registros_eps"]} == {"alpha_vantage"}


def test_latest_provider_not_backfilled_by_other_provider(caches):
    rows = [eps_row(day) for day in QUARTERS[:-1]]
    rows.append(eps_row(QUARTERS[-1], provider="yahoo", value=2))
    write_eps(caches, rows)
    result = enrich(caches)
    assert result["EPS_Diluido"] == 2
    assert result["Fund_Proveedor"] == "yahoo"
    assert result["LTM_EPS"] == ""
    assert result["Fund_Proveedores_Calculo"] == "yahoo"


def test_provider_tie_is_deterministic(caches):
    day = QUARTERS[-1]
    write_eps(caches, [eps_row(day, value=1), eps_row(day, provider="yahoo", value=2)])
    assert enrich(caches)["Fund_Proveedor"] == "yahoo"


def test_discontinuous_quarters_not_bridged(caches):
    write_eps(caches, [eps_row(day) for day in QUARTERS if day != QUARTERS[-4]])
    result = enrich(caches)
    assert result["EPS_Diluido"] == 1
    assert result["LTM_EPS"] == ""
    assert result["PER_M5Y"] == ""


@pytest.mark.parametrize("n", [1, 3, 4, 5, 20, 22])
def test_depth_requirements(caches, n):
    write_eps(caches, [eps_row(day) for day in QUARTERS[-n:]])
    write_prices(caches, [price_row(CUTOFF - timedelta(days=1))])
    result = enrich(caches)
    assert (result["LTM_EPS"] != "") == (n >= 4)
    assert (result["LTM_EPS_Pct"] != "") == (n >= 5)
    assert result["PER_M5Y"] == ""


@pytest.mark.parametrize("eps", [-1, 0])
def test_negative_or_zero_eps_preserved_but_per_not_calculated(caches, eps):
    write_eps(caches, [eps_row(day, value=eps) for day in QUARTERS])
    write_prices(caches, [price_row(day) for day in QUARTERS] + [price_row(CUTOFF - timedelta(days=1))])
    result = enrich(caches)
    assert result["EPS_Diluido"] == eps
    assert result["LTM_EPS"] == eps * 4
    assert result["PER"] == ""
    assert result["PER_M5Y"] == ""
    assert result["Full_Ratio"] == ""
    if eps == 0:
        assert result["LTM_EPS_Pct"] == ""


def test_missing_prices_still_exports_eps(caches):
    write_eps(caches, [eps_row(day) for day in QUARTERS], symbol="ABC")
    result = enrich(caches)
    assert result["Fund_Estado"] == "RECONSTRUIDO_PARCIAL"
    assert result["LTM_EPS"] == 4
    assert result["LTM_EPS_Pct"] == 0
    assert result["PER"] == ""
    assert "SIN_ARCHIVO_PRECIOS" in result["Fund_Observaciones"]


def test_duplicate_price_header(caches):
    write_eps(caches, [eps_row(day) for day in QUARTERS])
    (caches[1] / "ABC_1d_MAX.csv").write_text("Date,Close,Close,Symbol\n2025-01-01,10,20,ABC\n")
    result = enrich(caches)
    assert result["Fund_Estado"] == "RECONSTRUIDO_PARCIAL"
    assert result["LTM_EPS"] == 4
    assert result["PER"] == ""
    assert context(result)["estado_fuente_precios"] == "ERROR_PRECIOS_COLUMNAS_DUPLICADAS"


@pytest.mark.parametrize("age", [8, 40, 1000])
def test_stale_price_not_extended(caches, age):
    write_eps(caches, [eps_row(day) for day in QUARTERS])
    write_prices(caches, [price_row(CUTOFF - timedelta(days=age)), price_row(CUTOFF)])
    result = enrich(caches)
    assert result["PER"] == ""
    assert "PRECIO_DEMASIADO_ANTIGUO" in result["Fund_Observaciones"]


def test_price_same_day_future_and_quarter_price_not_forward_filled(caches):
    rows, prices = full_fixture(caches)
    # Remove one historical quarterly close; subsequent day must not be used.
    missing = QUARTERS[3]
    prices = [row for row in prices if row["Date"] != missing.isoformat()]
    prices.append(price_row(missing + timedelta(days=1), 80))
    write_prices(caches, prices)
    result = enrich(caches)
    assert result["PER"] == 10
    assert result["PER_M5Y"] == ""
    assert context(result)["per_trimestrales"][0]["precio"] is None


def test_ambiguous_price_date_is_not_arbitrarily_selected(caches):
    write_eps(caches, [eps_row(day) for day in QUARTERS])
    day = CUTOFF - timedelta(days=1)
    write_prices(caches, [price_row(day, 10), price_row(day, 20)])
    result = enrich(caches)
    assert result["PER"] == ""
    assert "PRECIO_INVALIDO_O_AMBIGUO" in result["Fund_Observaciones"]


@pytest.mark.parametrize("bad", ["NaN", "inf", "-inf", "", "bad"])
def test_nonfinite_eps_never_in_output(caches, bad):
    write_eps(caches, [eps_row(QUARTERS[-1], value=bad)])
    result = enrich(caches)
    assert result["EPS_Diluido"] == ""
    assert result["Fund_Estado"] == "SIN_DATOS"
    assert "EPS_NO_FINITO" in result["Fund_Observaciones"]
    json.loads(result["Fund_Contexto"])


def test_missing_symbol_does_not_create_directories(tmp_path):
    missing = tmp_path / "not-created"
    result = enrich((missing, missing))
    assert result["Fund_Estado"] == "SIN_DATOS"
    assert all(result[metric] == "" for metric in METRIC_COLUMNS)
    assert not missing.exists()


@pytest.mark.parametrize("symbol", ["../ABC", "C:/ABC", "ABC:secret", "..", "CON", "A\\B"])
def test_invalid_symbol_cannot_read_other_paths(caches, symbol):
    result = enrich(caches, symbol=symbol)
    assert result["Fund_Estado"] == "ERROR_FUENTE"
    assert "SIMBOLO_INVALIDO" in result["Fund_Observaciones"]


def test_wrong_symbol_inside_file_rejected(caches):
    write_eps(caches, [eps_row(QUARTERS[-1], symbol="ABC.MC")])
    result = enrich(caches)
    assert result["Fund_Estado"] == "ERROR_FUENTE"
    assert "SIMBOLO_NO_COINCIDE" in result["Fund_Observaciones"]


def test_invalid_operational_date(caches):
    result = enrich(caches, "NaT")
    assert result["Fund_Estado"] == "ERROR_FUENTE"
    assert "FECHA_OPERACION_INVALIDA" in result["Fund_Observaciones"]


def test_exact_symbol_no_alias_lookup(caches):
    write_eps(caches, [eps_row(QUARTERS[-1], symbol="ABC.MC")], symbol="ABC.MC")
    assert enrich(caches, symbol="ABC")["Fund_Estado"] == "SIN_DATOS"
    assert enrich(caches, symbol="ABC.MC")["EPS_Diluido"] == 1


def test_reconstruction_is_read_only_and_cached_per_export(caches):
    full_fixture(caches)
    files = [caches[0] / "ABC.csv", caches[1] / "ABC_1d_MAX.csv"]
    before = {path: path.read_bytes() for path in files}
    service = TradeEnricher(*caches, reconstructed_at=STAMP)
    first = service.enrich("ABC", f"{CUTOFF} 09:00:00")
    assert all(path.read_bytes() == value for path, value in before.items())
    first["PER"] = 9999
    assert service.enrich("ABC", f"{CUTOFF} 16:00:00")["PER"] == 10
    # Same export keeps its loaded copy; new export sees the new cache.
    files[0].unlink()
    assert service.enrich("ABC", CUTOFF - timedelta(days=1))["LTM_EPS"] == 5
    assert enrich(caches)["Fund_Estado"] == "SIN_DATOS"


def test_zero_growth_and_full_ratio_not_confused_with_missing(caches):
    write_eps(caches, [eps_row(day) for day in QUARTERS])
    write_prices(caches, [price_row(day) for day in QUARTERS] + [price_row(CUTOFF - timedelta(days=1))])
    result = enrich(caches)
    assert result["Fund_Estado"] == "RECONSTRUIDO_COMPLETO"
    assert result["LTM_EPS_Pct"] == result["MoS"] == result["Full_Ratio"] == 0


@pytest.mark.parametrize("age,warning", [
    (120, None), (121, "EPS_POCO_RECIENTE"),
    (180, "EPS_POCO_RECIENTE"), (181, "EPS_DESACTUALIZADO"),
    (365, "EPS_DESACTUALIZADO"), (366, "EPS_MUY_DESACTUALIZADO"),
])
def test_eps_age_warning_boundaries(caches, age, warning):
    fiscal = QUARTERS[-1]
    published = fiscal + timedelta(days=30)
    write_eps(caches, [eps_row(fiscal)])
    result = enrich(caches, published + timedelta(days=age))
    assert result["EPS_Diluido"] == 1
    assert result["Fund_Antiguedad_Dias"] == age
    assert result["Fund_Estado"] == "RECONSTRUIDO_PARCIAL"
    flags = set(context(result)["advertencias"]) & {
        "EPS_POCO_RECIENTE", "EPS_DESACTUALIZADO", "EPS_MUY_DESACTUALIZADO"
    }
    assert flags == ({warning} if warning else set())


@pytest.mark.parametrize("values,price,expected", [
    ([1], None, "LTM_NO_DISPONIBLE"),
    ([0]*4, 80, "LTM_NO_POSITIVO"),
    ([-1]*4, 80, "LTM_NO_POSITIVO"),
    ([1]*4, None, "SIN_ARCHIVO_PRECIOS"),
    ([1]*4, 0.001, "PER_INVALIDO"),
])
def test_per_missing_reason(caches, values, price, expected):
    write_eps(caches, [eps_row(day, value=value) for day, value in zip(QUARTERS[-len(values):], values)])
    if price is not None:
        write_prices(caches, [price_row(CUTOFF - timedelta(days=1), price)])
    result = enrich(caches)
    assert result["PER"] == ""
    assert context(result)["metricas_ausentes"]["PER"] == expected


@pytest.mark.parametrize("has_eps", [False, True])
def test_price_source_error_state_priority(caches, has_eps):
    if has_eps:
        write_eps(caches, [eps_row(QUARTERS[-1])])
    (caches[1] / "ABC_1d_MAX.csv").write_text("Date,Close,Close,Symbol\n", encoding="utf-8")
    result = enrich(caches)
    assert result["Fund_Estado"] == ("RECONSTRUIDO_PARCIAL" if has_eps else "ERROR_FUENTE")
    assert "ERROR_PRECIOS_COLUMNAS_DUPLICADAS" in result["Fund_Observaciones"]


@pytest.mark.parametrize("case", ["complete", "partial", "missing", "error", "conflict", "invalid_symbol", "invalid_date"])
def test_export_mode_matches_full_projection_without_building_context(caches, monkeypatch, case):
    from trading_engine.fundamentals import trade_enrichment as module
    symbol, day = "ABC", CUTOFF
    if case in ("complete", "partial", "conflict"):
        rows, _ = full_fixture(caches)
        if case == "partial":
            (caches[1] / "ABC_1d_MAX.csv").unlink()
        if case == "conflict":
            rows.append(eps_row(QUARTERS[-1], value=99, provider="yahoo"))
            write_eps(caches, rows)
    elif case == "error":
        (caches[1] / "ABC_1d_MAX.csv").write_text("Date,Close,Close,Symbol\n", encoding="utf-8")
    elif case == "invalid_symbol":
        symbol = "../ABC"
    elif case == "invalid_date":
        day = "bad-date"
    reference = TradeEnricher(*caches, reconstructed_at=STAMP).enrich(symbol, day)

    def forbidden(*args, **kwargs):
        pytest.fail("Detailed context constructed in export mode")

    monkeypatch.setattr(module._EPS, "as_context", forbidden)
    monkeypatch.setattr(module._Price, "as_context", forbidden)
    monkeypatch.setattr(module.json, "dumps", forbidden)
    exporter = TradeEnricher(*caches, reconstructed_at=STAMP, detailed=False)
    actual = exporter.enrich(symbol, day)
    assert tuple(actual) == module.EXPORT_COLUMNS
    assert len(actual) == 15
    assert actual == {key: reference[key] for key in module.EXPORT_COLUMNS}
    assert exporter.enrich(symbol, day) == actual
    assert all("Fund_Contexto" not in value for value in exporter._results.values())
