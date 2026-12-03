"""FUND-01A: reconstruccion informativa de fundamentales para exportar trades.

Solo lee caches locales. No usa el store (su constructor crea directorios),
proveedores, Flask, SQL ni la logica de decision del backtest.
Las fechas de publicacion limitan la reconstruccion, pero las versiones
originales de EPS y de precios no estan acreditadas por las caches actuales.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from datetime import date, datetime, timezone
import json
import math
from pathlib import Path
import re

import numpy as np


METRIC_COLUMNS = (
    "EPS_Diluido", "LTM_EPS", "LTM_EPS_Pct", "PER", "PER_M5Y",
    "PER_vs_M5Y_Pct", "MoS", "Full_Ratio",
)
TRACE_COLUMNS = (
    "Fund_Fecha_Referencia", "Fund_Periodo_Fiscal", "Fund_Fecha_Publicacion",
    "Fund_Proveedor", "Fund_Origen", "Fund_Actualizado_UTC",
    "Fund_Antiguedad_Dias", "Fund_Estado", "Fund_Observaciones",
    "Fund_Reconstruido_UTC", "Fund_Proveedores_Calculo", "Fund_Contexto",
    "Fund_Precio_Referencia", "Fund_Fecha_Precio", "Fund_Fuente_Precio",
)
ENRICHMENT_COLUMNS = METRIC_COLUMNS + TRACE_COLUMNS
EXPORT_COLUMNS = METRIC_COLUMNS + (
    "Fund_Fecha_Publicacion", "Fund_Proveedor", "Fund_Antiguedad_Dias",
    "Fund_Estado", "Fund_Observaciones", "Fund_Precio_Referencia",
    "Fund_Fecha_Precio",
)

# Aproximaciones conservadoras mientras no exista calendario fiscal por emisor.
QUARTER_GAP_MIN_DAYS = 70
QUARTER_GAP_MAX_DAYS = 110
MAX_PRICE_AGE_DAYS = 7

_EPS_FIELDS = {
    "symbol", "fiscal_date", "reported_date", "metric", "value",
    "provider", "source_type", "updated_at",
}
_PRICE_FIELDS = {"Date", "Close", "Symbol"}
_SOURCE_TYPES = {
    "alpha_vantage": "earnings_reported_eps",
    "yahoo": "income_stmt_diluted_eps+earnings_dates_reported_date",
}


class _SourceError(ValueError):
    """Error controlado de fuente, sin publicar rutas privadas."""


def _calendar_date(raw: object) -> date | None:
    # Conservar el dia de calendario de la etiqueta, no convertirlo a UTC.
    text = str(raw).strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}(?:$|[ T])", text):
        return None
    try:
        if len(text) == 10:
            return date.fromisoformat(text)
        return datetime.fromisoformat(text).date()
    except (ValueError, OverflowError):
        return None


def _updated_utc(raw: str) -> str | None:
    text = raw.strip()
    if _calendar_date(text) is None:
        return None
    if len(text) == 10:
        # FundamentalStore serializa tambien updated_at con precision de dia.
        # No inventar la hora de la actualizacion.
        return text
    try:
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError):
        return None


def _finite(raw: object) -> float | None:
    try:
        value = float(raw)
    except (ValueError, TypeError, OverflowError):
        return None
    return value if math.isfinite(value) else None


def _rounded(value: float) -> float | None:
    # Mismo redondeo a dos decimales que las series pandas del calculo vigente.
    with np.errstate(over="ignore", invalid="ignore"):
        result = float(np.round(value, 2))
    return result if math.isfinite(result) else None


def _ratio(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return _rounded(numerator / denominator)


def _positive_per(price: float, ltm: float | None) -> float | None:
    if ltm is None or ltm <= 0:
        return None
    value = _ratio(price, ltm)
    return value if value is not None and value > 0 else None


def _per_missing_reason(ltm: float | None, price_reason: str) -> str:
    if ltm is None:
        return "LTM_NO_DISPONIBLE"
    if ltm <= 0:
        return "LTM_NO_POSITIVO"
    return price_reason or "PER_INVALIDO"


def _sum_eps(values: list[float]) -> float | None:
    try:
        return _rounded(math.fsum(values))
    except (OverflowError, ValueError):
        return None


def _safe_symbol(raw: object) -> str | None:
    # No normalizar a otro instrumento. Evitar rutas absolutas, traversal y ADS.
    if not isinstance(raw, str) or not re.fullmatch(r"[A-Za-z0-9^=_.-]{1,80}", raw):
        return None
    if ".." in raw or raw.startswith(".") or raw.endswith("."):
        return None
    if re.fullmatch(r"(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?", raw):
        return None
    return raw


def _read_rows(root: Path, filename: str, separator: str, required: set[str]):
    path = root / filename
    if path.resolve().parent != root.resolve():
        raise _SourceError("RUTA_FUERA_DE_CACHE")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=separator, strict=True)
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)):
            raise _SourceError("COLUMNAS_DUPLICADAS")
        if not required.issubset(fields):
            raise _SourceError("COLUMNAS_REQUERIDAS_AUSENTES")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise _SourceError("FILA_CSV_MALFORMADA")
            yield row


@dataclass(frozen=True)
class _EPS:
    fiscal: date
    reported: date
    value: float
    provider: str
    origin: str
    updated: str

    def as_context(self) -> dict:
        return {
            "periodo_fiscal": self.fiscal.isoformat(),
            "publicacion": self.reported.isoformat(),
            "eps": self.value,
            "proveedor": self.provider,
            "origen": self.origin,
            "actualizado_utc": self.updated,
            "precision_actualizacion": "dia" if len(self.updated) == 10 else "timestamp",
        }


@dataclass(frozen=True)
class _EPSData:
    rows: tuple[_EPS, ...] = ()
    # Fecha declarada de publicacion (si existe), codigo de exclusion.
    issues: tuple[tuple[date | None, str], ...] = ()
    status: str = "OK"


@dataclass(frozen=True)
class _Price:
    day: date
    close: float

    def as_context(self) -> dict:
        return {"fecha": self.day.isoformat(), "cierre": self.close}


@dataclass(frozen=True)
class _Prices:
    dates: tuple[date, ...] = ()
    closes: tuple[float | None, ...] = ()
    status: str = "OK"
    invalid_dates: int = 0

    def find(self, day: date, *, inclusive: bool) -> tuple[_Price | None, str]:
        if self.status != "OK":
            return None, self.status
        index = (bisect_right if inclusive else bisect_left)(self.dates, day) - 1
        if index < 0:
            return None, "SIN_PRECIO_ANTERIOR"
        price_day = self.dates[index]
        if (day - price_day).days > MAX_PRICE_AGE_DAYS:
            return None, "PRECIO_DEMASIADO_ANTIGUO"
        close = self.closes[index]
        if close is None:
            return None, "PRECIO_INVALIDO_O_AMBIGUO"
        return _Price(price_day, close), ""


def _read_eps(root: Path, symbol: str) -> _EPSData:
    rows = []
    issues = []
    try:
        for row in _read_rows(root, f"{symbol}.csv", ";", _EPS_FIELDS):
            if row["symbol"] != symbol:
                raise _SourceError("SIMBOLO_NO_COINCIDE")
            if row["metric"] != "diluted_eps":
                continue
            fiscal = _calendar_date(row["fiscal_date"])
            reported = _calendar_date(row["reported_date"])
            updated = _updated_utc(row["updated_at"])
            value = _finite(row["value"])
            provider, origin = row["provider"], row["source_type"]
            if fiscal is None or reported is None:
                issues.append((reported, "FECHA_EPS_INVALIDA"))
            elif reported < fiscal:
                issues.append((reported, "PUBLICACION_ANTERIOR_AL_CIERRE"))
            elif updated is None or _calendar_date(updated) < reported:
                issues.append((reported, "ACTUALIZACION_EPS_INVALIDA"))
            elif value is None:
                issues.append((reported, "EPS_NO_FINITO"))
            elif _SOURCE_TYPES.get(provider) != origin or not origin:
                issues.append((reported, "ORIGEN_EPS_NO_RECONOCIDO"))
            else:
                rows.append(_EPS(fiscal, reported, value, provider, origin, updated))
    except FileNotFoundError:
        return _EPSData(status="SIN_ARCHIVO_EPS")
    except _SourceError as exc:
        return _EPSData(status=f"ERROR_EPS_{exc}")
    except (OSError, UnicodeError, csv.Error, RuntimeError):
        return _EPSData(status="ERROR_LECTURA_EPS")
    return _EPSData(tuple(rows), tuple(issues))


def _read_prices(root: Path, symbol: str) -> _Prices:
    closes: dict[date, float | None] = {}
    invalid_dates = 0
    try:
        for row in _read_rows(root, f"{symbol}_1d_MAX.csv", ",", _PRICE_FIELDS):
            if row["Symbol"] != symbol:
                raise _SourceError("SIMBOLO_NO_COINCIDE")
            day = _calendar_date(row["Date"])
            if day is None:
                invalid_dates += 1
                continue
            close = _finite(row["Close"])
            if day in closes or close is None or close <= 0:
                # No escoger arbitrariamente una de dos filas para el mismo dia.
                closes[day] = None
            else:
                closes[day] = close
    except FileNotFoundError:
        return _Prices(status="SIN_ARCHIVO_PRECIOS")
    except _SourceError as exc:
        return _Prices(status=f"ERROR_PRECIOS_{exc}")
    except (OSError, UnicodeError, csv.Error, RuntimeError):
        return _Prices(status="ERROR_LECTURA_PRECIOS")
    days = tuple(sorted(closes))
    return _Prices(days, tuple(closes[day] for day in days), invalid_dates=invalid_dates)


def _continuous_suffix(rows: list[_EPS]) -> list[_EPS]:
    """Serie consecutiva mas reciente, segun la aproximacion fiscal declarada."""
    start = len(rows) - 1
    while start > 0:
        gap = (rows[start].fiscal - rows[start - 1].fiscal).days
        if not QUARTER_GAP_MIN_DAYS <= gap <= QUARTER_GAP_MAX_DAYS:
            break
        start -= 1
    return rows[start:]


def _select_eps(data: _EPSData, cutoff: date, *, detailed: bool = True) -> tuple[list[_EPS], Counter, dict]:
    issues = Counter(code for reported, code in data.issues
                     if reported is None or reported < cutoff)
    by_period: dict[tuple[str, str, date], set[_EPS]] = defaultdict(set)
    for row in data.rows:
        if row.reported < cutoff:
            by_period[(row.provider, row.origin, row.fiscal)].add(row)

    by_source: dict[tuple[str, str], list[_EPS]] = defaultdict(list)
    by_fiscal: dict[date, list[_EPS]] = defaultdict(list)
    for (provider, origin, _), candidates in by_period.items():
        if len(candidates) != 1:
            issues["EPS_DUPLICADO_AMBIGUO"] += 1
            continue
        row = next(iter(candidates))
        by_source[(provider, origin)].append(row)
        by_fiscal[row.fiscal].append(row)

    if not by_source:
        return [], issues, {"candidatos": []}

    options = [_continuous_suffix(sorted(rows, key=lambda row: row.fiscal))
               for rows in by_source.values()]
    # Primero el ultimo periodo disponible; entre fuentes con ese periodo,
    # mayor continuidad. Desempate Yahoo, como en el adaptador vigente.
    # No completar huecos ni mezclar proveedores u origenes.
    options.sort(key=lambda rows: (rows[-1].fiscal, len(rows),
                                  rows[-1].provider == "yahoo"), reverse=True)
    chosen = options[0]
    relevant = chosen[-23:]
    conflicts = []
    conflict_count = 0
    for row in relevant:
        alternatives = by_fiscal[row.fiscal]
        if len({item.value for item in alternatives}) > 1:
            conflict_count += 1
            if detailed:
                conflicts.append({
                    "periodo_fiscal": row.fiscal.isoformat(),
                    "alternativas": [item.as_context() for item in sorted(
                        alternatives, key=lambda item: (item.provider, item.origin))],
                })
    if conflict_count:
        issues["CONFLICTO_EPS_ENTRE_PROVEEDORES"] = conflict_count
    equal_dates = sum(row.fiscal == row.reported for row in relevant)
    if equal_dates:
        issues["PUBLICACION_IGUAL_AL_CIERRE"] = equal_dates
    if not detailed:
        return chosen, issues, {}
    selection = {
        "regla": "ultimo_periodo_mayor_continuidad_desempate_yahoo_sin_mezcla",
        "candidatos": [{"proveedor": rows[-1].provider, "origen": rows[-1].origin,
                        "ultimo_periodo": rows[-1].fiscal.isoformat(),
                        "periodos_consecutivos": len(rows)} for rows in options],
        "conflictos": conflicts,
    }
    return chosen, issues, selection


class TradeEnricher:
    """Instancia por exportacion: carga cada simbolo una vez, sin escrituras.

    enrich(symbol, operation_date) devuelve 23 campos por defecto, o los 15
    campos de exportacion con detailed=False. Los ausentes son cadenas vacias.
    """

    def __init__(self, fundamentals_path: Path | str, prices_path: Path | str,
                 *, reconstructed_at: datetime | None = None, detailed: bool = True):
        self._detailed = detailed
        self.fundamentals_path = Path(fundamentals_path)
        self.prices_path = Path(prices_path)
        timestamp = reconstructed_at if reconstructed_at is not None else datetime.now(timezone.utc)
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("reconstructed_at requiere zona horaria")
        self.reconstructed_at = timestamp.astimezone(timezone.utc).isoformat()
        self._sources: dict[str, tuple[_EPSData, _Prices]] = {}
        self._results: dict[tuple[str, date], dict] = {}

    def enrich(self, symbol: str, operation_date: object) -> dict:
        cutoff = _calendar_date(operation_date)
        safe = _safe_symbol(symbol)
        if safe is None or cutoff is None:
            result = self._empty(cutoff)
            code = "SIMBOLO_INVALIDO" if safe is None else "FECHA_OPERACION_INVALIDA"
            return self._finish(result, {"motivo": code}, Counter({code: 1}),
                                {metric: code for metric in METRIC_COLUMNS}, error=True)
        key = (safe, cutoff)
        if key not in self._results:
            if safe not in self._sources:
                self._sources[safe] = (_read_eps(self.fundamentals_path, safe),
                                       _read_prices(self.prices_path, safe))
            self._results[key] = self._calculate(safe, cutoff, *self._sources[safe])
        # Evitar que una modificacion del consumidor contamine otra fila.
        return self._results[key].copy()

    def _empty(self, cutoff: date | None) -> dict:
        result = dict.fromkeys(ENRICHMENT_COLUMNS, "")
        result["Fund_Fecha_Referencia"] = cutoff.isoformat() if cutoff else ""
        result["Fund_Reconstruido_UTC"] = self.reconstructed_at
        return result

    def _finish(self, result: dict, context: dict, warnings: Counter,
                missing: dict, *, error: bool = False) -> dict:
        count = sum(result[metric] != "" for metric in METRIC_COLUMNS)
        result["Fund_Estado"] = (
            "RECONSTRUIDO_COMPLETO" if count == len(METRIC_COLUMNS) else
            "RECONSTRUIDO_PARCIAL" if count else "ERROR_FUENTE" if error else "SIN_DATOS"
        )
        # Avisos siempre visibles, incluso si las ocho metricas son calculables.
        warnings["VERSION_HISTORICA_EPS_NO_ACREDITADA"] += 1
        warnings["MONEDA_Y_BASE_POR_ACCION_NO_VERIFICADAS"] += 1
        warnings["AJUSTES_RETROSPECTIVOS_DE_PRECIOS_NO_VERIFICADOS"] += 1
        warnings["FECHA_OPERATIVA_NO_EQUIVALE_A_EJECUCION_VERIFICADA"] += 1
        if result["Fund_Proveedor"] == "alpha_vantage":
            warnings["REPORTED_EPS_NO_EQUIVALENCIA_DILUIDO_ACREDITADA"] += 1
        elif result["Fund_Proveedor"] == "yahoo":
            warnings["PUBLICACION_YAHOO_ASOCIADA_POR_HEURISTICA"] += 1
        if self._detailed:
            context.update({
                "version_contrato": 1,
                "fecha_referencia": result["Fund_Fecha_Referencia"],
                "reconstruido_utc": self.reconstructed_at,
                "reconstruccion_no_point_in_time": True,
                "politica_publicacion": "estrictamente_anterior_al_dia_operativo",
                "politica_precio_operativo": "cierre_estrictamente_anterior_al_dia_operativo",
                "politica_precio_trimestral": "cierre_en_fecha_fiscal_o_anterior",
                "max_antiguedad_precio_dias": MAX_PRICE_AGE_DAYS,
                "continuidad_fiscal_aproximada_dias": [QUARTER_GAP_MIN_DAYS, QUARTER_GAP_MAX_DAYS],
                "advertencias": dict(sorted(warnings.items())),
                "metricas_ausentes": missing,
            })
        result["Fund_Observaciones"] = " | ".join(
            [*sorted(warnings), *(f"{metric}:{reason}" for metric, reason in missing.items())]
        )
        if self._detailed:
            result["Fund_Contexto"] = json.dumps(context, ensure_ascii=False,
                                                 sort_keys=True, allow_nan=False, separators=(",", ":"))
            return result
        return {column: result[column] for column in EXPORT_COLUMNS}

    def _calculate(self, symbol: str, cutoff: date, eps: _EPSData, prices: _Prices) -> dict:
        result = self._empty(cutoff)
        series, warnings, selection = _select_eps(eps, cutoff, detailed=self._detailed)
        if eps.status != "OK":
            warnings[eps.status] += 1
        if prices.status != "OK":
            warnings[prices.status] += 1
        if prices.invalid_dates:
            warnings["FECHA_PRECIO_INVALIDA"] += prices.invalid_dates
        context = {
            "simbolo": symbol,
            "archivo_eps": f"{symbol}.csv",
            "archivo_precios": f"{symbol}_1d_MAX.csv",
            "estado_fuente_eps": eps.status,
            "estado_fuente_precios": prices.status,
            "seleccion_eps": selection,
            "registros_eps": [], "per_trimestrales": [],
            "dependencias_eps": {},
        } if self._detailed else {}
        if not series:
            reason = eps.status if eps.status != "OK" else "SIN_EPS_PUBLICADO_UTILIZABLE"
            return self._finish(result, context, warnings,
                                {metric: reason for metric in METRIC_COLUMNS},
                                error=eps.status.startswith("ERROR") or prices.status.startswith("ERROR"))

        latest = series[-1]
        result.update({
            "EPS_Diluido": latest.value,
            "Fund_Periodo_Fiscal": latest.fiscal.isoformat(),
            "Fund_Fecha_Publicacion": latest.reported.isoformat(),
            "Fund_Proveedor": latest.provider,
            "Fund_Origen": latest.origin,
            "Fund_Actualizado_UTC": latest.updated,
            "Fund_Antiguedad_Dias": (cutoff - latest.reported).days,
            "Fund_Proveedores_Calculo": latest.provider,
        })
        age = result["Fund_Antiguedad_Dias"]
        if age > 365:
            warnings["EPS_MUY_DESACTUALIZADO"] += 1
        elif age > 180:
            warnings["EPS_DESACTUALIZADO"] += 1
        elif age > 120:
            warnings["EPS_POCO_RECIENTE"] += 1
        series = series[-23:]
        if self._detailed:
            context["registros_eps"] = [row.as_context() for row in series]
        dependencies = context.get("dependencias_eps", {})
        missing = {}

        def put(metric, value, periods, reason):
            if value is None:
                missing[metric] = reason
            else:
                result[metric] = value
                if self._detailed:
                    dependencies[metric] = [row.fiscal.isoformat() for row in periods]

        if self._detailed:
            dependencies["EPS_Diluido"] = [latest.fiscal.isoformat()]
        ltm = _sum_eps([row.value for row in series[-4:]]) if len(series) >= 4 else None
        put("LTM_EPS", ltm, series[-4:], "LTM_INVALIDO" if len(series) >= 4 else "MENOS_DE_4_TRIMESTRES_CONSECUTIVOS")
        previous = _sum_eps([row.value for row in series[-5:-1]]) if len(series) >= 5 else None
        growth = (_rounded(100 * (ltm / previous - 1))
                  if ltm is not None and previous not in (None, 0) else None)
        put("LTM_EPS_Pct", growth, series[-5:], "LTM_ANTERIOR_CERO_O_INVALIDO" if len(series) >= 5 else "MENOS_DE_5_TRIMESTRES_CONSECUTIVOS")

        reference_price, price_reason = prices.find(cutoff, inclusive=False)
        per = _positive_per(reference_price.close, ltm) if reference_price is not None else None
        put("PER", per, series[-4:], _per_missing_reason(ltm, price_reason))
        if per is not None:
            result.update({"Fund_Precio_Referencia": reference_price.close,
                           "Fund_Fecha_Precio": reference_price.day.isoformat(),
                           "Fund_Fuente_Precio": f"{symbol}_1d_MAX.csv:Close"})
            if self._detailed:
                context["precio_referencia"] = reference_price.as_context()

        quarterly_pers = []
        per_mean = None
        mean_reason = "MENOS_DE_23_TRIMESTRES_CONSECUTIVOS"
        if len(series) == 23:
            mean_reason = "PER_TRIMESTRAL_INVALIDO_O_AUSENTE"
            for i in range(3, 23):
                period = series[i].fiscal
                quarterly_ltm = _sum_eps([row.value for row in series[i-3:i+1]])
                price, reason = prices.find(period, inclusive=True)
                quarterly_per = _positive_per(price.close, quarterly_ltm) if price else None
                quarterly_pers.append(quarterly_per)
                if self._detailed:
                    context["per_trimestrales"].append({
                        "periodo_fiscal": period.isoformat(), "ltm_eps": quarterly_ltm,
                        "precio": price.as_context() if price else None, "per": quarterly_per,
                        "motivo_ausencia": _per_missing_reason(quarterly_ltm, reason) if quarterly_per is None else "",
                    })
            if all(value is not None for value in quarterly_pers):
                try:
                    per_mean = _rounded(math.fsum(quarterly_pers) / 20)
                except OverflowError:
                    per_mean = None
                if per_mean is not None and per_mean <= 0:
                    per_mean = None
        put("PER_M5Y", per_mean, series, mean_reason)
        deviation = (_rounded(100 * (per - per_mean) / per_mean)
                     if per is not None and per_mean is not None else None)
        put("PER_vs_M5Y_Pct", deviation, series, "PER_O_PER_M5Y_NO_UTILIZABLE")
        mos = (_rounded(growth - deviation) if growth is not None and deviation is not None else None)
        put("MoS", mos, series, "CRECIMIENTO_O_DESVIACION_NO_UTILIZABLE")
        full = (_ratio(mos, per) if mos is not None and per is not None else None)
        put("Full_Ratio", full, series, "MOS_O_PER_NO_UTILIZABLE")
        return self._finish(result, context, warnings, missing)
