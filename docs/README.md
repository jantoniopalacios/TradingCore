# TradingCore — documentación y acceso

Actualización: 03/12/2026. Entrada de navegación general (administración y desarrollo).

TradingCore reúne un motor Python reutilizable, BacktestWeb (Flask), análisis fundamental y persistencia PostgreSQL. La arquitectura canónica contiene los módulos, flujos y contratos; este documento evita duplicarlos.

## Usuario de la aplicación

- [Manual de Usuario](User/MANUAL_USUARIO_TRADINGCORE.md): uso de la interfaz, estrategias y resultados. El usuario normal accede a este manual y a la ayuda contextual; el administrador conserva acceso completo a `docs/`. La reorganización no cambia permisos ni allowlists.

## Desarrollo y administración

| Documento | Finalidad |
|---|---|
| [Hoja de ruta](Plans/ROADMAP.md) | Prioridades, incrementos y seguimiento |
| [Handoff](PROJECT_HANDOFF.md) | Estado y continuidad |
| [Arquitectura](ARCHITECTURE.md) | Contratos técnicos y funcionales |
| [Convenciones](Index/CONVENCIONES_DOCUMENTACION.md) | Desarrollo, documentación y cierre |
| [Impacto funcional](Summaries/IMPACTO_FUNCIONAL_EVOLUCION_TRADINGCORE.md) | Efectos de las mejoras sobre usuarios y estrategias |
| [Manual operativo](Manual_operativo_TradingCore_PowerShell_Git_Copilot.md) | Operación segura, PowerShell, Git, Copilot |
| [Auditoría histórica](Informe_auditoria_TradingCore.md) | Diagnóstico de una instantánea anterior; revalidar hallazgos |

## Guías y referencias

- [Combinación de indicadores](Guides/GUIA_COMBINACION_INDICADORES.md)
- [Stops y protección](Guides/GUIA_STOPS_Y_PROTECCION.md)
- [Inicio rápido técnico](Guides/QUICK_START_BACKTEST_WEB.md)
- [Prueba de referencia NKE](Guides/GUIDE_TEST_NKE.md)
- API: [núcleo](api/motor_core.md), [indicadores](api/motor_indicators.md), [utilidades](api/motor_utils.md).

## Organización y operación

| Ruta | Función |
|---|---|
| `trading_engine/` | Motor, indicadores, utilidades y fundamentales |
| `scenarios/` | BacktestWeb y herramientas de fundamentales |
| `scripts/`, `tests/`, `.github/` | Operación, pruebas y automatización |
| `Data_Files/` | Datos y cachés locales; fundamentales normalizados y legacy separados |
| `Backtesting/` | Configuración, resultados y artefactos |
| `data_pg/`, `pgsql/`, `.venv/`, `logs/` | Infraestructura y estado local |
| `docs/` | Documentación versionada |

ENVY es laboratorio: web 127.0.0.1:5001, PostgreSQL 5433; AutoPromjet utiliza infraestructura separada (5000 asignado, SQL 5432). TradingCorePro es producción, no modificar sin autorización. Consultar handoff y manual antes de arrancar: comprobar procesos y puertos; utilizar `start_web.bat` y `stop_web.bat` desde la raíz. Los lanzadores seleccionan 5001 en ENVY y 5000 en otros equipos. No asumir que los scripts de diagnóstico antiguos ya se adaptaron. No activar scheduler ni correo antes de auditar su configuración. Ejecutar `python -m pytest -q` en el entorno virtual apropiado, con pruebas aisladas de datos reales.

Los paquetes, respaldos y residuos históricos se conservan fuera del repositorio activo. No versionar secretos, bases de datos ni datos sensibles. El repositorio local es fuente de verdad; los archivos de ChatGPT son instantáneas y se actualizan manualmente.

## Mantenimiento

Este README sustituye al índice general anterior e incorpora todos sus enlaces. Los detalles del inventario antiguo quedan en Git; para estructura técnica actual consultar arquitectura y el repositorio. Antes de publicar MkDocs, revisar qué documentación interna puede exponerse: los permisos del visor Flask no se trasladan automáticamente al sitio estático.
