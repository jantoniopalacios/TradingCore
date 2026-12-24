# trading_engine/utils/Data_download.py

"""
Descripción : Contiene funciones generales diseñadas para la descarga y gestión de datos 
históricos (OHLCV) y datos fundamentales.

Esta versión utiliza un rango de fechas fijo (start_date, end_date) y una gestión de caché 
simplificada para los datos OHLCV, guardando la totalidad de la historia solicitada.
"""

import os
import re
import shutil
import pandas as pd
from datetime import datetime
import time 
from pathlib import Path 
import logging

import yfinance as yf
import numpy as np

# Se asume que las librerías de AlphaVantage están instaladas
from alpha_vantage.timeseries import TimeSeries
from alpha_vantage.fundamentaldata import FundamentalData

# Se necesita la constante para las columnas del histórico para la carga
try:
    from trading_engine.core.constants import COLUMNAS_OHLCV 
except ImportError:
    # Definición de fallback si la constante no existe
    COLUMNAS_OHLCV = ["Open", "High", "Low", "Close", "Volume", "Adj Close"] 

# Importar motor de base de datos para posibles usos futuros
from trading_engine.core.database_pg import engine_pg

logger = logging.getLogger(__name__)


def update_normalized_fundamentals_if_enabled(
    enabled: bool,
    symbols: list[str],
    fundamentals_path: Path,
) -> list:
    if not enabled:
        return []
    return update_normalized_fundamentals(symbols, fundamentals_path)


def update_normalized_fundamentals(
    symbols: list[str],
    fundamentals_path: Path,
) -> list:
    """Actualiza la caché normalizada sin sustituir el flujo fundamental legado."""
    from trading_engine.fundamentals.bootstrap import (
        AlphaVantageBootstrapper,
        BootstrapStateStore,
    )
    from trading_engine.fundamentals.providers.alpha_vantage import (
        AlphaVantageFundamentalProvider,
    )
    from trading_engine.fundamentals.providers.yahoo import YahooFundamentalProvider
    from trading_engine.fundamentals.service import FundamentalService
    from trading_engine.fundamentals.store import FundamentalStore
    from trading_engine.fundamentals.updater import FundamentalUpdater

    requested_symbols = list(symbols)
    folder_path = Path(fundamentals_path)

    try:
        store = FundamentalStore(folder_path)
        yahoo_provider = YahooFundamentalProvider()
        updater = FundamentalUpdater(store, yahoo_provider)
        alpha_vantage_provider = AlphaVantageFundamentalProvider()
        state_store = BootstrapStateStore(folder_path / "bootstrap_state.json")
        bootstrapper = AlphaVantageBootstrapper(
            store=store,
            provider=alpha_vantage_provider,
            state_store=state_store,
        )
        service = FundamentalService(store, updater, bootstrapper)
        results = service.update_for_symbols(
            requested_symbols,
            bootstrap_missing=bool(os.getenv("ALPHA_VANTAGE_KEY")),
        )
    except Exception:
        logger.exception(
            "Error en la actualización fundamental normalizada; "
            "se continuará con el flujo compatible."
        )
        return []

    for result in results:
        log_method = (
            logger.warning
            if result.yahoo_status == "error"
            or result.bootstrap_status in {"error", "quota_blocked"}
            else logger.info
        )
        log_method(
            "Fundamentales %s | Yahoo=%s | bootstrap=%s | periodos=%s | proveedores=%s",
            result.symbol,
            result.yahoo_status,
            result.bootstrap_status,
            result.unique_fiscal_periods,
            ", ".join(result.providers) or "ninguno",
        )
        if result.message:
            logger.warning("Fundamentales %s: %s", result.symbol, result.message)

    return results


def load_fundamental_data_with_fallback(
    simbolos_df: pd.DataFrame,
    api_key_av: str,
    fundamentals_path: Path,
) -> pd.DataFrame:
    """Prefiere EPS normalizado y conserva la descarga/caché fundamental legada como fallback."""
    from trading_engine.fundamentals.legacy_adapter import (
        build_legacy_eps_dataframe,
    )

    symbols = list(
        dict.fromkeys(
            str(symbol).strip().upper()
            for symbol in simbolos_df["Symbol"].tolist()
            if pd.notna(symbol) and str(symbol).strip()
        )
    )
    normalized_data = pd.DataFrame(
        columns=["Symbol", "fiscalDateEnding", "reportedDate", "Diluted EPS"]
    )
    try:
        update_normalized_fundamentals_if_enabled(
            True,
            symbols,
            fundamentals_path,
        )
        normalized_data = build_legacy_eps_dataframe(
            symbols,
            fundamentals_path,
        )
        requested_set = {str(symbol).strip().upper() for symbol in symbols}
        covered_set = {
            str(symbol).strip().upper()
            for symbol in normalized_data["Symbol"].dropna()
        }
    except Exception:
        logger.exception(
            "No se pudieron preparar fundamentales normalizados; "
            "se usará el mecanismo fundamental legado para todos los símbolos."
        )
        requested_set = set(symbols)
        covered_set = set()

    if requested_set.issubset(covered_set):
        logger.info(
            "Usando fundamentales EPS normalizados para %s símbolos.",
            normalized_data["Symbol"].nunique(),
        )
        return normalized_data

    missing_symbols = [symbol for symbol in symbols if symbol not in covered_set]
    missing_symbols_df = pd.DataFrame({"Symbol": missing_symbols})
    legacy_path = Path(fundamentals_path).parent / "Fundamentals_Legacy"
    logger.info(
        "Usando fallback legacy para %s de %s símbolos sin EPS normalizado utilizable.",
        len(missing_symbols),
        len(symbols),
    )
    legacy_data = manage_fundamental_data(
        missing_symbols_df,
        api_key_av,
        legacy_path,
    )

    if legacy_data is None or legacy_data.empty:
        return normalized_data
    if normalized_data.empty:
        return legacy_data

    legacy_data = legacy_data.copy()
    if (
        "fiscalDateEnding" not in legacy_data.columns
        and legacy_data.index.name == "fiscalDateEnding"
    ):
        legacy_data = legacy_data.reset_index()

    combined = pd.concat(
        [normalized_data, legacy_data],
        ignore_index=True,
        sort=False,
    )
    if {"Symbol", "fiscalDateEnding"}.issubset(combined.columns):
        combined["Symbol"] = combined["Symbol"].astype("string").str.strip().str.upper()
        combined["fiscalDateEnding"] = pd.to_datetime(
            combined["fiscalDateEnding"], errors="coerce"
        )
        valid_keys = combined["Symbol"].notna() & combined["fiscalDateEnding"].notna()
        duplicate_indexes = combined.loc[valid_keys].index[
            combined.loc[valid_keys].duplicated(
                ["Symbol", "fiscalDateEnding"], keep="first"
            )
        ]
        combined = combined.drop(index=duplicate_indexes).reset_index(drop=True)

    return combined


def _load_cached_ohlcv(csv_path: Path) -> pd.DataFrame:
    data = pd.read_csv(csv_path, index_col='Date', parse_dates=True)
    data.index = pd.to_datetime(data.index)
    if hasattr(data.index, 'tz') and data.index.tz is not None:
        data.index = data.index.tz_localize(None)
    return data


def _normalize_downloaded_ohlcv(data: pd.DataFrame, symbol: str) -> pd.DataFrame:
    normalized = data.copy()
    normalized.index.name = 'Date'
    if hasattr(normalized.index, 'tz') and normalized.index.tz is not None:
        normalized.index = normalized.index.tz_localize(None)
    normalized["Symbol"] = symbol
    return normalized


def _is_degraded_download(
    downloaded_data: pd.DataFrame,
    cached_data: pd.DataFrame,
    start_dt: datetime | None,
) -> tuple[bool, str]:
    if cached_data.empty or downloaded_data.empty:
        return False, ""

    cached_rows = len(cached_data)
    downloaded_rows = len(downloaded_data)
    cached_min = cached_data.index.min()
    downloaded_min = downloaded_data.index.min()

    if start_dt is not None and cached_min <= start_dt and downloaded_min > start_dt:
        return True, (
            f"la descarga empieza en {downloaded_min:%Y-%m-%d} y la caché previa cubría "
            f"desde {cached_min:%Y-%m-%d}"
        )

    if cached_rows >= 50 and downloaded_rows < max(20, int(cached_rows * 0.25)):
        return True, (
            f"la descarga solo trae {downloaded_rows} velas frente a {cached_rows} en la caché previa"
        )

    return False, ""


def _is_not_better_or_updated_download(
    downloaded_data: pd.DataFrame,
    cached_data: pd.DataFrame,
) -> tuple[bool, str]:
    if cached_data.empty or downloaded_data.empty:
        return False, ""

    cached_rows = len(cached_data)
    downloaded_rows = len(downloaded_data)
    cached_min = cached_data.index.min()
    cached_max = cached_data.index.max()
    downloaded_min = downloaded_data.index.min()
    downloaded_max = downloaded_data.index.max()

    if downloaded_max < cached_max:
        return True, (
            f"la descarga llega hasta {downloaded_max:%Y-%m-%d} y la caché ya cubre "
            f"hasta {cached_max:%Y-%m-%d}"
        )

    if (
        downloaded_max == cached_max
        and downloaded_min >= cached_min
        and downloaded_rows <= cached_rows
    ):
        return True, (
            f"la descarga no mejora la cobertura existente ({downloaded_rows} velas, "
            f"desde {downloaded_min:%Y-%m-%d} hasta {downloaded_max:%Y-%m-%d}) frente a "
            f"la caché ({cached_rows} velas, desde {cached_min:%Y-%m-%d} hasta {cached_max:%Y-%m-%d})"
        )

    return False, ""


def _valid_daily_candle(data, cutoff):
    """Comprueba que la fecha objetivo tiene una única vela OHLCV utilizable."""
    if data.empty:
        return False
    rows = data.loc[data.index == pd.Timestamp(cutoff.date())]
    columns = ['Open', 'High', 'Low', 'Close', 'Volume']
    if len(rows) != 1 or not all(column in rows for column in columns):
        return False
    values = pd.to_numeric(rows.iloc[0][columns], errors='coerce')
    if not np.isfinite(values.to_numpy(dtype=float)).all():
        return False
    return (values['High'] >= max(values['Open'], values['Close'], values['Low'])
            and values['Low'] <= min(values['Open'], values['Close'])
            and values['Volume'] >= 0)


def _daily_cache_valid(data, cache_path, cutoff):
    """Reutiliza solo una vela objetivo cuya caché se escribió tras el corte."""
    return (_valid_daily_candle(data, cutoff)
            and cache_path.stat().st_mtime >= cutoff.timestamp())


# --------------------------------------------------------------------------------
# --- DESCARGA DE DATOS OHLCV (YAHOO FINANCE) - MODIFICADA ---
# --------------------------------------------------------------------------------

def descargar_datos_YF(
    simbolos_df: pd.DataFrame, 
    start_date: str | None,
    end_date: str | None,
    intervalo: str, 
    data_files_path: Path,
    *,
    daily_close_cutoff: datetime | None = None,
) -> pd.DataFrame:
    
    """
    Función : descargar_datos_YF

    Descripción : Descarga los datos históricos de cotización (OHLCV) obteniendo
    siempre el historial completo ('period=max') si la caché no está actualizada
    (no es del día de hoy). Luego recorta el rango de datos solicitado.

    Resumen de la Nueva Lógica
        La función ahora busca un archivo llamado ZTS_1d_MAX.csv.

        Si lo encuentra, comprueba su fecha de última modificación. Si la modificación no es la de hoy, se considera obsoleto
     y se fuerza una nueva descarga.

        Si se fuerza la descarga, se usa period='max' para obtener todo el historial disponible.

        El historial completo se guarda sobrescribiendo el archivo MAX.

        Finalmente, se carga o se usa el DataFrame completo (data_to_use) y se filtra con .loc[start_dt:end_dt] para devolver 
    al backtester solo el rango solicitado.

    Parámetros:
    - simbolos_df: DataFrame, con la columna 'Symbol'.
    - start_date: str, fecha de inicio del backtest (ej. '2020-01-01').
    - end_date: str, fecha de fin del backtest (ej. '2023-12-31').
    - intervalo: str, intervalo de los datos (ej. '1d').
    - data_files_path: Path, la ruta al directorio de caché para los datos OHLCV.

    Salida: Devuelve un dataframe consolidado con los datos de todos los valores.
    """
    data_dir = Path(data_files_path)
    data_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Usando directorio de caché OHLCV: {data_dir}")

    all_data = pd.DataFrame()
    download_diagnostics = []
    
    if (start_date is None) != (end_date is None):
        raise ValueError("start_date y end_date deben proporcionarse juntas o ambas omitirse.")
    start_dt = datetime.strptime(start_date, '%Y-%m-%d') if start_date else None
    end_dt = datetime.strptime(end_date, '%Y-%m-%d') if end_date else None
    if daily_close_cutoff is not None:
        if (intervalo != '1d' or daily_close_cutoff.tzinfo is None
                or daily_close_cutoff.utcoffset() is None
                or end_dt is None or end_dt.date() != daily_close_cutoff.date()
                or daily_close_cutoff > datetime.now(daily_close_cutoff.tzinfo)):
            raise ValueError('Corte diario inválido o futuro')

    # Yahoo Finance limita datos intradiarios (1m, 1h) a los últimos 730 días
    INTERVALOS_INTRADIARIOS = {'1m', '2m', '5m', '15m', '30m', '60m', '1h', '90m'}
    period_to_use = '730d' if intervalo in INTERVALOS_INTRADIARIOS else 'max'
    
    # 🎯 FECHA CLAVE: Hoy, sin tiempo, para comparación de frescura.
    today_date_str = datetime.now().strftime("%Y-%m-%d")

    for index, row in simbolos_df.iterrows():
        symbol = row["Symbol"]
        
        # 🎯 CAMBIO CLAVE 1: Nombre de archivo MAX
        csv_file_name_max = f"{symbol}_{intervalo}_MAX.csv"
        csv_file_path_max = data_dir / csv_file_name_max
        csv_file_path_backup = data_dir / f"{symbol}_{intervalo}_MAX.prev.csv"

        logger.info(f"--- Verificando caché para {symbol} ---")

        data_to_use = pd.DataFrame()
        needs_download = True
        cached_data = pd.DataFrame()
        cached_file = csv_file_path_max
        source_used = "none"
        
        # 1. Verificar si el archivo MAX existe y si está fresco (fecha de modificación = hoy)
        if csv_file_path_max.exists():
            mod_timestamp = os.path.getmtime(csv_file_path_max)
            mod_date_str = datetime.fromtimestamp(mod_timestamp).strftime("%Y-%m-%d")
            
            if mod_date_str == today_date_str or daily_close_cutoff is not None:
                logger.info(f"1. Caché MAX encontrada (Modificación: {mod_date_str}).")
                needs_download = False
                
                try:
                    cached_data = _load_cached_ohlcv(csv_file_path_max)
                    cached_file = csv_file_path_max
                    if not cached_data.empty and csv_file_path_backup.exists():
                        try:
                            backup_data = _load_cached_ohlcv(csv_file_path_backup)
                            degraded_cache, _ = _is_degraded_download(cached_data, backup_data, start_dt)
                            if degraded_cache:
                                logger.warning(f"↩️ La caché principal de {symbol} parece truncada; se reutiliza el respaldo previo.")
                                cached_data = backup_data
                                cached_file = csv_file_path_backup
                        except Exception as backup_err:
                            logger.warning(f"No se pudo validar el respaldo de caché para {symbol}: {backup_err}")
                    data_to_use = cached_data.copy()
                    if data_to_use.empty:
                        logger.warning(f"La caché MAX de {symbol} está vacía. Forzando descarga.")
                        needs_download = True
                    elif daily_close_cutoff is not None and not _daily_cache_valid(
                        data_to_use, cached_file, daily_close_cutoff
                    ):
                        logger.info(f"{symbol}: caché sin vela diaria validada tras el corte; actualizando.")
                        needs_download = True
                    else:
                        source_used = "cache_fresh"
                except Exception as e:
                    logger.error(f"Error al leer la caché MAX ({csv_file_name_max}): {e}. Forzando descarga.")
                    needs_download = True
            else:
                # El archivo existe pero no es de hoy
                logger.info(f"1. Caché MAX encontrada, pero está **obsoleta** (Modificación: {mod_date_str}).")
                needs_download = True
                try:
                    cached_data = _load_cached_ohlcv(csv_file_path_max)
                    if not cached_data.empty and csv_file_path_backup.exists():
                        try:
                            backup_data = _load_cached_ohlcv(csv_file_path_backup)
                            degraded_cache, _ = _is_degraded_download(cached_data, backup_data, start_dt)
                            if degraded_cache:
                                logger.warning(f"↩️ La caché obsoleta de {symbol} parece truncada; se reutiliza el respaldo previo.")
                                cached_data = backup_data
                        except Exception as backup_err:
                            logger.warning(f"No se pudo validar el respaldo de caché para {symbol}: {backup_err}")
                except Exception as e:
                    logger.warning(f"No se pudo leer la caché obsoleta de {symbol}: {e}")
        else:
            logger.info(f"1. Archivo de caché MAX no encontrado: {csv_file_name_max}.")
            needs_download = True

        # 2. Si se necesita descargar (Caché no existe o está obsoleta)
        if needs_download:
            # --- Limpieza de archivos obsoletos (Opcional, solo si el formato viejo persistiera) ---
            # Si se usaba el formato [HOY]_1d_SYMBOL.csv, esta limpieza no es estrictamente
            # necesaria si usamos el formato MAX, pero la mantengo para borrar el formato antiguo
            # y solo si falló la carga. Si solo usamos MAX, esta sección se simplifica mucho.
            # La voy a quitar para forzar el flujo MAX y simplificar.
            
            # --- Descarga y Sobrescritura ---
            # 🎯 CAMBIO CLAVE 2: Usar period='max' para obtener el historial completo
            logger.info(f"2. Descargando historial (period='{period_to_use}') para {symbol}...")
            try:
                downloaded_data = yf.download(
                    symbol,
                    period=period_to_use,
                    interval=intervalo,
                    multi_level_index=False,
                    rounding=4,
                )

                if downloaded_data.empty:
                    logger.warning(f"Advertencia: No se encontraron datos para {symbol}.")
                    if not cached_data.empty:
                        logger.warning(f"↩️ Se reutiliza la caché previa de {symbol} al no recibirse datos nuevos.")
                        data_to_use = cached_data.copy()
                        source_used = "cache_fallback_empty_download"
                    elif csv_file_path_backup.exists():
                        try:
                            data_to_use = _load_cached_ohlcv(csv_file_path_backup)
                            source_used = "backup_fallback_empty_download"
                            logger.warning(f"↩️ Se reutiliza la copia de respaldo para {symbol}.")
                        except Exception as backup_err:
                            logger.warning(f"No se pudo leer el respaldo de {symbol}: {backup_err}")
                    if data_to_use.empty:
                        download_diagnostics.append({
                            "symbol": symbol,
                            "source": "download_empty",
                            "status": "no_data",
                            "candle_count": 0,
                            **({"warning": f"Sin vela diaria verificable del {end_date}; activo omitido."}
                               if daily_close_cutoff is not None else {}),
                        })
                        continue
                else:
                    downloaded_data = _normalize_downloaded_ohlcv(downloaded_data, symbol)
                    degraded, degraded_reason = _is_degraded_download(downloaded_data, cached_data, start_dt)
                    if daily_close_cutoff is not None:
                        if not _valid_daily_candle(downloaded_data, daily_close_cutoff):
                            degraded, degraded_reason = True, "sin vela objetivo diaria válida"
                        elif not cached_data.empty and not cached_data.index.isin(downloaded_data.index).all():
                            # No sustituir un histórico previo por otro que pierde fechas.
                            degraded, degraded_reason = True, "la descarga pierde fechas del histórico previo"
                    if degraded and (not cached_data.empty or daily_close_cutoff is not None):
                        logger.warning(
                            f"⚠️ Descarga degradada para {symbol}; se conserva la caché previa porque {degraded_reason}."
                        )
                        data_to_use = cached_data.copy()
                        source_used = "cache_fallback_degraded_download"
                    else:
                        not_improved, not_improved_reason = _is_not_better_or_updated_download(downloaded_data, cached_data)
                        if (daily_close_cutoff is not None and not_improved
                                and downloaded_data.index.equals(cached_data.index)):
                            # Una vela parcial puede tener la misma fecha y número de filas
                            # que la definitiva. Aceptar la descarga posterior al corte,
                            # sin perder fechas ni degradar la cobertura.
                            not_improved = False
                        if not_improved and not cached_data.empty:
                            logger.warning(
                                f"⚠️ Descarga sin mejora para {symbol}; se conserva la caché previa y NO se sobrescribe porque {not_improved_reason}."
                            )
                            data_to_use = cached_data.copy()
                            source_used = "cache_fallback_not_improved_download"
                        else:
                            if (csv_file_path_max.exists() and not cached_data.empty
                                    and (daily_close_cutoff is None or cached_file == csv_file_path_max)):
                                try:
                                    shutil.copy2(csv_file_path_max, csv_file_path_backup)
                                except OSError as backup_copy_err:
                                    logger.warning(f"No se pudo actualizar el respaldo de caché para {symbol}: {backup_copy_err}")
                            downloaded_data.to_csv(csv_file_path_max)
                            logger.info(f"3. Descarga COMPLETA guardada/actualizada en {csv_file_path_max}")
                            data_to_use = downloaded_data
                            source_used = "download_fresh"

            except Exception as e:
                logger.error(f"Error al descargar datos para {symbol}: {e}")
                if not cached_data.empty:
                    logger.warning(f"↩️ Se reutiliza la caché previa de {symbol} tras el fallo de descarga.")
                    data_to_use = cached_data.copy()
                    source_used = "cache_fallback_download_error"
                elif csv_file_path_backup.exists():
                    try:
                        data_to_use = _load_cached_ohlcv(csv_file_path_backup)
                        source_used = "backup_fallback_download_error"
                        logger.warning(f"↩️ Se reutiliza la copia de respaldo para {symbol}.")
                    except Exception as backup_err:
                        logger.warning(f"No se pudo leer el respaldo de {symbol}: {backup_err}")
                if data_to_use.empty:
                    download_diagnostics.append({
                        "symbol": symbol,
                        "source": "download_error",
                        "status": "error",
                        "candle_count": 0,
                        **({"warning": f"Sin vela diaria verificable del {end_date}; activo omitido."}
                           if daily_close_cutoff is not None else {}),
                    })
                    continue
        
        # El modo diario no publica resultados con una vela objetivo sin verificar.
        # Una descarga fallida conserva la caché en disco, pero no la presenta como actual.
        if daily_close_cutoff is not None:
            if (source_used not in {"cache_fresh", "download_fresh"}
                    or not _valid_daily_candle(data_to_use, daily_close_cutoff)):
                available = data_to_use.loc[data_to_use.index <= end_dt] if not data_to_use.empty else data_to_use
                last_date = available.index.max().strftime('%Y-%m-%d') if not available.empty else None
                warning = f"No se acredita la vela diaria del {end_date} tras el corte; activo omitido."
                logger.warning("%s: %s Último dato disponible: %s", symbol, warning, last_date)
                download_diagnostics.append({
                    "symbol": symbol, "source": source_used, "status": "unverified_daily",
                    "candle_count": 0, "range_end": last_date, "warning": warning,
                })
                continue
            logger.info("%s: vela diaria objetivo verificada por fecha y corte (%s).", symbol, end_date)

        # 4. Recorte Final y Consolidación
        #    Incluye ventana de warm-up para que los indicadores estén estabilizados
        #    desde la fecha de análisis real (start_dt).
        if not data_to_use.empty:
            # Sin rango explícito se conserva todo el historial MAX para evaluación.
            final_data = (
                data_to_use.loc[start_dt:end_dt].copy()
                if start_dt is not None and end_dt is not None
                else data_to_use.copy()
            )
            
            if final_data.empty:
                logger.warning(
                    f"Advertencia: No hay datos en el rango [{start_date} - {end_date}]. "
                    f"Saltando {symbol}."
                )
                download_diagnostics.append({
                    "symbol": symbol,
                    "source": source_used,
                    "status": "out_of_range",
                    "candle_count": 0,
                })
                continue
            
            # Asegurar que solo se incluyan las columnas estándar antes de consolidar
            try:
                final_data = final_data[final_data.columns.intersection(COLUMNAS_OHLCV + ["Symbol"])]
            except Exception as e:
                 logger.warning(f"Fallo al filtrar columnas estándar para {symbol}: {e}")

            all_data = pd.concat([all_data, final_data], axis=0)
            diagnostic_row = {
                "symbol": symbol,
                "source": source_used,
                "status": "ok",
                "candle_count": len(final_data),
                "range_start": final_data.index.min().strftime('%Y-%m-%d'),
                "range_end": final_data.index.max().strftime('%Y-%m-%d'),
            }
            if source_used == "cache_fallback_degraded_download":
                diagnostic_row["warning"] = "Se conserva la caché previa porque la descarga nueva llegó truncada o con menos cobertura."
            elif source_used == "cache_fallback_not_improved_download":
                diagnostic_row["warning"] = "Se conserva la caché previa porque Yahoo no devolvió datos mejores ni más actualizados."
            elif source_used == "cache_fallback_empty_download":
                diagnostic_row["warning"] = "Se conserva la caché previa porque Yahoo no devolvió datos."
            elif source_used == "cache_fallback_download_error":
                diagnostic_row["warning"] = "Se conserva la caché previa porque la descarga falló."
            elif source_used == "backup_fallback_empty_download":
                diagnostic_row["warning"] = "Se usa la copia de respaldo porque Yahoo no devolvió datos y la caché principal no era utilizable."
            elif source_used == "backup_fallback_download_error":
                diagnostic_row["warning"] = "Se usa la copia de respaldo porque la descarga falló y la caché principal no era utilizable."

            download_diagnostics.append(diagnostic_row)

    logger.info("Descarga y gestión de caché OHLCV completada.")
    all_data.attrs['download_diagnostics'] = download_diagnostics
    return all_data


def load_or_download_full_ohlcv(
    symbols: list[str],
    intervalo: str = "1d",
    data_files_path: Path | None = None,
) -> pd.DataFrame:
    """Carga o descarga todo el histórico MAX usando la caché y defensas existentes."""
    if not symbols:
        return pd.DataFrame()
    if data_files_path is None:
        raise ValueError("data_files_path es obligatorio para cargar el histórico OHLCV.")

    symbols_df = pd.DataFrame({"Symbol": list(dict.fromkeys(symbols))})
    return descargar_datos_YF(
        symbols_df,
        start_date=None,
        end_date=None,
        intervalo=intervalo,
        data_files_path=Path(data_files_path),
    )

# --------------------------------------------------------------------------------
# --- ORQUESTACIÓN FUNDAMENTAL (SOLO ALPHAVANTAGE) ---
# --------------------------------------------------------------------------------

def manage_fundamental_data(
    simbolos_df: pd.DataFrame, 
    api_key_av: str,
    fundamentals_path: Path
) -> pd.DataFrame:
    """
    Función : manage_fundamental_data (Versión Optimizada)

    Orquesta la gestión de fundamentales con lógica de "Último Disponible":
    1. Busca cualquier archivo Q?_SYMBOL.csv existente.
    2. Si el archivo del trimestre actual no existe, intenta descargar/actualizar.
    3. Si la descarga falla (sin crédito), mantiene y usa el archivo del trimestre anterior.
    4. Progresivamente actualiza la caché conforme hay éxito en las descargas.
    """
    
    logger.info("======================================================")
    logger.info("===  ORQUESTACIÓN DE DATOS FUNDAMENTALES INICIADA  ===")
    logger.info("=======================================================")

    if not isinstance(simbolos_df, pd.DataFrame) or "Symbol" not in simbolos_df.columns:
        logger.error("Error: El DataFrame de símbolos es inválido.")
        return pd.DataFrame()
        
    symbols = simbolos_df["Symbol"].tolist()
    folder_path = Path(fundamentals_path)
    folder_path.mkdir(parents=True, exist_ok=True) 

    # Determinamos el trimestre "ideal" para hoy
    current_quarter = (datetime.now().month - 1) // 3 + 1
    
    # --- FASE 1: DETERMINAR NECESIDAD DE ACTUALIZACIÓN ---
    # Revisamos si todos los símbolos tienen ya el archivo del trimestre actual
    symbols_to_update = []
    for symbol in symbols:
        # Buscamos específicamente el archivo del trimestre actual
        target_file = folder_path / f"Q{current_quarter}_{symbol}.csv"
        
        if not target_file.exists():
            symbols_to_update.append(symbol)
    
    needs_download = len(symbols_to_update) > 0
    df_consolidated = pd.DataFrame()
    av_failed = False

    # --- FASE 2: EJECUTAR ACTUALIZACIÓN (Si falta algún Q actual) ---
    if needs_download:
        logger.info(f"-> Se detectaron {len(symbols_to_update)} símbolos que podrían actualizarse a Q{current_quarter}.")
        # Llamamos a la descarga (la función de descarga ya gestionará el fallback internamente)
        df_consolidated = download_fundamentals_AlphaV(api_key_av, simbolos_df, folder_path)
        
        if df_consolidated.empty and not simbolos_df.empty:
            av_failed = True
            logger.warning("-> La descarga de AV no devolvió datos nuevos. Activando Fallback sobre caché existente.")

    # --- FASE 3: CONSOLIDACIÓN FINAL (Carga de lo que haya en disco) ---
    # Si no hubo descarga o la descarga falló, recolectamos lo mejor que tengamos en disco
    if not needs_download or av_failed:
        logger.info("-> Consolidando datos desde la mejor caché disponible (Q actual o anteriores).")
        all_data_list = []
        
        for symbol in symbols:
            # Buscamos todos los archivos QX_SYMBOL.csv (Q1, Q2, Q3, Q4 y el especial Q0)
            existing_files = list(folder_path.glob(f"Q?_{symbol}.csv"))
            
            if not existing_files:
                logger.warning(f"No se encontró NINGUNA caché (ni antigua ni nueva) para {symbol}.")
                continue
                
            # Seleccionamos el mejor archivo disponible (el nombre más alto: Q4 > Q1, etc.)
            # Nota: Al ser cambio de año, Q4 de 2025 es "alfabéticamente" mayor que Q1 de 2026.
            best_file_path = max(existing_files) 
            
            # Evitamos cargar marcadores de fallo Q0 si hay otras opciones
            if 'Q0' in best_file_path.name and len(existing_files) > 1:
                existing_files = [f for f in existing_files if 'Q0' not in f.name]
                best_file_path = max(existing_files)

            try:
                data = pd.read_csv(best_file_path, sep=";")
                data['fiscalDateEnding'] = pd.to_datetime(data['fiscalDateEnding'], errors='coerce')
                data.set_index('fiscalDateEnding', inplace=True)
                all_data_list.append(data)
                logger.info(f"Cargado para backtest: {best_file_path.name} (Último disponible)")
            except Exception as e:
                logger.error(f"Error al cargar {best_file_path.name}: {e}")
                
        if all_data_list:
            df_consolidated = pd.concat(all_data_list, axis=0)
            df_consolidated = df_consolidated.loc[:, ~df_consolidated.columns.duplicated()] 
            df_consolidated = df_consolidated.sort_index()

    logger.info("========================================================")
    logger.info("===  ORQUESTACIÓN DE DATOS FUNDAMENTALES FINALIZADA  ===")
    logger.info("========================================================")
    
    return df_consolidated

def download_fundamentals_AlphaV(
    api_key: str, 
    simbolos_df: pd.DataFrame, 
    fundamentals_path: Path
):
    """
    Descarga datos de Alpha Vantage gestionando la caché de forma inteligente.
    Mantiene un solo archivo 'Q' por símbolo y usa el anterior si la API falla.
    """
    import time
    from datetime import datetime

    current_month = datetime.now().month
    current_quarter = (current_month - 1) // 3 + 1
    folder_path = Path(fundamentals_path)
    folder_path.mkdir(parents=True, exist_ok=True)
    
    all_data_list = [] 
    symbols = simbolos_df["Symbol"].tolist()

    try:
        # Inicialización de la API
        from alpha_vantage.fundamentaldata import FundamentalData
        fd = FundamentalData(key=api_key, output_format="pandas")
    except Exception as e:
        logger.error(f"Error al inicializar Alpha Vantage: {e}")
        return pd.DataFrame() 

    for symbol in symbols:
        # --- PASO 1: BÚSQUEDA ELÁSTICA EN CACHÉ ---
        # Buscamos cualquier archivo que empiece por Q (Q1, Q2, Q3, Q4 o Q0)
        archivos_encontrados = list(folder_path.glob(f"Q?_{symbol}.csv"))
        
        # Seleccionamos el que tenga el nombre "mayor" (ej: Q4 > Q1 alfabéticamente)
        file_path_latest = max(archivos_encontrados) if archivos_encontrados else None
        
        data = pd.DataFrame()
        needs_download = True

        # --- PASO 2: CARGA DEL PLAN B (Fallback) ---
        if file_path_latest:
            try:
                data = pd.read_csv(file_path_latest, sep=";", parse_dates=['fiscalDateEnding'])
                logger.info(f"Cargada caché previa para {symbol}: {file_path_latest.name}")
                
                # Si el archivo ya es del trimestre actual, no hace falta descargar
                if f"Q{current_quarter}" in file_path_latest.name:
                    logger.info(f"Caché de {symbol} al día (Q{current_quarter}). Saltando descarga.")
                    needs_download = False
            except Exception as e:
                logger.error(f"Error leyendo caché {file_path_latest.name}: {e}")
                data = pd.DataFrame() # Si falla, intentaremos descargar de cero

        # --- PASO 3: INTENTO DE DESCARGA ---
        if needs_download:
            logger.info(f"Intentando actualizar {symbol} al Q{current_quarter} via API...")
            try:
                # Descargas (mantenemos las 4 peticiones originales por ahora)
                balance_sheet, _ = fd.get_balance_sheet_quarterly(symbol)
                time.sleep(0.5) 
                income_statement, _ = fd.get_income_statement_quarterly(symbol)
                time.sleep(0.5)
                cash_flow, _ = fd.get_cash_flow_quarterly(symbol)
                time.sleep(0.5)
                earnings, _ = fd.get_earnings_quarterly(symbol)

                # Unión de datos
                new_data = pd.merge(balance_sheet, income_statement, on="fiscalDateEnding", how="outer")
                new_data = pd.merge(new_data, cash_flow, on="fiscalDateEnding", how="outer")
                new_data = pd.merge(new_data, earnings, on="fiscalDateEnding", how="outer")
                new_data["Symbol"] = symbol
                
                # Selección de columnas (tus columnas actuales)
                columnas_necesarias = [
                    "fiscalDateEnding", "Symbol", "totalRevenue", "ebit", "operatingCashflow",
                    "capitalExpenditures", "netIncome_x", "totalShareholderEquity", 
                    "totalLiabilities", "goodwill", "netIncome_y", "reportedEPS"
                ]
                new_data = new_data[new_data.columns.intersection(columnas_necesarias)]
                new_data = new_data.rename(columns={"netIncome_y": "Net Income", "reportedEPS": "Diluted EPS"})
                
                # --- PASO 4: GUARDADO NUEVO Y LIMPIEZA DEL VIEJO ---
                new_file_name = f"Q{current_quarter}_{symbol}.csv"
                new_file_path = folder_path / new_file_name
                
                new_data.to_csv(new_file_path, index=False, sep=";")
                logger.info(f"Archivo {new_file_name} guardado correctamente.")
                
                # Si la descarga funcionó, el "plan B" ya no hace falta
                # Borramos cualquier archivo Q antiguo que no sea el que acabamos de crear
                for old_file in archivos_encontrados:
                    if old_file != new_file_path and old_file.exists():
                        old_file.unlink() # Borra el archivo
                        logger.info(f"Eliminada caché antigua: {old_file.name}")
                
                # Actualizamos la variable data con los nuevos datos frescos
                data = new_data

            except Exception as e:
                # SI FALLA LA API: No borramos nada.
                if not data.empty:
                    logger.warning(f"API Falló para {symbol}. Usando caché {file_path_latest.name}. Motivo: {e}")
                else:
                    # Si no había ni caché ni API, creamos marcador Q0
                    logger.error(f"Sin caché ni API para {symbol}. Creando marcador Q0.")
                    q0_path = folder_path / f"Q0_{symbol}.csv"
                    pd.DataFrame({"fiscalDateEnding": [pd.NaT], "Symbol": [symbol]}).to_csv(q0_path, index=False, sep=";")

            # Delay para respetar el Rate Limit (ajusta según tu plan de AV)
            time.sleep(12) 

        # Añadir al listado final (venga de caché o de API)
        if not data.empty:
            all_data_list.append(data)

    # Consolidación final del DataFrame para el programa
    if all_data_list:
        df_final = pd.concat(all_data_list, axis=0)
        df_final['fiscalDateEnding'] = pd.to_datetime(df_final['fiscalDateEnding'], errors='coerce')
        df_final.dropna(subset=['fiscalDateEnding'], inplace=True)
        return df_final
    
    return pd.DataFrame()

def guardar_en_postgres(df, tabla_nombre):
    """
    Toma cualquier DataFrame (OHLCV o Fundamentales) y lo guarda 
    en PostgreSQL usando una política de 'Append' o 'Replace'.
    """
    if df is None or df.empty:
        logger.warning(f"No hay datos para guardar en la tabla {tabla_nombre}.")
        return

    # Limpieza de nombres de columnas para Postgres (minúsculas y sin espacios)
    df_copy = df.copy()
    if isinstance(df_copy.index, pd.DatetimeIndex):
        df_copy.reset_index(inplace=True)
        
    df_copy.columns = [c.replace(' ', '_').lower() for c in df_copy.columns]

    try:
        # Usamos method='multi' para que la inserción sea mucho más rápida
        df_copy.to_sql(tabla_nombre, con=engine_pg, if_exists='append', index=False, method='multi')
        logger.info(f"✅ Se han guardado {len(df_copy)} registros en la tabla '{tabla_nombre}' de PostgreSQL.")
    except Exception as e:
        logger.error(f"❌ Error al inyectar datos en Postgres: {e}")