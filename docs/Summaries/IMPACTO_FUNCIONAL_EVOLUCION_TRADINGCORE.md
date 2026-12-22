# Impacto funcional de la evolución de TradingCore

**Última actualización:** 22/12/2026
**Estado:** documento vivo
**Audiencia:** propietario del sistema, administrador y cualquier persona que necesite entender cómo los cambios del plan pueden afectar a los resultados sin entrar en detalles de programación.

## HIST-01 — Rediseño del historial SQL (22/12/2026)

Se mejora la consulta de tandas y activos, incorporando métricas nativas guardadas con precisión original, un resumen fijo por tanda y cinco pestañas de detalle (Resumen, Operaciones, Posición final, Diario y Configuración). Los eventos ACT_SL se mantienen y no se contabilizan como operaciones económicas. El gráfico sigue siendo independiente. Se refuerza el control de acceso a operaciones y parámetros del resultado.

**Sin impacto esperado sobre las señales, ejecuciones ni resultados del motor.** Los nuevos backtests guardan la instantánea de estadísticas y rellenan Sortino y Expectancy en las columnas SQL existentes. La presentación puede diferir en precisión o disponibilidad de métricas; las medias de simulaciones independientes no equivalen a una cartera. Los históricos antiguos no se modifican ni se reconstruyen. No es necesario repetirlos por este rediseño; para disponer de los nuevos datos se pueden ejecutar nuevos backtests si interesa. No cambia el esquema CSV ni se requiere migración SQL.

Validación ENVY: tanda 9 con 34 activos; AENA.MC (cerradas y abierta), ACS.MC (ninguna operación), ACX.MC (solo cerradas), carga y filtro del diario, gráfico, retorno desde configuración y ordenación del listado confirmados. Regresión ENVY: 684 pruebas y 18 advertencias. Desplegado en TradingCorePro el 22/12/2026, commit funcional `d106f3b`; 683 pruebas superadas, una omitida por configuración de conexión mediante entorno y 18 advertencias. Históricos anteriores consultados correctamente y nuevo resultado AENA.MC (tanda 62) con métricas y estado final válidos, una operación abierta y 113 ACT_SL agrupados. No implica una mejora de rentabilidad ni altera los resultados históricos; ver handoff.

## MOM-01 — Momentum (14/12/2026)

Se añade un indicador opcional ROC del cierre y su EMA, con periodos 14/9 configurables, señales y filtros internos y globales, ayuda contextual, configuración persistente y panel gráfico. Activarlo puede cambiar entradas, salidas, rentabilidad y exposición. Desactivado no debe cambiar la operativa existente ni el arranque automático del motor. El nuevo filtro positivo sobre EMA excluyó una entrada de AAPL en la comparación 65/66; no se infiere una mejora de rentabilidad general.

Ambas exportaciones añaden nueve columnas, de modo que el CSV individual pasa a 35; el global de muestra tiene 332. Los consumidores deben identificar campos por nombre. Los valores originales y reconstruidos se distinguen; pueden faltar datos en históricos antiguos y stops no diarios. No se reescriben registros SQL ni se amplía la reconstrucción antigua. Exportación global de 86.610 registros en 140 segundos aceptada.

Validación comunicada en ENVY: 654 pruebas superadas y 17 advertencias, tandas diarias y semanales, gráfico corregido y comparación de filtro activo/inactivo. Temporalidades mensual e intradiaria no validadas en ejecución real; Scheduler no activado. Consolidación Git pendiente; sin despliegue. WARM-01 queda para una mejora futura independiente.

## FUND-01A.4 — Ayuda contextual y Manual de Usuario (03/12/2026)

Se han incorporado ayudas para ambas descargas CSV y una guía en el Manual de Usuario. La ayuda global administrativa incluye las 271 claves dinámicas de la muestra real, agrupadas en 12 familias; el manual explica también las 26 columnas fijas, fórmulas, unidades, ejemplos, ausencias y límites históricos. La presencia de una clave no demuestra que estuviera activa ni que determinara una operación. Los parámetros históricos de efecto no acreditado se identifican como tales. Se mantienen los permisos de descarga y ayuda global; el manual es consultable por los usuarios normales.

**Sin impacto funcional esperado sobre los resultados de las estrategias.** No cambian el motor, las decisiones de compra o venta, los cálculos, las operaciones almacenadas ni el contrato CSV. No es necesario repetir backtests históricos por este incremento documental y de presentación. La reconstrucción fundamental sigue sin equivaler a una instantánea histórica original verificada.

Validado en ENVY: 6 pruebas específicas y 506 generales (11,68 s), seis comprobaciones visuales finales confirmadas por el usuario. Referencia `a97a4ef`; commit del incremento pendiente de autorización. FUND-01A.5 (validación integral) sigue pendiente. TradingCorePro no modificado; sin push ni despliegue.

## FUND-01 — diagnóstico y próxima entrega (03/12/2026)

FUND-01 no cambia el funcionamiento de la aplicación ni los resultados de estrategias. Se ha acordado como próxima entrega FUND-01A: añadir información fundamental a cada compra y venta exportada, con una guía de todas las columnas accesible desde la aplicación y el manual. Servirá para estudiar manualmente relaciones entre fundamentales y resultados, incluso sin filtro fundamental. No se pretende cambiar operaciones, rentabilidad ni reglas de trading. Los datos reconstruidos no equivalen a los valores originales de una ejecución; su disponibilidad temporal y las limitaciones deberán explicarse. Diagnóstico inicial histórico; el estado actualizado de FUND-01A.3 se recoge a continuación.

**FUND-01A.3 — impacto validado en ENVY (03/12/2026).** Las dos descargas habituales se amplían con ocho métricas y siete campos de trazabilidad fundamental, sin nuevos botones ni rutas. El CSV individual tiene 26 columnas y el global conserva además todos sus parámetros dinámicos (297 columnas en la muestra). Las operaciones, estrategias y resultados no cambian. Las métricas se reconstruyen al descargar, incluso sin filtro fundamental, y no acreditan una instantánea histórica original. Los campos ausentes quedan vacíos. Los consumidores externos deben adaptar su esquema; la columna individual Usuario conserva su significado de usuario de sesión, mientras que el global identifica al propietario. En ENVY se han superado 500 pruebas y se han validado ambos CSV. Integración consolidada en el commit autorizado `beb3aec`, con árbol limpio confirmado tras el commit. Pendientes: ayuda contextual, Manual de Usuario, validación integral y despliegue autorizado en TradingCorePro.


## 1. Objetivo

Este documento explica, en lenguaje no técnico, qué implicaciones tienen los cambios realizados durante la ejecución del plan de mejora de TradingCore respecto a la aplicación que se utilizaba anteriormente.

El objetivo no es describir código, sino responder a preguntas prácticas:

- ¿qué podía hacer la aplicación anterior de forma distinta a lo que mostraba la pantalla?;
- ¿qué tipos de estrategias podían verse afectados?;
- ¿cómo podía cambiar el número de operaciones, las fechas de entrada o salida y las métricas del backtest?;
- ¿qué resultados históricos conviene volver a ejecutar?;
- ¿qué cambios son solo documentales u operativos y no alteran una estrategia?

Este documento debe actualizarse en cada bloque restante del plan, incluso cuando el nuevo bloque no cambie los resultados de las estrategias. En ese caso se dejará constancia explícita de que no existe impacto funcional esperado.

A partir de este documento se mantendrá también la trazabilidad sobre qué resultados obtenidos con versiones anteriores siguen siendo directamente comparables con los actuales y cuáles requieren repetir el backtest.

## 2. Cómo interpretar los resultados anteriores

No todos los backtests ejecutados con versiones anteriores de TradingCore deben considerarse incorrectos.

La regla práctica es:

- si una estrategia no utilizaba ninguna de las funciones afectadas por una corrección, sus resultados no se consideran alterados por esa corrección;
- si utilizaba una función afectada, el resultado anterior debe considerarse **pendiente de revalidación**;
- una revalidación significa volver a ejecutar el mismo símbolo, fechas, temporalidad, capital, comisiones y configuración con la versión corregida y comparar ambos resultados;
- una diferencia entre el resultado antiguo y el nuevo no implica necesariamente que la estrategia sea mejor o peor: significa que ahora la aplicación está ejecutando con mayor fidelidad la configuración seleccionada por el usuario.

Las métricas que pueden cambiar como consecuencia de una corrección funcional incluyen, entre otras:

- número de operaciones;
- fechas y precios de entrada;
- fechas y precios de salida;
- duración de las operaciones;
- rentabilidad;
- Win Rate;
- drawdown;
- beneficio o pérdida por operación;
- motivo registrado de entrada o salida.

## 3. Cambios sin impacto esperado sobre los resultados de las estrategias

### 3.1 Manual de Usuario y reorganización de la documentación

Se creó un Manual de Usuario orientado a personas que utilizan únicamente la interfaz web y se separó la documentación de usuario de la documentación técnica.

**Implicación para los resultados:** ninguna.

Este cambio modifica cómo se explica y se accede a la documentación, pero no modifica las reglas de compra, venta o filtrado de una estrategia.

### 3.2 Control de acceso a la documentación por rol

El usuario normal pasó a ver solo la documentación funcional permitida, mientras que el administrador mantiene acceso a la documentación técnica.

**Implicación para los resultados:** ninguna.

Afecta a permisos de consulta de documentación, no al motor de backtest.

### 3.3 Consolidación documental transversal

Se actualizaron el Manual de Usuario, las guías, la referencia de indicadores, el plan, el índice, las convenciones y el Manual operativo para reflejar el comportamiento corregido.

**Implicación para los resultados:** ninguna por sí misma.

Su importancia consiste en evitar que una persona configure una estrategia basándose en una explicación antigua o contradictoria.

## 4. Persistencia de opciones de configuración

Durante la auditoría se detectó que algunas opciones de tipo activado/desactivado no se guardaban o recuperaban de forma completamente coherente. Se corrigieron, entre otras, las opciones relacionadas con ATR, mínimo de Margen de Seguridad, mínimo de Volumen y la representación del stop por swing.

### Qué podía ocurrir antes

Una persona podía guardar una configuración creyendo que una determinada opción quedaba activada o desactivada y, al recuperar esa configuración, la aplicación podía no reconstruir exactamente la intención original.

Esto no significa que todas las configuraciones guardadas fueran erróneas. El riesgo se concentra en las estrategias que dependían de esas opciones concretas.

### Cómo podía afectar a un backtest

Una condición podía quedar aplicada cuando el usuario esperaba que no lo estuviera, o al revés. En consecuencia:

- podían aparecer operaciones que el filtro pretendía evitar;
- podían desaparecer operaciones que el usuario esperaba permitir;
- una estrategia recuperada de una configuración guardada podía producir resultados diferentes a una configuración aparentemente igual introducida manualmente.

### Resultados que conviene revalidar

Conviene volver a ejecutar backtests anteriores que dependieran de:

- filtro ATR activado/desactivado;
- condición de mínimo de Margen de Seguridad;
- condición de mínimo de Volumen;
- stop por swing cuando se recuperaba desde una configuración guardada.

## 5. MACD

Se corrigió la correspondencia entre las opciones visibles de MACD y la lógica realmente ejecutada por el motor.

La aplicación permite elegir una lógica de compra y otra de venta, por cruce de líneas o por cambio de signo del histograma, además de la opción de no utilizar señal en uno de los lados.

### Qué podía ocurrir antes

La opción seleccionada en pantalla no estaba completamente alineada con la interpretación interna. En especial, las opciones basadas en histograma y la opción de no utilizar una señal no tenían una correspondencia suficientemente clara y garantizada.

### Cómo podía afectar a un backtest

Una estrategia con MACD podía:

- entrar en una fecha diferente a la esperada;
- no entrar cuando el usuario esperaba una señal;
- salir antes o después;
- mantener una posición que debería haberse cerrado;
- utilizar o dejar de utilizar la vía de respaldo Buy & Hold de forma distinta a la intención del usuario.

Cualquiera de estas diferencias puede alterar de forma importante el número de operaciones y las métricas finales.

### Resultados que conviene revalidar

Todos los backtests anteriores que utilizaran MACD como señal de compra o venta, especialmente los que utilizaran las opciones de histograma o la opción `Ninguna`.

## 6. Estocástico Fast, Mid y Slow

Se corrigió la conexión entre las opciones de compra/venta seleccionadas para cada variante del Estocástico y la lógica ejecutada.

### Qué podía ocurrir antes

Las selecciones visibles de compra y venta podían no gobernar realmente el comportamiento del motor. Además, seleccionar que una variante no aportara señal no garantizaba correctamente que esa vía quedara desactivada.

### Cómo podía afectar a un backtest

Una estrategia podía:

- comprar aunque el usuario hubiera seleccionado no utilizar esa señal;
- utilizar una condición distinta de la seleccionada;
- cerrar o mantener una posición en momentos distintos a los esperados;
- generar más o menos operaciones que la estrategia configurada visualmente.

### Resultados que conviene revalidar

Todos los backtests anteriores que utilizaran Stochastic Fast, Mid o Slow como señal de compra o de venta.

## 7. Bandas de Bollinger

Se corrigió la lógica de compra de Bollinger y su relación con la vía de respaldo Buy & Hold.

### Qué podía ocurrir antes

Al desactivar la opción de compra por cruce, el motor podía interpretar esa situación como una compra por simple toque o permanencia bajo la banda inferior.

Además, tener Bollinger activo podía impedir la vía de respaldo Buy & Hold aunque no existiera una condición de compra Bollinger realmente utilizable.

### Cómo podía afectar a un backtest

Podían darse dos tipos de diferencia:

1. **Operaciones adicionales:** compras producidas por tocar o permanecer por debajo de la banda inferior aunque el usuario no hubiera configurado esa lógica como señal.
2. **Operaciones ausentes:** la estrategia podía dejar de utilizar la entrada de respaldo Buy & Hold simplemente por tener Bollinger activo.

Esto puede cambiar tanto el número de operaciones como el momento en que comienza una posición y, por tanto, toda su evolución posterior.

### Situación actual

La compra Bollinger queda ligada al cruce alcista sobre la banda inferior cuando la opción correspondiente está habilitada.

La salida Bollinger se activa con `bb_sell_crossover` cuando el precio cruza a la baja la banda superior o la SMA central. La interfaz y la documentación ya reflejan expresamente ambas condiciones.

`bb_window_state` se ha retirado de la interfaz porque no participa actualmente en la lógica de señales o estados. Se mantiene en configuración por compatibilidad con configuraciones existentes.

### Resultados que conviene revalidar

Backtests anteriores con Bollinger activo, especialmente cuando la compra por cruce estaba desactivada o cuando se esperaba que Buy & Hold siguiera disponible.

## 8. Margen de Seguridad (MoS)

Se corrigió el filtro de Margen de Seguridad para que las opciones seleccionadas por el usuario tengan efecto real.

### Qué podía ocurrir antes

La opción que exigía que el Margen de Seguridad estuviera en un mínimo estaba disponible en configuración, pero no se aplicaba realmente al decidir una entrada.

### Cómo funciona tras la corrección

Cuando MoS está activo:

- debe superar el umbral configurado;
- si se exige estado mínimo, debe cumplirse;
- si se exige tendencia ascendente, debe cumplirse;
- si se exigen ambas confirmaciones, deben cumplirse las dos.

### Cómo podía afectar a un backtest

La versión anterior podía permitir compras que el usuario esperaba que fueran rechazadas por no cumplir la condición de mínimo.

Por tanto, una estrategia con ese filtro podía haber tenido:

- más operaciones de las previstas;
- entradas en activos o fechas que no cumplían toda la selección realizada;
- métricas de rentabilidad y riesgo calculadas sobre un conjunto de operaciones distinto del deseado.

### Resultados que conviene revalidar

Backtests anteriores con Margen de Seguridad activo, especialmente cuando estaba seleccionada la condición de mínimo o se combinaban mínimo y ascendente.

## 9. Volumen

Se corrigieron tanto la explicación de la interfaz como la interpretación de la condición de Volumen.

### Qué podía ocurrir antes

Había dos problemas relevantes para una persona no técnica:

1. La pantalla hablaba de una media exponencial de volumen, mientras que el cálculo utilizado realmente era una media simple.
2. La opción descrita como volumen ascendente no comprobaba realmente que la media de volumen estuviera ascendiendo. Se basaba en un contador interno de cuántas veces el volumen había superado su media, utilizando además un umbral que no era visible como parámetro normal de la interfaz.

### Cómo funciona tras la corrección

La referencia se denomina V-SMA porque es una media móvil simple de volumen.

La condición de volumen ascendente significa ahora que esa V-SMA está realmente ascendiendo.

Además, el volumen actual debe superar la V-SMA multiplicada por el factor configurado. Las condiciones adicionales de estado se aplican según la selección realizada.

### Cómo podía afectar a un backtest

Dos estrategias visualmente iguales podían estar siendo interpretadas de una forma que el usuario no tenía manera razonable de deducir desde la pantalla.

Esto podía provocar:

- entradas aceptadas aunque la tendencia de volumen no estuviera ascendiendo;
- entradas rechazadas aunque sí lo estuviera;
- diferencias en el número de operaciones;
- diferencias en rentabilidad y drawdown derivadas de seleccionar un conjunto diferente de entradas.

### Resultados que conviene revalidar

Conviene revalidar los backtests anteriores con filtro de Volumen activo cuando utilizaban la condición de volumen ascendente. También conviene revisar aquellos cuya configuración se hubiera calibrado suponiendo que la referencia era una EMA, ya que el cálculo utilizado por la aplicación era en realidad una SMA.

## 10. Resumen de revalidación de resultados anteriores

| Configuración utilizada en el backtest antiguo | Revalidación recomendada | Motivo |
| --- | --- | --- |
| Solo cambios documentales / permisos | No por este motivo | No cambian reglas de estrategia |
| ATR guardado/recuperado | Sí, si dependía de su estado activado/desactivado | Persistencia de configuración |
| Stop por swing recuperado desde configuración | Sí, si su activación era relevante | Representación/recuperación del estado |
| MACD | Sí | Señales de compra/venta corregidas |
| Stochastic Fast/Mid/Slow | Sí | Selección UI y ejecución corregidas |
| Bollinger | Sí | Compra y relación con Buy & Hold corregidas |
| MoS | Sí | Condiciones mínimo/ascendente ahora se aplican |
| Volumen | Sí | SMA y significado de ascendente corregidos |
| Estrategias que no usan ninguna función anterior | No por estas correcciones | No hay evidencia de impacto directo |

## 11. Qué no puede concluirse solo con estas correcciones

Estas correcciones permiten afirmar que determinadas configuraciones se ejecutan ahora de forma más coherente con lo seleccionado en la interfaz.

No permiten afirmar por sí solas que:

- una estrategia concreta vaya a ganar más;
- una estrategia vaya a tener menor riesgo;
- los resultados nuevos vayan a ser mejores que los antiguos;
- todo backtest antiguo sea inválido.

Para conocer el efecto real sobre una estrategia concreta hay que repetir el backtest con exactamente las mismas condiciones y comparar.

## 12. Registro vivo de los siguientes bloques

Esta sección se actualizará al cerrar cada uno de los bloques restantes del plan.

### 20/09/2026 - Consolidación documental transversal

**Estado:** completada.
**Commit:** `0c8f5a2 docs: consolidar auditoria de indicadores`.

**Impacto funcional sobre resultados:** ninguno adicional. El cambio consolida y explica modificaciones funcionales ya realizadas.

### Tests de lógica combinada

**Estado:** completado.

Se ha ampliado la cobertura automática para comprobar cómo interactúan entre sí las señales técnicas, los filtros globales, el modo Buy & Hold y la gestión de stops.

Las pruebas confirman, entre otros casos, que:

- las señales técnicas de compra se combinan mediante lógica OR;
- los filtros globales pueden bloquear una señal de compra válida;
- Buy & Hold solo actúa cuando no hay una vía técnica de compra habilitada;
- RSI global puede bloquear también una entrada Buy & Hold;
- ATR, Volumen y Margen de Seguridad actúan como filtros excluyentes;
- las señales técnicas de venta se combinan mediante OR;
- trailing, break-even y swing conservan el stop más protector y el stop no retrocede.

**Impacto sobre resultados históricos:** ninguno esperado por este bloque.

No se ha modificado la lógica de trading ni los parámetros utilizados por las estrategias. Este trabajo añade pruebas de regresión para fijar el comportamiento ya existente y detectar cambios accidentales en el futuro.

Por tanto, este bloque no obliga por sí mismo a repetir backtests anteriores.

### Bloque posterior - Bollinger y limpieza EMA/RSI

**Estado:** completado.

Se ha alineado la interfaz y la documentación con el comportamiento real de la salida Bollinger, se ha retirado `bb_window_state` de la UI manteniéndolo únicamente por compatibilidad de configuración, y se han limpiado comentarios/docstrings legacy de EMA/RSI. No se ha modificado la lógica de trading en este bloque.


### Impacto sobre resultados históricos

No se espera un impacto adicional en resultados de backtest por este bloque:

- la lógica Bollinger de salida ya existía y no se ha cambiado;
- `bb_window_state` no tenía efecto funcional sobre señales o estados;
- los cambios EMA/RSI son exclusivamente de documentación interna y comentarios;
- se ha añadido cobertura de regresión para la salida Bollinger por SMA central.

Por tanto, este bloque no obliga por sí mismo a repetir backtests anteriores.


### Bloque posterior - Operación de la aplicación web

**Estado:** completado.

Se ha reforzado el control del proceso que sirve TradingCore en el puerto 5000. El arranque identifica y muestra el PID propietario del puerto y evita lanzar una segunda instancia. La parada comprueba que el proceso propietario sea realmente TradingCore antes de terminarlo y, por seguridad, no actúa sobre procesos ajenos.

La verificación general muestra también el PID, proceso y línea de comandos del servidor web cuando existe una instancia activa.

La secuencia parada-arranque se validó de forma completa: el puerto 5000 quedó libre tras la parada, PostgreSQL se detuvo correctamente, ambos servicios volvieron a arrancar y `/login` respondió con HTTP 200.

**Implicación para los resultados:** sin impacto funcional esperado sobre los resultados de las estrategias.

Este bloque no modifica señales de compra o venta, filtros, stops, datos utilizados por las estrategias ni cálculos del backtest. Por tanto, no obliga por sí mismo a repetir backtests históricos.

### Datos fundamentales y proveedores

**Estado:** arquitectura normalizada integrada; el fallback legacy sigue disponible, separado y limitado a símbolos faltantes.

Yahoo actualiza EPS operativo y Alpha Vantage construye histórico mediante EARNINGS cuando existe `ALPHA_VANTAGE_KEY` (una llamada por símbolo). Los registros se conservan en `Data_Files/Fundamentals/`, un CSV normalizado por símbolo con proveedor, procedencia y fecha de publicación; el estado del bootstrap se guarda junto a ellos. `Data_Files/Fundamentals_Legacy/` está reservado a la compatibilidad Q. Si falta EPS normalizado para algunos símbolos, solo esos se envían al fallback; ambos resultados se combinan en memoria y, si se repite símbolo/periodo, prevalece normalizado.

Full Ratio no hace disponible un trimestre antes de `reported_date`. LTM EPS exige cuatro trimestres completos; PER M5Y requiere 20 PER trimestrales válidos. La cobertura del dashboard mide solo profundidad EPS normalizada: 0 = sin datos, 1–3 = insuficiente, 4–19 = parcial y 20 o más = suficiente. Se mantiene separada de LTM EPS, PER M5Y y métricas Full Ratio guardadas.

La métrica `% PER vs PER M5Y` se calcula respecto a PER M5Y. La selección fundamental distingue entre activos atractivos, activos evaluables que no cumplen criterios y activos no evaluables por métricas ausentes. Mantiene la lista configurada por el usuario y decide con la fecha global más reciente.

**Impacto sobre resultados históricos:** puede haber cambios en ratios, fechas de disponibilidad y símbolos que superan el filtro. En particular, el uso de `reportedDate` elimina disponibilidad anticipada respecto al cierre fiscal; los umbrales de profundidad producen NaN hasta reunir cobertura suficiente; la desviación PER corregida puede cambiar el margen de seguridad, Full Ratio y la selección. Conviene repetir los backtests que tengan activo el filtro fundamental y comparar con la misma lista, rango, temporalidad y configuración. Los resultados no deben compararse directamente si cambiaron proveedor, cobertura o fechas de publicación.

El dashboard `/fundamentals` y `/fundamentals/<symbol>` son vistas de solo lectura para los símbolos configurados: resumen de cobertura/estado, histórico normalizado, gráfico EPS y métricas guardadas. No descargan datos ni recalculan ratios. Se añadieron ayudas contextuales para el filtro, cobertura, proveedores, reportedDate, valoración y bootstrap. La retirada de las funciones legacy sigue pendiente, pero las dos cachés ya están físicamente separadas.

### Pendiente posterior - Rendimiento, scheduler y limpieza legacy

**Estado:** pendiente.

Las optimizaciones de rendimiento no deben alterar resultados. El scheduler puede afectar a cuándo se ejecutan procesos, no a la lógica matemática de una estrategia. Cualquier excepción detectada se documentará expresamente.

## 13. Regla de mantenimiento de este documento

Al cerrar cada bloque del plan se debe añadir una entrada que indique:

1. qué se ha cambiado en términos comprensibles para una persona no técnica;
2. si cambia o no el comportamiento de una estrategia;
3. qué configuraciones pueden verse afectadas;
4. qué métricas podrían variar;
5. si deben reejecutarse backtests históricos;
6. commit o checkpoint que introduce el cambio;
7. incertidumbres o aspectos todavía pendientes.

Si un bloque no tiene impacto funcional esperado, debe registrarse igualmente con la frase **“sin impacto funcional esperado sobre los resultados de las estrategias”**.

## 14. Actualización de impacto — noviembre y diciembre de 2026

| Hito (validación en desarrollo, no despliegue acreditado) | Impacto para el usuario y resultados | Referencia y límites |
|---|---|---|
| Persistencia atómica y retención | Guardado de tandas completas; eliminación autorizada posterior. Puede cambiar qué resultados se conservan, no su cálculo esperado. | 3a3ec56, 917211e, f7a0cc7; revisar concurrencia, IDs y recuperación antes de borrados reales. |
| EMA unificada | Una interfaz EMA con señales OR y filtros AND independientes. Configuraciones clásicas/v2 no deben reinterpretarse automáticamente. | b3ece43; tandas 60/61 coincidentes en escenario observado, no equivalencia universal. Repetir comparativas si cambia semántica. |
| Posición inicial de diagnóstico | Compra excepcional inicial opcional; modifica resultados cuando se activa. No comparar directamente con estrategia normal. | ab7b171; pendiente auditar ejecución efectiva y repetición. |
| Migración y lanzadores ENVY | Sin impacto funcional esperado sobre los resultados de las estrategias; equivalencia entre equipos no demostrada. | 9384741, 323776e; restauración SQL pendiente. |
| Historial compacto | Sin impacto funcional esperado sobre los resultados de las estrategias; detalle y exportación conservados. | d416c5b; borrado no probado. |
| Monitorización scheduler | Sin impacto funcional esperado sobre los resultados de las estrategias; cambia presentación y consultas, no acredita ejecución ni correo. | bd81466; no activar antes de auditar. |
| Limpieza, exclusiones y documentación | Sin impacto funcional esperado sobre los resultados de las estrategias. | 52182bc, a9db478; 425 pruebas en 16,42 s. |
| Reorganización documental y prioridades | Sin impacto funcional esperado sobre los resultados de las estrategias; propuesta exclusivamente documental. | Commit pendiente; no modifica código ni requiere repetir backtests por sí misma. |

Mantener este registro por incremento, distinguiendo siempre validación en ENVY y despliegue autorizado en producción.
