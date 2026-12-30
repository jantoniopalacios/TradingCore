"""
Script orquestador del ESCENARIO WEB.
Optimizado con imports estructurados y gestión de rutas mediante Pathlib.
"""

# 1. Standard Library
import logging
import sys
import threading
import time
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

# 2. Third Party (Data & Viz)
import numpy as np
import pandas as pd
from bokeh.embed import file_html
from bokeh.resources import CDN
from flask import current_app

# 3. Gestión de Rutas (Inyectamos la raíz antes de los imports del motor)
script_path = Path(__file__).resolve()
project_root = script_path.parents[2]  # Sube a /TradingCore/

if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# 4. Imports del Motor (Ahora que sys.path es correcto)
try:
    from trading_engine.core.Backtest_Runner import run_multi_symbol_backtest 
    from trading_engine.utils.Data_download import (
        descargar_datos_YF,
        load_fundamental_data_with_fallback,
    )
    from trading_engine.utils.Calculos_Financieros import calcular_fullratio_OHLCV, generar_seleccion_activos
    from trading_engine.utils.utils_mail import send_email
    from trading_engine.core.constants import COLUMNAS_HISTORICO 
except ImportError as e:
    print(f"❌ ERROR CRÍTICO: Estructura 'trading_engine' no hallada: {e}", file=sys.stderr)
    sys.exit(1)

# 5. Imports Locales y Persistencia
from .database import db, Simbolo, Usuario
from .DBStore import save_backtest_batch
from .history_email import load_tracking_rows, render_tracking_report
from .historial_retention import (
    RETENCION_AUTOMATICA_ACTIVA, aplicar_conservacion,
    vista_previa_conservacion, validar_limite, retencion_autorizada,
)
from .configuracion import (
    BACKTESTING_BASE_DIR,
    cargar_y_asignar_configuracion,
    asignar_parametros_a_system,
    global_full_ratio_path,
)
from trading_engine.fundamentals.valuation_cache import migrate_legacy_valuation_cache
from .estrategia_system import System

# Configuración de Logger
logger = logging.getLogger("Ejecucion")

PREWARM_GRAPH_CACHE = False


def format_position_state(raw_value):
    value = str(raw_value or '').strip().lower()
    if value in {'compra', 'buy'} or 'compra' in value or 'buy' in value:
        return 'Dentro'
    if value in {'venta', 'sell'} or 'venta' in value or 'sell' in value:
        return 'Fuera'
    if value == 'act_sl':
        return 'Dentro (stop actualizado)'
    if value in {'', '-', 'none', 'nan'}:
        return '-'
    return str(raw_value)


def summarize_symbol_diagnostics(symbol_diagnostics):
    diagnostics = symbol_diagnostics if isinstance(symbol_diagnostics, list) else []
    requested_count = len(diagnostics)
    processed = [item for item in diagnostics if item.get('status') == 'processed']
    skipped = [item for item in diagnostics if item.get('status') != 'processed']

    skipped_items = []
    for item in skipped:
        symbol = item.get('symbol', 'N/A')
        message = str(item.get('message') or item.get('status') or 'Sin detalle').strip()
        skipped_items.append(f"{symbol} ({message})")

    summary_text = '; '.join(skipped_items)
    if len(summary_text) > 800:
        summary_text = summary_text[:797].rstrip(' ;') + '...'

    return {
        'requested_count': requested_count,
        'processed_count': len(processed),
        'skipped_count': len(skipped),
        'skipped_items': skipped_items,
        'summary_text': summary_text,
    }


def summarize_download_diagnostics(download_diagnostics):
    diagnostics = download_diagnostics if isinstance(download_diagnostics, list) else []
    warning_items = []
    for item in diagnostics:
        warning = str(item.get('warning') or '').strip()
        if not warning:
            continue
        symbol = item.get('symbol', 'N/A')
        range_end = item.get('range_end')
        if range_end:
            warning_items.append(f"{symbol} ({warning} Último dato utilizable: {range_end})")
        else:
            warning_items.append(f"{symbol} ({warning})")

    summary_text = '; '.join(warning_items)
    if len(summary_text) > 800:
        summary_text = summary_text[:797].rstrip(' ;') + '...'

    return {
        'warning_count': len(warning_items),
        'warning_items': warning_items,
        'summary_text': summary_text,
    }


def _col_values(df: pd.DataFrame, candidates, default=None):
    for c in candidates:
        if c in df.columns:
            return df[c].tolist()
    if default is None:
        return [None] * len(df)
    return [default] * len(df)


def _to_iso_list(values):
    out = []
    for v in values:
        try:
            ts = pd.to_datetime(v, errors='coerce')
            if pd.isna(ts):
                out.append(None)
            else:
                out.append(pd.Timestamp(ts).isoformat())
        except Exception:
            out.append(None)
    return out


def _to_num_list(values):
    out = []
    for v in values:
        try:
            if v is None or (isinstance(v, float) and not np.isfinite(v)):
                out.append(None)
            elif pd.isna(v):
                out.append(None)
            else:
                out.append(float(v))
        except Exception:
            out.append(None)
    return out


def _build_graph_snapshot_payload(symbol: str, intervalo: str, market_df: pd.DataFrame, bt_results) -> dict:
    market_df = market_df.copy() if isinstance(market_df, pd.DataFrame) else pd.DataFrame()
    if 'Symbol' in market_df.columns:
        market_df = market_df.drop(columns=['Symbol'])

    if isinstance(market_df.index, pd.RangeIndex):
        idx_values = _col_values(market_df, ['Date', 'Datetime', 'date', 'datetime'])
    else:
        idx_values = list(market_df.index)

    ohlcv = {
        'index': _to_iso_list(idx_values),
        'open': _to_num_list(_col_values(market_df, ['Open', 'open'])),
        'high': _to_num_list(_col_values(market_df, ['High', 'high'])),
        'low': _to_num_list(_col_values(market_df, ['Low', 'low'])),
        'close': _to_num_list(_col_values(market_df, ['Close', 'close'])),
        'volume': _to_num_list(_col_values(market_df, ['Volume', 'volume'], default=0.0)),
    }

    if bt_results is None:
        equity_df = None
        trades_df = None
    elif isinstance(bt_results, dict):
        equity_df = bt_results.get('_equity_curve')
        trades_df = bt_results.get('_trades')
    else:
        equity_df = getattr(bt_results, '_equity_curve', None)
        trades_df = getattr(bt_results, '_trades', None)

    if isinstance(equity_df, pd.DataFrame) and not equity_df.empty:
        eq_index = list(equity_df.index)
        equity = {
            'index': _to_iso_list(eq_index),
            'equity': _to_num_list(_col_values(equity_df, ['Equity', 'equity'])),
            'drawdown_pct': _to_num_list(_col_values(equity_df, ['DrawdownPct', 'Drawdown [%]', 'Drawdown'])),
        }
    else:
        equity = {'index': [], 'equity': [], 'drawdown_pct': []}

    if isinstance(trades_df, pd.DataFrame) and not trades_df.empty:
        trades = {
            'entry_time': _to_iso_list(_col_values(trades_df, ['EntryTime', 'Entry Time'])),
            'exit_time': _to_iso_list(_col_values(trades_df, ['ExitTime', 'Exit Time'])),
            'entry_price': _to_num_list(_col_values(trades_df, ['EntryPrice', 'Entry Price'])),
            'exit_price': _to_num_list(_col_values(trades_df, ['ExitPrice', 'Exit Price'])),
            'size': _to_num_list(_col_values(trades_df, ['Size', 'size'], default=0.0)),
            'pnl': _to_num_list(_col_values(trades_df, ['PnL', 'pnl'], default=0.0)),
        }
    else:
        trades = {
            'entry_time': [],
            'exit_time': [],
            'entry_price': [],
            'exit_price': [],
            'size': [],
            'pnl': [],
        }

    return {
        'version': 1,
        'symbol': str(symbol),
        'intervalo': str(intervalo or '1d'),
        'created_at': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        'ohlcv': ohlcv,
        'equity': equity,
        'trades': trades,
    }


# ----------------------------------------------------------------------

def ejecutar_backtest(config_dict: dict, progress_callback=None, *, daily_close_cutoff=None, scheduled_report=False):
    """
    Versión profesional: utiliza el contexto de Flask y evita re-imports.
    Con manejo completo de excepciones y logging detallado.
    """
    start_time = time.time()
    user_mode = config_dict.get('user_mode', 'invitado')

    def _progress(phase_index, phase_total, phase, message):
        if callable(progress_callback):
            try:
                progress_callback(phase_index, phase_total, phase, message)
            except Exception as cb_err:
                logger.warning(f"⚠️  Error reportando progreso: {cb_err}")
    
    try:
        # 1. Cargar configuración base y mezclar con la de la Web
        _progress(1, 11, 'Configuracion', 'Cargando configuracion base y parametros web')
        logger.info(f"[1/9] Cargando configuración para usuario: {user_mode}")
        datos_base = cargar_y_asignar_configuracion(user_mode)
        config_final = {**datos_base, **config_dict}
        if daily_close_cutoff is not None:
            if config_final.get('intervalo', '1d') != '1d':
                raise ValueError('El corte diario solo se aplica a 1d')
            # Preferencia de ejecución, no configuración persistente del usuario.
            fin = daily_close_cutoff.date().isoformat()
            config_final.update(end_date=fin, END_DATE=fin)
        config_final['full_ratio_path'] = global_full_ratio_path()
        migrate_legacy_valuation_cache(
            config_final['full_ratio_path'],
            BACKTESTING_BASE_DIR / 'Run_Results',
        )
        logger.info("✅ Configuración cargada")

        # 2. Sincronizar Clase Global System
        _progress(2, 11, 'System', 'Sincronizando parametros globales de estrategia')
        logger.info("[2/9] Sincronizando parámetros System")
        asignar_parametros_a_system(config_final, config_final)
        logger.info("✅ System sincronizado")

        # 3. Extraer rutas y parámetros
        start_date = config_final.get('start_date') or config_final.get('START_DATE')
        end_date = config_final.get('end_date') or config_final.get('END_DATE')
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
            config_final['start_date'] = start_date
            config_final['START_DATE'] = start_date
            logger.info(f"ℹ️ start_date no definido; se usará por defecto: {start_date}")
        if not end_date:
            end_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            config_final['end_date'] = end_date
            config_final['END_DATE'] = end_date
            logger.info(f"ℹ️ end_date no definido; se usará por defecto: {end_date}")
        intervalo = config_final.get('intervalo', '1d')
        filtro_fundamental = config_final.get('filtro_fundamental', False) 
        data_files_path = Path(config_final.get('data_files_path'))
        fundamentals_path = Path(config_final.get('fundamentals_path'))

        logger.info(f"🚀 Ejecución Web | Usuario: {user_mode} | Rango: {start_date} a {end_date} | Intervalo: {intervalo}")

        # 4. Lógica de Base de Datos
        _progress(3, 11, 'Base de datos', 'Cargando simbolos configurados para el usuario')
        logger.info("[3/9] Buscando símbolos del usuario en BD")
        u_actual = Usuario.query.filter_by(username=user_mode).first()
        if not u_actual:
            logger.error(f"❌ Usuario '{user_mode}' no registrado en BD.")
            return None, None, {}

        simbolos_usuario = Simbolo.query.filter_by(usuario_id=u_actual.id).all()
        if not simbolos_usuario:
            logger.warning(f"⚠️  Usuario '{user_mode}' no tiene símbolos asignados")
            return None, None, {}
        
        simbolos_df = pd.DataFrame([{"Symbol": s.symbol, "Name": s.name} for s in simbolos_usuario])
        logger.info(f"✅ {len(simbolos_df)} símbolos encontrados: {simbolos_df['Symbol'].tolist()}")
        
        # 5. Descarga y Procesamiento
        _progress(4, 11, 'Datos de mercado', 'Descargando historicos desde Yahoo Finance')
        logger.info("[4/9] Descargando datos históricos de Yahoo Finance")
        opciones_descarga = {}
        if daily_close_cutoff is not None:
            opciones_descarga['daily_close_cutoff'] = daily_close_cutoff
        stocks_data = descargar_datos_YF(
            simbolos_df, start_date, end_date, intervalo, data_files_path, **opciones_descarga
        )
        if stocks_data is None or stocks_data.empty:
            logger.error("❌ Sin datos históricos descargados")
            return None, None, {}
        logger.info(f"✅ Datos descargados: {len(stocks_data)} registros")
        download_diagnostics = stocks_data.attrs.get('download_diagnostics', []) if hasattr(stocks_data, 'attrs') else []
        download_summary = summarize_download_diagnostics(download_diagnostics)
        if download_summary['warning_count']:
            logger.warning(
                ("⚠️ %s activos con incidencias de datos: %s" if daily_close_cutoff is not None
                 else "⚠️ %s activos reutilizaron caché o respaldo por no haber una descarga mejor: %s"),
                download_summary['warning_count'],
                download_summary['summary_text'],
            )

        financial_data = None
        if filtro_fundamental:
            _progress(5, 11, 'Fundamentales', 'Procesando datos fundamentales y ratios')
            logger.info("[5/9] Procesando datos fundamentales")
            try:
                financial_data = load_fundamental_data_with_fallback(
                    simbolos_df, 
                    config_final.get('ALPHA_VANTAGE_KEY', "TU_KEY_POR_DEFECTO"), 
                    fundamentals_path
                )
                logger.info("✅ Datos fundamentales procesados")
            except Exception as e:
                logger.warning(f"⚠️  Error en datos fundamentales (continuando): {e}")
                financial_data = None
            logger.info("[6/9] Calculando ratios OHLCV")
            try:
                stocks_data = calcular_fullratio_OHLCV(
                    stocks_data, 
                    financial_data, 
                    output_path=config_final.get('full_ratio_path')
                )
                logger.info("✅ Ratios calculados")
            except Exception as e:
                logger.warning(f"⚠️  Error en ratios (continuando con datos básicos): {e}")
        else:
            _progress(5, 11, 'Fundamentales', 'Filtro fundamental desactivado; se omite esta fase')

        # 6. Selección y Filtros
        _progress(6, 11, 'Filtros', 'Aplicando filtros y seleccion final de activos')
        simbolos_a_procesar = simbolos_df["Symbol"].tolist()
        if filtro_fundamental:
            logger.info("[7/9] Aplicando filtro fundamental")
            try:
                lista_activos = generar_seleccion_activos(stocks_data, logger)
                if not lista_activos.empty:
                    simbolos_filtrados = lista_activos[lista_activos["Recomendación"] == "Mantener (Atractivo)"].index.tolist()
                    logger.info(f"✅ Filtro fundamental: {len(simbolos_filtrados)} de {len(simbolos_a_procesar)} símbolos")
                    simbolos_a_procesar = simbolos_filtrados
            except Exception as e:
                logger.warning(f"⚠️  Error en filtro fundamental: {e}")

        # 7. Motor de Backtest
        _progress(7, 11, 'Motor', 'Ejecutando backtest multi-simbolo')
        logger.info("[8/9] Ejecutando motor de backtest multi-símbolo")
        stocks_data_dict = {
            s: stocks_data[stocks_data["Symbol"] == s] 
            for s in stocks_data["Symbol"].unique()
            if s in simbolos_a_procesar
        }
        
        if not stocks_data_dict:
            logger.warning("⚠️  No hay datos para procesar después de filtros")
            return None, None, {}
        
        logger.info(f"  Procesando {len(stocks_data_dict)} símbolos...")
        resultados_df, trades_df, backtest_objects = run_multi_symbol_backtest(
            stocks_data_dict, System, config_final, simbolos_a_procesar, 20, logger
        )
        symbol_diagnostics = resultados_df.attrs.get('symbol_diagnostics', []) if resultados_df is not None else []
        # Guardar el modelo efectivo junto con los parametros de la tanda.
        if resultados_df is not None:
            for key in ('execution_model', 'execution_model_version'):
                if key in resultados_df.attrs:
                    config_final[key] = resultados_df.attrs[key]
        diagnostics_summary = summarize_symbol_diagnostics(symbol_diagnostics)
        if diagnostics_summary['skipped_count']:
            logger.warning(
                "⚠️ %s de %s activos omitidos: %s",
                diagnostics_summary['skipped_count'],
                diagnostics_summary['requested_count'],
                diagnostics_summary['summary_text'],
            )
        
        if resultados_df is None or resultados_df.empty:
            logger.warning("⚠️  El motor de backtest no retornó resultados")
            if resultados_df is None:
                resultados_df = pd.DataFrame()
            resultados_df.attrs['symbol_diagnostics'] = symbol_diagnostics
            resultados_df.attrs['processed_symbols_count'] = diagnostics_summary['processed_count']
            resultados_df.attrs['skipped_symbols_count'] = diagnostics_summary['skipped_count']
            return resultados_df, trades_df, {}
        
        logger.info(f"✅ Backtest completado: {len(resultados_df)} resultados")

        # 8. Graficos diferidos (lazy)
        _progress(8, 11, 'Graficos', 'Generacion diferida activada; se omite prewarm')
        logger.info("[9/9] Generacion de graficos diferida (lazy)")
        diccionario_graficos_html = {}
        if PREWARM_GRAPH_CACHE:
            graph_dir = Path(config_final.get('graph_dir'))
            graph_dir.mkdir(parents=True, exist_ok=True)
            for symbol, bt_results in backtest_objects.items():
                try:
                    if bt_results:
                        graph_file = graph_dir / f"{symbol}_backtest.html"
                        logger.info(f"  Generando gráfico en prewarm: {symbol}")
                        bt_results.plot(filename=str(graph_file), open_browser=False)

                        if graph_file.exists():
                            with open(graph_file, 'r', encoding='utf-8') as f:
                                diccionario_graficos_html[symbol] = f.read()
                            logger.info(f"  ✅ Prewarm gráfico guardado: {graph_file}")
                        else:
                            logger.warning(f"  ⚠️  Prewarm no guardó gráfico en {graph_file}")
                except Exception as e:
                    logger.error(f"  ❌ Error en prewarm para {symbol}: {e}")

        # 9. Persistencia Delegada
        _progress(9, 11, 'Persistencia', 'Guardando resultados y operaciones en SQL')
        logger.info("Guardando resultados en base de datos")
        if not resultados_df.empty:
            try:
                current_user_id = config_dict.get('user_id', u_actual.id)
                batch_entries = []
                batch_note_parts = []
                if diagnostics_summary['skipped_count']:
                    batch_note_parts.append(diagnostics_summary['summary_text'])
                if download_summary['warning_count']:
                    batch_note_parts.append(download_summary['summary_text'])
                batch_notes = ' | '.join(part for part in batch_note_parts if part) or None
                for _, row in resultados_df.iterrows():
                    ticker = row.get('Symbol', 'UNKNOWN')
                    batch_entries.append({
                        "user_id": current_user_id,
                        "stats": row.to_dict(),
                        "config_dict": config_final,
                        "execution_state": resultados_df.attrs.get('execution_states', {}).get(ticker),
                        "history_metrics": resultados_df.attrs.get('history_metrics', {}).get(ticker),
                        "history_indicators": resultados_df.attrs.get('history_indicators', {}).get(ticker),
                        "trades_df": trades_df[trades_df['Symbol'] == ticker] if not trades_df.empty else None,
                        "notes": batch_notes,
                    })
                saved_ids = save_backtest_batch(batch_entries, asignar_tanda_segura=True)
                logger.info("✅ %d/%d resultados guardados en BD (transacción única)", len(saved_ids), len(resultados_df))
                # La tanda nueva ya esta confirmada. Ningun dato anterior se borra
                # si el usuario no acepto expresamente la politica de conservacion.
                try:
                    config_guardada = json.loads(u_actual.config_actual) if u_actual.config_actual else {}
                    if RETENCION_AUTOMATICA_ACTIVA and retencion_autorizada(config_guardada):
                        limite = validar_limite(config_guardada.get('tandas_historial_max', 10))
                        candidatos = vista_previa_conservacion(
                            current_user_id, config_final.get('tanda_id'), limite
                        )
                        if candidatos:
                            eliminadas = aplicar_conservacion(
                                current_user_id, config_final.get('tanda_id'), limite, confirmar=True
                            )
                            logger.info(
                                "Retencion ejecutada: usuario=%s limite=%s tandas=%s",
                                current_user_id, limite, eliminadas,
                            )
                    else:
                        logger.info("Historial conservado: el usuario no autorizo limpieza automatica")
                except Exception:
                    # Un error de retencion no invalida el guardado ya confirmado.
                    logger.exception("No se pudo aplicar la retencion; los resultados nuevos siguen guardados")
            except Exception:
                logger.exception("❌ Error crítico en persistencia; tanda no publicada")
                return None, None, {}
        else:
            logger.warning("⚠️  No hay resultados para guardar")

        elapsed = time.time() - start_time
        _progress(10, 11, 'Cierre', f'Ciclo principal completado en {elapsed:.2f}s')
        logger.info(f"✨ Ciclo completado exitosamente en {elapsed:.2f}s")

        # --- ENVÍO DE MAIL DE ESTADO SI ESTÁ ACTIVADO ---
        enviar_mail = str(config_final.get('enviar_mail', False)).strip().lower() in {
            'true', '1', 'yes', 'on'
        }
        mail_status = 'error' if enviar_mail else 'not_requested'
        destinatario_email = config_final.get('destinatario_email', None)
        usuario_nombre = user_mode
        if enviar_mail and destinatario_email:
            _progress(11, 11, 'Notificacion', 'Enviando email de estado')
            try:
                now_str = datetime.now().strftime('%Y-%m-%d %H:%M')
                subject = f"Estado cartera simulada {usuario_nombre} {now_str}"
                model = resultados_df.attrs.get('execution_model', 'no registrado')
                version = resultados_df.attrs.get('execution_model_version', 'no registrada')
                header = (f"{now_str} - Estado cartera simulada {usuario_nombre}\n"
                          f"Modelo: {model} ({version}). Capital independiente por activo.\n"
                          "Confirmar las operaciones y stops reales en el broker.\n")
                diagnostics_block = ''
                if diagnostics_summary['skipped_count']:
                    diagnostics_block = (
                        f"\nActivos omitidos: {diagnostics_summary['skipped_count']} de "
                        f"{diagnostics_summary['requested_count']}\n"
                        f"{diagnostics_summary['summary_text']}\n"
                    )

                cache_block = ''
                if download_summary['warning_count']:
                    cache_block = (
                        f"\n{'Activos con incidencias de datos' if daily_close_cutoff is not None else 'Activos con caché conservada'}: {download_summary['warning_count']}\n"
                        f"{download_summary['summary_text']}\n"
                    )

                mail_config_path = str(project_root / "trading_engine" / "utils" / "Config" / "setup_mail.env")
                mail_options = {"config_path": mail_config_path}
                if scheduled_report:
                    rows = load_tracking_rows(current_user_id, saved_ids)
                    body, mail_options["html_body"] = render_tracking_report(
                        rows, header, diagnostics_block + cache_block,
                    )
                else:
                    # Construir tabla de estado SOLO para activos procesados
                    activos_procesados = resultados_df['Symbol'].tolist() if resultados_df is not None else []
                    estados = []
                    pending_by_symbol = resultados_df.attrs.get('pending_signals', {})
                    open_by_symbol = resultados_df.attrs.get('open_positions', {})
                    for symbol in activos_procesados:
                        trades_symbol = trades_df[trades_df['Symbol'] == symbol] if not trades_df.empty else None
                        estado = 'Sin cambios'
                        fecha_op = ''
                        if trades_symbol is not None and not trades_symbol.empty:
                            # Buscar la última operación (por fecha de cierre si existe, si no por fecha de entrada)
                            if 'Exit Time' in trades_symbol.columns and trades_symbol['Exit Time'].notnull().any():
                                last_trade = trades_symbol.sort_values('Exit Time').iloc[-1]
                                fecha_op = str(last_trade['Exit Time'])
                            elif 'Fecha' in trades_symbol.columns:
                                last_trade = trades_symbol.sort_values('Fecha', kind='stable').iloc[-1]
                                fecha_op = str(last_trade['Fecha'])
                            elif 'Entry Time' in trades_symbol.columns:
                                last_trade = trades_symbol.sort_values('Entry Time').iloc[-1]
                                fecha_op = str(last_trade['Entry Time'])
                            else:
                                last_trade = trades_symbol.iloc[-1]
                                fecha_op = ''
                            # Determinar tipo de última operación
                            if 'Tipo' in last_trade:
                                estado = format_position_state(last_trade['Tipo'])
                            elif 'Side' in last_trade:
                                estado = format_position_state(last_trade['Side'])
                            elif 'Operacion' in last_trade:
                                estado = format_position_state(last_trade['Operacion'])
                            else:
                                estado = 'Cambio'
                        # La posicion simulada y su stop son independientes del ultimo evento.
                        if symbol in open_by_symbol:
                            positions = open_by_symbol[symbol]
                            estado = 'Dentro' if positions else 'Fuera'
                            stops = [f"{p['stop']:.6g}" for p in positions if p['stop'] is not None]
                            if stops:
                                estado += ' | Stop vigente: ' + ', '.join(stops)
                        # No confundir la ultima senal con una operacion ejecutada.
                        pending = pending_by_symbol.get(symbol, [])
                        if pending:
                            last_signal = pending[-1]
                            tipo = last_signal['Tipo'].lower()
                            estado = f'{estado} | senal de {tipo} pendiente'
                            fecha_op = last_signal['Fecha']
                        estados.append((symbol, estado, fecha_op))
                    # Ordenar por fecha_op descendente (más reciente primero)
                    def parse_fecha(fecha):
                        try:
                            return pd.to_datetime(fecha)
                        except Exception:
                            return pd.NaT
                    estados.sort(key=lambda x: parse_fecha(x[2]), reverse=True)

                    # Formato de tabla de texto plano
                    col1, col2, col3 = 'Activo', 'Estado', 'Fecha Último Cambio'
                    ancho1 = max(len(col1), max((len(str(s)) for s,_,_ in estados), default=6))
                    ancho2 = max(len(col2), max((len(str(r)) for _,r,_ in estados), default=13))
                    ancho3 = max(len(col3), max((len(str(f)) for _,_,f in estados), default=22))
                    sep = f"{'-'*ancho1} {'-'*ancho2} {'-'*ancho3}"
                    table = f"{col1.ljust(ancho1)} {col2.ljust(ancho2)} {col3.ljust(ancho3)}\n{sep}\n"
                    for symbol, estado, fecha_op in estados:
                        table += f"{str(symbol).ljust(ancho1)} {str(estado).ljust(ancho2)} {str(fecha_op).ljust(ancho3)}\n"

                    body = header + '\n' + table + diagnostics_block + cache_block
                if send_email(subject, body, destinatario_email, **mail_options) is True:
                    mail_status = 'sent'
                    logger.info("Mail de estado aceptado por SMTP")
                else:
                    logger.warning("Mail de estado no confirmado; resultados SQL conservados")
            except Exception as e:
                logger.error("Error preparando o enviando mail de estado (%s)", type(e).__name__)
        elif enviar_mail:
            logger.warning("Correo solicitado sin destinatario; resultados SQL conservados")
            _progress(11, 11, 'Notificacion', 'Correo sin destinatario')
        else:
            _progress(11, 11, 'Notificacion', 'Envio de email desactivado')

        resultados_df.attrs['mail_status'] = mail_status
        resultados_df.attrs['symbol_diagnostics'] = symbol_diagnostics
        resultados_df.attrs['processed_symbols_count'] = diagnostics_summary['processed_count']
        resultados_df.attrs['skipped_symbols_count'] = diagnostics_summary['skipped_count']
        if daily_close_cutoff is not None:
            skipped = {d.get('symbol') for d in symbol_diagnostics if d.get('status') != 'processed'}
            skipped.update(d.get('symbol') for d in download_diagnostics if d.get('status') != 'ok')
            skipped.discard(None)
            resultados_df.attrs['skipped_symbols_count'] = len(skipped)
        return resultados_df, trades_df, diccionario_graficos_html
    
    except Exception as e:
        elapsed = time.time() - start_time
        logger.error(f"❌ ERROR CRÍTICO EN EJECUCIÓN (después de {elapsed:.2f}s): {e}")
        import traceback
        logger.error(traceback.format_exc())
        return None, None, {}