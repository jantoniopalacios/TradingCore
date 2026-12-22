# Manual de Usuario de TradingCore

**Última actualización:** 14/12/2026
**Audiencia:** usuarios de la interfaz web de TradingCore
**Alcance:** uso funcional de la aplicación. No incluye instalación, arranque/parada del servidor, Git, PowerShell, PostgreSQL, código fuente ni tareas de administración.

---

## 1. Objetivo del manual

Este manual explica cómo utilizar TradingCore desde la interfaz web para configurar una estrategia, seleccionar activos, ejecutar backtests, revisar resultados, consultar gráficos e interpretar las principales opciones disponibles.

El usuario normal no necesita conocer cómo está desplegada la aplicación ni cómo se mantiene técnicamente. Si la aplicación no está disponible, no permite iniciar sesión o muestra un error de infraestructura, debe comunicarlo al administrador.

La ayuda contextual integrada en cada pestaña complementa este manual. Cuando exista una duda sobre un parámetro concreto, puede utilizarse el botón **Ayuda** de la pestaña correspondiente.

---

## 2. Qué puede hacer un usuario

Desde la interfaz web, un usuario puede, según las opciones habilitadas en su cuenta:

- iniciar sesión;
- seleccionar símbolos y periodo de análisis;
- configurar parámetros globales de la estrategia;
- activar y configurar indicadores técnicos;
- configurar mecanismos de protección de posiciones;
- guardar su configuración;
- lanzar un backtest;
- seguir el progreso de la ejecución;
- revisar el historial de resultados;
- consultar operaciones y gráficos;
- configurar notificaciones disponibles para su usuario;
- consultar este manual y las ayudas contextuales.

Las tareas de administración del servidor, usuarios, procesos, base de datos, código fuente y despliegue corresponden al administrador.

---

## 3. Acceso e inicio de sesión

1. Abra en el navegador la dirección de TradingCore proporcionada por el administrador.
2. Introduzca sus credenciales.
3. Tras autenticarse, accederá a la pantalla principal.

Si las credenciales no funcionan o la aplicación no responde, no intente reiniciar servicios ni modificar ficheros. Contacte con el administrador.

---

## 4. Recorrido general por la interfaz

La interfaz web se organiza en pestañas y subpestañas. Las principales áreas funcionales son:

- **Configuración**: parámetros globales e indicadores de la estrategia.
- **Símbolos**: activos y temporalidad del backtest.
- **Historial**: ejecuciones anteriores y resultados guardados.
- **Gráficos**: representación visual de precios, indicadores y operaciones.
- **Ficheros / Documentación**: acceso a documentación permitida para el usuario.

Dentro de **Configuración** existen subpestañas para:

- Global;
- EMA;
- RSI;
- MACD;
- ATR;
- Estocástico;
- Bollinger;
- Volumen / Margen de Seguridad (MoS).

Cambiar de una subpestaña a otra no guarda automáticamente los cambios en la base de datos. Los valores se mantienen en el formulario mientras no se recargue la página.

---

## 5. Guardar la configuración

El botón **Guardar Config** guarda la configuración actual del usuario.

### Cuándo conviene guardar

Guarde la configuración:

- después de realizar cambios que quiera conservar;
- antes de una acción que pueda recargar la pantalla;
- antes de cerrar sesión;
- antes de salir de la aplicación.

Cambiar entre subpestañas no obliga a guardar inmediatamente, pero una recarga puede hacer que se pierdan cambios todavía no persistidos.

### Fecha final

La fecha final del backtest se inicializa normalmente con el día anterior. Si se modifica manualmente para una ejecución, ese valor se utiliza en dicha ejecución y queda asociado a los resultados, aunque no forme parte de la configuración persistente habitual del usuario.

---

## 6. Configuración global

La pestaña **Global** reúne los parámetros generales que afectan a toda la estrategia.

Entre los parámetros habituales se encuentran:

- **Capital inicial (`cash`)**: capital con el que comienza la simulación.
- **Comisión (`commission`)**: coste aplicado a las operaciones simuladas.
- **Intervalo / temporalidad**: frecuencia de los datos utilizados, por ejemplo diario o semanal.
- **Stop / trailing base**: porcentaje de protección aplicado durante la evolución de una posición.
- **Notificación por correo**: permite solicitar una notificación al finalizar cuando esta función está habilitada.

Estos parámetros afectan al contexto de ejecución y gestión de riesgo, pero no todos generan señales de compra o venta.

---

## 7. Cómo interpreta TradingCore las señales

TradingCore combina varios tipos de condiciones. Para entender una estrategia conviene distinguir tres conceptos:

### 7.1 Señales de entrada

Son condiciones capaces de proponer una compra. Algunos indicadores pueden actuar como una vía de entrada propia.

### 7.2 Filtros

Un filtro no tiene por qué generar una compra por sí mismo. Puede limitar o bloquear una entrada propuesta por otra condición.

### 7.3 Señales de salida y protecciones

Las ventas pueden deberse a señales técnicas o a mecanismos de protección de la posición, como stop, trailing, break-even o swing.

Por tanto, activar más indicadores no significa necesariamente generar más compras. Algunos indicadores añaden señales y otros endurecen las condiciones de entrada.

---

## 8. Estrategia base y comportamiento B&H

Cuando no existe una señal técnica de compra activa, TradingCore puede utilizar una lógica base de entrada apoyada en la situación favorable de la EMA lenta.

Regla práctica:

- si no existen señales técnicas de entrada activas, la estrategia base puede actuar;
- al activar una señal técnica de entrada, dicha vía pasa a formar parte de la lógica de compra;
- los filtros globales siguen pudiendo bloquear una compra aunque exista una señal favorable.

El comportamiento exacto depende de los indicadores y filtros activados simultáneamente.

---

## 9. EMA

La **EMA (Exponential Moving Average)** es una media móvil que da más peso a los precios recientes. TradingCore utiliza una EMA rápida y una EMA lenta para identificar tendencia y cambios de dirección.

### Parámetros principales

- **Periodo EMA lenta**: controla la sensibilidad de la tendencia principal.
- **Periodo EMA rápida**: interviene especialmente en la lógica de cruce.
- **Cruce EMA**: puede utilizarse como señal de compra.
- **EMA lenta en mínimo**: puede actuar como condición de compra.
- **EMA lenta ascendente**: puede actuar como condición de compra.
- **EMA lenta en máximo**: puede utilizarse como condición de venta.
- **EMA lenta descendente**: puede utilizarse como condición de venta.

### Interpretación

Una EMA con periodos cortos reacciona antes a los cambios del precio, pero también puede producir más ruido. Una EMA con periodos largos es más estable, pero responde más tarde.

Use el botón **Ayuda** de la pestaña EMA para consultar las condiciones exactas configurables en la versión actual.

---

## 10. RSI

El **RSI (Relative Strength Index)** es un oscilador que mide la fuerza relativa del movimiento del precio.

### Parámetros principales

- **Periodo RSI**: número de velas utilizado para calcular el indicador.
- **Nivel bajo**: zona utilizada para condiciones asociadas a sobreventa.
- **Nivel alto**: zona utilizada para condiciones asociadas a sobrecompra.
- **Mínimo**: puede actuar como señal de compra.
- **Ascendente**: puede actuar como señal de compra.
- **Máximo**: puede actuar como señal de venta.
- **Descendente**: puede actuar como señal de venta.
- **Umbral de fuerza (`rsi_strength_threshold`)**: funciona como filtro global de fuerza y puede bloquear compras.

### Punto importante

El umbral de fuerza puede impedir una compra incluso cuando otra condición técnica sea favorable. Por ello debe interpretarse como un filtro adicional y no como una señal de entrada independiente.

El RSI también puede intervenir en configuraciones de trailing dinámico cuando esa opción está activada.

---

## 11. MACD

El **MACD (Moving Average Convergence Divergence)** compara una media exponencial rápida con una lenta y utiliza una línea de señal para identificar cambios de impulso. TradingCore permite elegir de forma independiente la lógica de compra y la de venta.

### Parámetros principales

- **Periodo rápido**: periodo de la EMA rápida.
- **Periodo lento**: periodo de la EMA lenta.
- **Periodo de señal**: periodo utilizado para calcular la línea Signal.
- **Lógica de compra**: `Cruce Up`, `Histograma Buy` o `Ninguna`.
- **Lógica de venta**: `Cruce Down`, `Histograma Sell` o `Ninguna`.

### Lógicas de compra

- **Cruce Up**: genera señal cuando la línea MACD cruza al alza la línea Signal.
- **Histograma Buy**: genera señal cuando el histograma pasa de cero o negativo a positivo.
- **Ninguna**: MACD no genera señales de compra. El indicador puede seguir activo para cálculo y visualización.

### Lógicas de venta

- **Cruce Down**: genera señal cuando la línea MACD cruza a la baja la línea Signal.
- **Histograma Sell**: genera señal cuando el histograma pasa de cero o positivo a negativo.
- **Ninguna**: MACD no genera señales de venta.

Las opciones de compra y venta son independientes. Por ejemplo, puede utilizarse `Cruce Up` para entrar y `Histograma Sell` para salir. Si la lógica de compra está en **Ninguna**, tener MACD activado no se considera por sí solo una vía técnica de compra y no desplaza el comportamiento de respaldo Buy & Hold.

Use el botón **Ayuda** de la pestaña MACD para consultar estas condiciones mientras configura la estrategia.

---

## 12. ATR

El **ATR (Average True Range)** mide volatilidad. En TradingCore se utiliza como filtro de rango de volatilidad aceptable.

### Funcionamiento práctico

- Si el ATR está dentro del rango configurado, no bloquea la entrada por este criterio.
- Si el ATR queda fuera del rango aceptado, la compra puede quedar bloqueada.
- Actúa como filtro y no como señal de compra independiente.

Puede ser útil para evitar operaciones en periodos excesivamente planos o excesivamente volátiles.

---

## 13. Estocástico

El oscilador **Estocástico** compara el cierre actual con el rango reciente del precio. TradingCore permite configurar tres variantes independientes: **Fast**, **Mid** y **Slow**.

Para cada variante puede seleccionarse una única lógica de compra y una única lógica de venta:

- **Compra - Mínimo**: exige que el estado de esa variante esté en mínimo.
- **Compra - Ascendente**: exige que el estado esté ascendiendo.
- **Compra - Ninguna**: esa variante no genera señal de compra.
- **Venta - Máximo**: genera salida cuando el estado está en máximo.
- **Venta - Descendente**: genera salida cuando el estado está descendiendo.
- **Venta - Ninguna**: esa variante no genera señal de venta.

La opción **Ninguna** desactiva la señal de ese lado; no debe interpretarse como una condición que se cumple automáticamente. Las variantes Fast, Mid y Slow se evalúan de forma independiente según su configuración.

## 14. Bandas de Bollinger

Las **Bandas de Bollinger** crean una envolvente alrededor de una media móvil central utilizando la volatilidad del precio.

En la lógica de compra validada actualmente, Bollinger solo aporta una señal técnica cuando está activo **y** `bb_buy_crossover` está habilitado. La señal se produce cuando el precio cruza al alza la banda inferior, confirmando una reversión desde esa zona.

Si `bb_buy_crossover` está desactivado, Bollinger no genera una compra por simple toque o permanencia bajo la banda inferior y no desplaza por sí solo la vía de respaldo Buy & Hold.

Con `bb_sell_crossover` activado, Bollinger genera una salida técnica cuando el precio cruza a la baja la banda superior o cuando cruza a la baja la SMA central.

### 14.1 Momentum (ROC)

Momentum mide el cambio porcentual del cierre respecto a n velas anteriores: 100 × (cierre actual / cierre anterior de n velas − 1). EMA-MOM suaviza esa serie mediante una media exponencial de m velas. Los periodos iniciales son 14 y 9; dependen de la temporalidad seleccionada. No se producen condiciones que requieran datos todavía no válidos. No existe un calentamiento previo adicional al periodo solicitado.

Active Momentum para utilizarlo en decisiones. Cada condición de compra o venta tiene tres roles: OFF (ignorada), Señal (al menos una señal del bloque debe cumplirse) o Filtro (todos los filtros internos del bloque deben cumplirse). Un filtro interno no genera señal por sí solo ni bloquea otras familias. Las ocho parejas de condiciones son: cruce de cero, signo positivo/negativo, ascenso/descenso, mínimo/máximo local confirmado en la vela siguiente, cruce con EMA-MOM, posición por encima/debajo de EMA-MOM, signo de EMA-MOM y ascenso/descenso de EMA-MOM.

Los cuatro filtros globales de compra (MOM positivo, ascendente, superior a EMA-MOM y EMA-MOM ascendente) exigen todas las condiciones seleccionadas también para entradas de otros indicadores o B&H ordinario; no impiden ventas ni stops. La posición inicial de diagnóstico es excepcional. Desactivar Momentum anula sus señales y filtros, incluso si quedan seleccionados.

Ejemplos de configuración para backtests, no recomendaciones de inversión:

- Cruce de cero: compra cruce alcista y venta cruce bajista como Señal; demás condiciones OFF.
- Cruce de media: compra cruce alcista MOM/EMA-MOM como Señal y MOM positivo como Filtro; venta cruce bajista como Señal.
- Confirmación EMA: todas las condiciones internas MOM OFF y filtro global MOM positivo activado, junto a una estrategia EMA.
- Salida adicional: conservar la entrada existente y habilitar cruce bajista MOM/EMA-MOM como Señal de venta.

El botón Ayuda y las explicaciones al pasar el ratón complementan estas instrucciones. El gráfico muestra ambas curvas con nivel cero y periodos. Las señales se evalúan sobre velas disponibles; la ejecución puede ocurrir en una vela posterior según el modelo. En mercados laterales los cruces pueden ser frecuentes y generar costes.

## 15. Volumen

El filtro de **Volumen** confirma que una posible entrada tenga suficiente participación del mercado. En la implementación actual utiliza como referencia una **SMA de volumen (V-SMA)**.

La condición base exige que el volumen actual sea superior a:

`V-SMA × volume_avg_multiplier`

Además pueden activarse estados adicionales. `volume_minimo` exige que la V-SMA esté en mínimo dentro de la ventana configurada y `volume_ascendente` exige que la V-SMA esté realmente en tendencia ascendente.

El antiguo contador interno de veces que el volumen superaba su media ya no define el estado "ascendente". Si se seleccionan varios estados de volumen, basta con que se cumpla uno de los estados seleccionados, además de cumplirse siempre el umbral de nivel.

Volumen actúa como filtro de entrada: no crea por sí solo una compra si no existe antes una señal técnica válida.

## 16. Margen de Seguridad (MoS)

El **Margen de Seguridad (MoS)** se calcula globalmente para cada activo en el módulo fundamental. Cada usuario configura si su estrategia lo usa como filtro y con qué parámetros. Cuando está activo, exige que el valor global de MoS supere `margen_seguridad_threshold`.

Pueden añadirse dos confirmaciones:

- **`margen_seguridad_minimo`**: exige que el MoS esté en estado mínimo.
- **`margen_seguridad_ascendente`**: exige que el MoS esté ascendiendo.

Las confirmaciones activadas se combinan con lógica **AND**: si se activan mínimo y ascendente, ambas deben cumplirse además del umbral. Si faltan los datos necesarios de MoS, el filtro activo bloquea la entrada.

MoS se aplica como filtro **AND posterior** a una señal técnica de compra: puede autorizarla o bloquearla, pero no genera por sí solo una señal de compra ni una señal de venta independiente. `margen_seguridad_threshold`, `margen_seguridad_minimo` y `margen_seguridad_ascendente` pertenecen a la configuración de cada usuario. Es distinto del filtrado fundamental previo del universo de símbolos.

## 17. Cómo se combinan los indicadores

No debe interpretarse cada indicador de forma aislada. El resultado depende del conjunto de señales y filtros activos.

Un ejemplo conceptual:

1. EMA o RSI detectan una condición que podría proponer una compra.
2. El filtro global de RSI comprueba que exista suficiente fuerza.
3. ATR comprueba que la volatilidad esté dentro del rango permitido.
4. Volumen puede exigir confirmación de actividad.
5. MoS puede exigir una valoración fundamental suficientemente atractiva.
6. Si todos los filtros obligatorios son favorables, se permite la entrada.

Una estrategia con muchos filtros suele realizar menos operaciones. Una estrategia con menos filtros puede realizar más operaciones, pero estar más expuesta a señales débiles.

---

## 18. Stops y protección de posiciones

TradingCore puede combinar varias protecciones sobre una misma posición. Estas protecciones no son necesariamente excluyentes: pueden coexistir y endurecer el nivel de stop.

### 18.1 Trailing stop

El trailing acompaña al precio cuando la posición evoluciona favorablemente. El stop puede subir o mantenerse, pero no debe relajarse bajando a un nivel menos protector.

### 18.2 Trailing dinámico según RSI

Cuando está activado, el porcentaje de trailing puede cambiar en función del nivel del RSI.

### 18.3 Break-even

En la implementación actual, el parámetro `breakeven_trigger_pct` se utiliza para calcular un suelo de protección respecto al precio de entrada:

`precio_entrada × (1 - porcentaje)`

No debe interpretarse como un porcentaje mínimo de beneficio necesario para "activar" el break-even.

Ejemplo conceptual: con una entrada a 100 y un porcentaje del 2 %, el suelo calculado es 98.

### 18.4 Stop por swing

El stop por swing utiliza mínimos recientes y un margen configurable. Si propone un nivel más protector que otros stops activos, puede convertirse en el stop efectivo.

### Regla práctica

Cuando hay varios niveles candidatos, el sistema busca conservar el nivel más protector compatible con la lógica implementada.

---

## 19. Selección de símbolos y temporalidad

Antes de lanzar un backtest:

1. seleccione los símbolos que desea analizar;
2. confirme el intervalo o temporalidad;
3. revise el rango de fechas;
4. compruebe que la configuración de indicadores es la deseada;
5. guarde la configuración si quiere conservar los cambios.

Cuando el filtro fundamental está activo, se aplica a los mismos símbolos seleccionados para el backtest, sin ampliar esa lista. La selección fundamental usa la fecha global más reciente disponible; un resultado no evaluable por datos insuficientes no equivale a un activo desestimado por sus métricas.

### Filtro fundamental y dashboard

El switch **Filtro Fundamental** hace que el backtest intente actualizar la información fundamental de los símbolos seleccionados. Yahoo mantiene la actualización operativa y Alpha Vantage aporta histórico cuando el administrador ha configurado `ALPHA_VANTAGE_KEY`. Si no existe esa variable, se omite el bootstrap Alpha Vantage; el backtest puede continuar con los datos disponibles.

Desde **Fundamentales** se accede a `/fundamentals`; al seleccionar un símbolo se abre `/fundamentals/<symbol>`. El dashboard solo muestra símbolos configurados para el usuario y es de solo lectura: muestra datos almacenados, no descarga proveedores ni recalcula ratios.

La **Cobertura** representa periodos EPS históricos de la caché normalizada, no la existencia de una valoración: 0 = Sin datos; 1–3 = Cobertura insuficiente; 4–19 = Cobertura parcial; 20 o más = Cobertura suficiente. LTM EPS resume cuatro trimestres completos y necesita cuatro periodos válidos. PER M5Y es una media de 20 PER trimestrales válidos; **No calculado** no significa necesariamente que exista un error. La disponibilidad de métricas Full Ratio se muestra aparte.

`fiscal_date` identifica el periodo contable. `reportedDate` es la fecha de publicación: el backtest no considera el dato disponible antes de esa fecha para evitar look-ahead. El estado Bootstrap describe el progreso de la carga histórica; el icono de ayuda junto al estado explica cada valor.

La temporalidad modifica la serie de datos utilizada por todos los indicadores. Una configuración diaria y una semanal pueden producir resultados muy distintos aunque el resto de parámetros sea idéntico.

---

## 20. Lanzar un backtest

Una vez revisada la configuración:

1. seleccione los símbolos;
2. revise los parámetros globales;
3. active los indicadores deseados;
4. pulse **Lanzar Backtest**.

Durante la ejecución se muestra un modal de progreso con:

- fase actual;
- porcentaje de avance;
- mensajes o bitácora de eventos;
- estado final de la ejecución.

El botón **OK** permanece bloqueado hasta que la ejecución termina o se produce un error. Al cerrar el modal una vez finalizado, la pantalla se actualiza para reflejar el historial más reciente.

No es necesario refrescar manualmente la página para comprobar si el backtest ha terminado.

---

## 21. Interpretar los resultados

Los resultados deben analizarse conjuntamente. Una única métrica no permite valorar una estrategia por sí sola.

Entre las métricas habituales pueden encontrarse:

- rentabilidad;
- número de operaciones;
- porcentaje de operaciones ganadoras;
- beneficio y pérdida;
- drawdown;
- evolución temporal;
- comparación con la estrategia base o referencia disponible.

### Rentabilidad

Indica la variación del capital durante el periodo simulado.

### Número de operaciones

Permite saber si el resultado procede de muchas operaciones o de unos pocos casos aislados.

### Win Rate

Es la proporción de operaciones positivas. Un Win Rate alto no implica necesariamente una estrategia mejor si las pérdidas medias son mucho mayores que las ganancias medias.

### Drawdown

Representa una caída desde un máximo previo de la curva de capital. Es una medida importante del riesgo experimentado durante la simulación.

---

## 22. Revisar operaciones

Al analizar operaciones individuales, revise al menos:

- fecha de entrada;
- fecha de salida;
- precio de entrada;
- precio de salida;
- resultado de la operación;
- motivo técnico registrado para la entrada o salida;
- stop aplicado cuando corresponda.

Las razones técnicas ayudan a entender qué indicadores o protecciones intervinieron en cada operación.

---

## 23. Gráficos

El visor de gráficos permite revisar visualmente la evolución del activo y relacionarla con las operaciones generadas por la estrategia.

Al interpretar un gráfico:

1. identifique la tendencia general del precio;
2. localice las entradas y salidas;
3. observe la situación de los indicadores activos;
4. compruebe si las salidas coinciden con señales técnicas o stops;
5. compare el comportamiento visual con las métricas del backtest.

En los resultados compatibles con el modelo de ejecución vigente, el gráfico
se recalcula con la configuración guardada y los datos disponibles actualmente.
La cabecera indica si coinciden las métricas, el diario y el estado final o si
hay discrepancias. No constituye una instantánea original. Los resultados
antiguos pueden mostrar un gráfico almacenado con una advertencia y paneles
incompletos; para un análisis actualizado puede ejecutarse otro backtest.

Equity aparece encima del precio incluso cuando no hay operaciones cerradas.
Las EMA se superponen al precio y otros indicadores pueden tener paneles
propios. Compra y Venta son propuestas resultantes de la simulación, no
operaciones de una cartera real. Una compra sin venta posterior puede indicar
una posición abierta. El Stop Loss se muestra escalonado durante la posición;
el cursor permite consultar los motivos y la vigencia de sus actualizaciones.
El precio de salida puede diferir del stop en un salto de cotización.
Las señales pendientes no añaden marcadores de operaciones.
La pestaña del navegador identifica símbolo, intervalo, estrategia y tanda.
Consultar gráficos no modifica el historial; la retención autorizada de tandas
continúa aplicándose al ejecutar nuevos backtests.

Los gráficos son una herramienta de análisis complementaria; no sustituyen la revisión de resultados y operaciones.

---

## 24. Historial

La pestaña **Historial** permite consultar ejecuciones ya guardadas.

Utilícela para:

- revisar backtests anteriores;
- comparar configuraciones y periodos;
- volver a consultar métricas;
- acceder a resultados y gráficos disponibles;
- verificar la configuración utilizada en una ejecución concreta.

Cuando compare dos backtests, compruebe que símbolos, fechas, intervalo, capital, comisiones e indicadores sean comparables.

### Consultar una tanda y el detalle de un activo

Pulse la fila de la tanda para desplegar sus activos. Las cabeceras permiten ordenar el listado en sentido ascendente o descendente; el resumen inferior permanece visible y no varía al cambiar el orden. La rentabilidad y Buy & Hold (B&H) del resumen son medias por activo con cobertura completa, no la rentabilidad de una cartera compartida. Δ B&H expresa la diferencia en puntos porcentuales. Win Rate agregado pondera por operaciones cerradas acreditadas. N/D indica un dato no disponible o no definido, no un cero.

Pulse el símbolo o la fila de un activo para abrir su ventana de detalle:

- **Resumen:** rentabilidad, B&H, patrimonio, PnL neto realizado, latente bruto, comisiones de cierres y estadísticas de la estrategia. El PnL neto de las ventas ya incluye sus comisiones; el latente es bruto. No sumar ambos como una conciliación garantizada de patrimonio.
- **Operaciones:** una fila por operación identificada de compra y venta o posición abierta acreditada. El Último SL muestra el último nivel registrado para una operación cerrada o el stop vigente simulado para una abierta. Despliegue el detalle para revisar las señales, el SL inicial y sus actualizaciones.
- **Posición final:** estado simulado a fecha del último dato, cantidad de unidades, precio, stop, valor de mercado, rentabilidad latente y señales pendientes no ejecutadas. No representa posiciones de una cuenta real.
- **Diario:** registros cronológicos SQL; filtre todos, compras y ventas o cambios de SL. Los ACT_SL son eventos de gestión, no operaciones económicas adicionales. El contexto muestra los valores registrados y permite desplegar el JSON completo.
- **Configuración:** parámetros guardados del resultado. Ver por categorías permite consultar y cargar la configuración en el formulario; Volver al detalle recupera la misma pestaña y activo sin cargarla. Cargar una configuración no ejecuta por sí solo un nuevo backtest.

El gráfico se abre en una pestaña independiente desde el listado o el detalle, de modo que se pueden comparar estrategias. Los históricos anteriores a la captura de métricas o estado final conservan los datos SQL disponibles y su diario, sin reconstrucción de operaciones ni atribución de datos no acreditados. Las descargas y reglas de retención se mantienen.


---

### 24.1 Exportaciones CSV de operaciones

Desde Historial SQL, utilice la descarga de una tanda o, si es administrador, la exportación global. Los iconos de ayuda junto a las descargas abren las guías correspondientes. El CSV individual contiene 35 columnas; el global añade las claves dinámicas ordenadas por nombre entre las 11 originales y las 15 fundamentales, seguidas de nueve columnas Momentum. Cada fila es un registro de compra, venta o gestión (ACT_SL), no necesariamente una operación cerrada. Importe con separador punto y coma, respetando comillas y nombres exactos; no divida manualmente las filas por punto y coma. Los valores estructurados pueden ser JSON. Los consumidores externos deben localizar columnas por nombre exacto y revisar posibles colisiones de nombres dinámicos; END_DATE y end_date son distintas. Preserve el archivo original y evite convertir automáticamente fechas, porcentajes y ceros iniciales. Los ejemplos no son recomendaciones.

#### Columnas fijas de ambas descargas

| Columna (individual / global cuando difiere) | Definición, unidad, ejemplo e interpretación |
|---|---|
| `Usuario / Usuario Propietario` | Identidad textual. Ej.: ana. Individual: usuario de sesión, incluso si un administrador descarga una tanda ajena. Global: propietario. Vacío: identidad no disponible. |
| `Tanda / ID Tanda` | Identificador entero de la tanda, por usuario. Ej.: 96. No es un identificador global ni garantiza orden cronológico. |
| `Activo` | Símbolo exacto del activo. Ej.: SAN.MC. No confundir símbolos de mercados distintos. |
| `Tipo` | Registro de COMPRA o VENTA. Cada fila es un registro operativo, no necesariamente una operación completa. |
| `Fecha` | Fecha operativa registrada. Ej.: 2025-06-15. No acredita la fecha/hora de ejecución efectiva. |
| `Entrada` | Precio de entrada registrado, en unidades monetarias por acción. Ej.: 100. No acredita precio efectivo de ejecución. |
| `Salida` | Precio de salida registrado, en unidades monetarias por acción. Ej.: 105. Puede faltar en una compra. |
| `PnL_Abs` | Beneficio o pérdida absoluta almacenada, en unidades monetarias. Ej.: 5. No recalcular solo con Entrada y Salida: cantidad y costes pueden influir. |
| `Retorno_Pct` | Retorno almacenado. Ej.: 5 para 5 % en la vía porcentual habitual. La escala de rutas históricas alternativas no está auditada; no aplicar conversiones automáticas. |
| `Trigger` | Desencadenante textual extraído de Signal_Context. Ej.: RSI. Vacío si no existe o no puede extraerse. |
| `Signal_Context` | Contexto técnico almacenado, normalmente JSON. Ej.: {"trigger":"RSI"}. Puede faltar o contener texto no interpretable como JSON. |
| `EPS_Diluido` | EPS del último trimestre fiscal utilizable de la serie elegida, moneda por acción; ej.: 1,5. Puede ser negativo o cero. Vacío sin EPS válido. |
| `LTM_EPS` | Suma de cuatro EPS trimestrales consecutivos; moneda por acción. Ej.: 1 + 1 + 1,5 + 1,5 = 5. Vacío si faltan trimestres o la suma no es válida. |
| `LTM_EPS_Pct` | 100 × (LTM actual / LTM anterior − 1); %. Ej.: 5 frente a 4 = 25 %. Dos ventanas consecutivas desplazadas un trimestre (cinco EPS); no es interanual. Vacío si falta una ventana o el anterior es cero. Con base negativa el signo puede ser engañoso. |
| `PER` | Precio de referencia / LTM EPS; veces. Ej.: 100 / 5 = 20. Vacío si LTM no positivo, precio ausente, inválido o demasiado antiguo, o ratio inválido. |
| `PER_M5Y` | Media de 20 PER trimestrales válidos; veces. Ej.: veinte valores de 25 dan 25. Requiere 23 EPS consecutivos y precios de cierre fiscal o sesión anterior. Vacío si falta alguno o la media no es válida. |
| `PER_vs_M5Y_Pct` | 100 × (PER − PER_M5Y) / PER_M5Y; %. Ej.: 20 frente a 25 = −20 %. Negativo: inferior a su media. Vacío sin ambos PER válidos. |
| `MoS` | LTM_EPS_Pct − PER_vs_M5Y_Pct; puntos porcentuales. Ej.: 25 − (−20) = 45. Métrica propia, no descuento frente a valor intrínseco. Vacío si falta un componente. |
| `Full_Ratio` | MoS / PER; índice propio. Ej.: 45 / 20 = 2,25. Vacío sin ambos valores válidos. No es una orden de compra o venta. |
| `Fund_Fecha_Publicacion` | Fecha ISO de publicación del EPS elegido; ej.: 2025-04-30. Anterior al día operativo. Vacío sin EPS elegido. |
| `Fund_Proveedor` | Proveedor de la serie EPS; ej.: yahoo o alpha_vantage. Vacío sin serie elegida. |
| `Fund_Antiguedad_Dias` | Días naturales desde publicación hasta fecha operativa; ej.: 46. Vacío sin EPS elegido. |
| `Fund_Estado` | Estado textual de disponibilidad de métricas; ej.: RECONSTRUIDO_PARCIAL. No mide calidad del activo ni fiabilidad histórica. |
| `Fund_Observaciones` | Avisos y motivos de ausencia separados por \|. Ej.: EPS_POCO_RECIENTE o LTM_EPS:MENOS_DE_4_TRIMESTRES_CONSECUTIVOS. Revisar incluso en reconstrucciones completas. |
| `Fund_Precio_Referencia` | Cierre diario local anterior al día operativo, moneda por acción; ej.: 100. No es Entrada ni Salida. Vacío si no se obtiene PER válido. |
| `Fund_Fecha_Precio` | Fecha ISO del cierre de referencia; ej.: 2025-06-13. Vacío si no se obtiene PER válido. |

| `Momentum` | ROC del cierre, %. |
| `Momentum_EMA` | EMA del ROC, %. |
| `Momentum_Diferencia` | MOM menos EMA-MOM, puntos porcentuales. |
| `Momentum_Variacion` | MOM actual menos anterior, puntos porcentuales. |
| `Momentum_EMA_Variacion` | EMA-MOM actual menos anterior, puntos porcentuales. |
| `Momentum_Periodo` | Número de velas del ROC. |
| `Momentum_EMA_Periodo` | Número de velas de EMA-MOM. |
| `Momentum_Fecha_Referencia` | Etiqueta de la vela de referencia, no necesariamente fecha de ejecución. |
| `Momentum_Origen` | ORIGINAL, RECONSTRUIDO o NO_DISPONIBLE. |

ORIGINAL procede del contexto técnico registrado; RECONSTRUIDO se calcula con OHLCV local y periodos de la configuración (14/9 si no constan). Puede existir incluso con Momentum desactivado. No garantiza equivalencia histórica universal. En stops se evita confundir el momento de establecimiento de la protección con el de ejecución; en temporalidades no diarias sin fecha de señal acreditada pueden quedar campos vacíos. Los históricos antiguos no se completan artificialmente. Un campo EMA puede faltar durante el arranque aun con ROC disponible. Las ayudas CSV describen las 35 columnas fijas y los parámetros dinámicos de Momentum.

Parámetros dinámicos de Momentum (solo CSV global):

- `momentum_active`: Activa la intervención operativa del indicador. Formato: Booleano.
- `momentum_period`: Periodo ROC (14 por defecto). Formato: Velas.
- `momentum_ema_period`: Periodo EMA-MOM (9 por defecto). Formato: Velas.
- `momentum_buy_cross_zero_up`: Cruce alcista de cero: condición de compra. Formato: off / signal / filter.
- `momentum_buy_positive`: MOM positivo: condición de compra. Formato: off / signal / filter.
- `momentum_buy_ascending`: MOM ascendente: condición de compra. Formato: off / signal / filter.
- `momentum_buy_minimum`: Mínimo confirmado: condición de compra. Formato: off / signal / filter.
- `momentum_buy_cross_ema_up`: Cruce alcista MOM/EMA-MOM: condición de compra. Formato: off / signal / filter.
- `momentum_buy_above_ema`: MOM superior a EMA-MOM: condición de compra. Formato: off / signal / filter.
- `momentum_buy_ema_positive`: EMA-MOM positiva: condición de compra. Formato: off / signal / filter.
- `momentum_buy_ema_ascending`: EMA-MOM ascendente: condición de compra. Formato: off / signal / filter.
- `momentum_sell_cross_zero_down`: Cruce bajista de cero: condición de venta. Formato: off / signal / filter.
- `momentum_sell_negative`: MOM negativo: condición de venta. Formato: off / signal / filter.
- `momentum_sell_descending`: MOM descendente: condición de venta. Formato: off / signal / filter.
- `momentum_sell_maximum`: Máximo confirmado: condición de venta. Formato: off / signal / filter.
- `momentum_sell_cross_ema_down`: Cruce bajista MOM/EMA-MOM: condición de venta. Formato: off / signal / filter.
- `momentum_sell_below_ema`: MOM inferior a EMA-MOM: condición de venta. Formato: off / signal / filter.
- `momentum_sell_ema_negative`: EMA-MOM negativa: condición de venta. Formato: off / signal / filter.
- `momentum_sell_ema_descending`: EMA-MOM descendente: condición de venta. Formato: off / signal / filter.
- `momentum_global_positive`: MOM positivo: filtro global de compra. Formato: Booleano.
- `momentum_global_ascending`: MOM ascendente: filtro global de compra. Formato: Booleano.
- `momentum_global_above_ema`: MOM superior a EMA-MOM: filtro global de compra. Formato: Booleano.
- `momentum_global_ema_ascending`: EMA-MOM ascendente: filtro global de compra. Formato: Booleano.

Los campos vacíos significan ausencia de un valor almacenado o calculable, no cero. Para las columnas originales no se garantiza la fecha ni precio efectivos de ejecución, ni una escala homogénea de retornos históricos. No deduzca PnL absoluto restando precios sin considerar tamaño y costes.

#### Estados, antigüedad y límites

- RECONSTRUIDO_COMPLETO: ocho métricas disponibles; RECONSTRUIDO_PARCIAL: una a siete; SIN_DATOS: ninguna sin error de fuente identificado; ERROR_FUENTE: ninguna con error de fuente.
- Antigüedad EPS: hasta 120 días sin aviso adicional; 121–180 poco reciente; 181–365 desactualizado; más de 365 muy desactualizado. No se eliminan automáticamente los EPS antiguos.
- La descarga reconstruye desde fuentes locales incluso sin filtro fundamental; no cambia resultados ni consulta proveedores. Publicaciones y cierres operativos estrictamente anteriores al día registrado; el cierre trimestral puede coincidir con fecha fiscal. Continuidad fiscal aproximada 70–110 días; precio como máximo siete días naturales anterior a su referencia. Se elige una serie por proveedor sin mezclarlas. Cálculos intermedios redondeados a dos decimales; EPS y precio de origen no se redondean aquí.
- No es una instantánea original acreditada: revisiones posteriores del EPS, ajustes retrospectivos de precios, moneda y base por acción pueden afectar resultados. reportedEPS de Alpha Vantage no tiene equivalencia diluida acreditada; Yahoo puede asociar fechas por heurística. El PER trimestral histórico usa EPS disponibles antes del día operativo, no necesariamente antes de cada cierre fiscal. No garantiza ausencia total de sesgo temporal. Las cifras pueden cambiar al actualizar fuentes. Esta reconstrucción es distinta del cálculo del filtro fundamental durante el backtest.

Ejemplo integrado: cinco EPS consecutivos de 0,5; 1; 1; 1,5; 1,5 dan LTM anterior 4 y actual 5; crecimiento 25 %. Con precio 100 y PER M5Y 25, PER = 20, desviación = −20 %, MoS = 45 pp y Full Ratio = 2,25. Si LTM anterior es −4 y actual −2, la fórmula devuelve −50 % aunque las pérdidas disminuyan; si es cero, la variación queda vacía. Una reconstrucción completa no garantiza fiabilidad ni una decisión de compra.

### 24.2 Diccionario del CSV global (solo administradores)

Los 271 nombres corresponden a la muestra de 297 columnas del 03/12/2026, no a un esquema fijo. Se exportan valores almacenados por resultado, no mediciones por vela. Una clave puede estar presente aun desactivada; un vacío puede significar clave ausente, nulo o cadena vacía, no cero, False ni valor predeterminado. Las unidades y ejemplos describen el código revisado, no garantizan la escala de cada configuración antigua. No inferir efectos de claves no acreditadas ni de versiones distintas. Si aparece una clave nueva, consultar al administrador. No compartir datos personales ni configuraciones ajenas.

En EMA v2 se exigen todas las condiciones activas de cada lado (AND); en v3 al menos una señal activa verdadera y todos los filtros activos verdaderos del mismo bloque. Los filtros internos no vetan por sí solos otras vías de compra. Separación con signo S = 100 × (rápida − lenta) / |lenta|; absoluta = |S|. Ejemplo: 105 y 100 dan +5 % y 5 %. Si lenta es cero o faltan datos no hay separación válida. Los extremos se confirman en la tercera vela; no se anticipan. La presencia de un rol no activa la condición. Para tendencia, cambio relativo = 100 × |actual − anterior| / |anterior|; para distancia, diferencia de separaciones absolutas en pp. El modo per_bar de tendencia compara cada par separado por lookback desplazado una vela; en distancia compara tramos separados por lookback. cumulative comprueba los tramos y el cambio total.

#### Global y operativo (20)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `END_DATE` | Interno / operativo | Clave alternativa de fecha final; end_date tiene prioridad cuando contiene valor. | Fecha | 2025-06-15 |
| `_FULL_EQUITY` | No acreditado | Clave interna histórica; no se acredita su significado ni escala. | No acreditada | No interpretar automáticamente |
| `cash` | Vigente | Capital inicial de simulación. | Moneda | 10000 |
| `commission` | Vigente | Comisión proporcional aplicada por el simulador; 0.002 representa 0,2 %. | Fracción | 0.002 |
| `destinatario_email` | Interno / operativo | Dirección de notificación; dato personal. | Texto | ana@example.invalid |
| `end_date` | Interno / operativo | Fecha final solicitada; no garantiza inclusión de esa sesión. | Fecha | 2025-06-15 |
| `enviar_mail` | Interno / operativo | Solicita notificación por correo. | Booleano | True / False |
| `filtro_fundamental` | Vigente | Activa selección fundamental del universo; no condiciona enriquecimiento CSV. | Booleano | True / False |
| `historial_retencion_autorizada` | Interno / operativo | Consentimiento para retención automática; no acredita borrado. | Booleano | True / False |
| `intervalo` | Interno / operativo | Temporalidad de las velas. | Código | 1d |
| `posicion_inicial_diagnostico` | Vigente | Compra inicial excepcional de diagnóstico por activo; no representa señal técnica normal. | Booleano | True / False |
| `riesgo_max_drawdown` | No acreditado | Límite declarado de drawdown global. No se acredita aplicación efectiva ni escala histórica. | No acreditada | 0 (ilustrativo) |
| `riesgo_max_trade` | No acreditado | Límite declarado de riesgo por operación. No se acredita aplicación efectiva ni escala histórica. | No acreditada | 0 (ilustrativo) |
| `start_date` | Interno / operativo | Fecha inicial solicitada. | Fecha | 2020-01-01 |
| `symbols_content` | Interno / operativo | Contenido textual asociado a selección de símbolos; no es una cotización. | Texto | SAN.MC |
| `tanda_id` | Interno / operativo | Identificador de tanda en configuración; no sustituye ID Tanda. | Entero | 96 |
| `tandas_historial_max` | Interno / operativo | Límite configurado de tandas conservadas, sujeto a consentimiento y reglas de retención. | Tandas | 5 |
| `ticker` | Interno / operativo | Símbolo de contexto; no sustituye Activo. | Texto | AAPL |
| `user_id` | Interno / operativo | Identificador interno de usuario. | Entero | 7 |
| `user_mode` | Interno / operativo | Identidad o modo de usuario de contexto. | Texto | ana |

#### ATR (4)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `atr_enabled` | Vigente | Activa filtro de volatilidad de entrada. | Booleano | True / False |
| `atr_max` | Vigente | Límite superior de ATR permitido. | Unidades de precio | 5 |
| `atr_min` | Vigente | Límite inferior de ATR permitido. | Unidades de precio | 2 |
| `atr_period` | Vigente | Ventana de cálculo del ATR. | Velas | 14 |

#### Bollinger (10)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `bb_active` | Vigente | Activa Bollinger. | Booleano | True / False |
| `bb_ascendente` | Histórico / efecto no acreditado | Flag asociado a SMA ascendente; no acredita señal actual. | Booleano | True / False |
| `bb_buy_crossover` | Vigente | Compra por cruce alcista del precio sobre banda inferior. | Booleano | True / False |
| `bb_descendente` | Histórico / efecto no acreditado | Flag asociado a SMA descendente; no acredita señal actual. | Booleano | True / False |
| `bb_maximo` | Histórico / efecto no acreditado | Flag asociado a precio sobre banda superior; no acredita señal actual. | Booleano | True / False |
| `bb_minimo` | Histórico / efecto no acreditado | Flag asociado a precio bajo banda inferior; no acredita señal actual. | Booleano | True / False |
| `bb_num_std` | Vigente | Ancho de bandas: SMA ± factor × desviación estándar. | Factor | 2 |
| `bb_sell_crossover` | Vigente | Venta por cruce bajista de banda superior o SMA central. | Booleano | True / False |
| `bb_window` | Vigente | Ventana de SMA central. | Velas | 20 |
| `bb_window_state` | Histórico / efecto no acreditado | Ventana conservada por compatibilidad; no participa en señales actuales. | Velas | 20 |

#### Protección y riesgo (8)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `breakeven_enabled` | Vigente | Habilita suelo de protección respecto a entrada. | Booleano | True / False |
| `breakeven_trigger_pct` | Vigente | Suelo = entrada × (1 − p); p se divide por 100 si valor > 1. No es disparador de beneficio. | Fracción o porcentaje según valor | 0.02 o 2 |
| `stoploss_percentage_below_close` | Vigente | Stop base = máximo de precio seguido × (1 − p). | Fracción | 0.05 |
| `stoploss_swing_buffer` | Vigente | Margen restado al mínimo swing. | Unidades de precio | 1 |
| `stoploss_swing_enabled` | Vigente | Habilita protección por mínimo reciente. | Booleano | True / False |
| `stoploss_swing_lookback` | Vigente | Ventana de mínimos Low para swing. | Velas | 10 |
| `trailing_pct_above` | Vigente | Trailing dinámico cuando RSI superior al límite; p se divide por 100 si valor > 1. | Fracción o porcentaje según valor | 0.03 o 3 |
| `trailing_pct_below` | Vigente | Trailing dinámico cuando RSI menor o igual al límite; p se divide por 100 si valor > 1. | Fracción o porcentaje según valor | 0.03 o 3 |

#### EMA común y clásica (15)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `ema_buy_logic` | Histórico / efecto no acreditado | Selector histórico de compra EMA; la lógica clásica actual lee flags. | Texto | None |
| `ema_buy_logic_crossover` | Histórico / efecto no acreditado | Flag histórico de cruce de compra; no acredita señal efectiva. | Booleano | True / False |
| `ema_config_version` | Vigente | 1 o ausente: clásica; 2: AND; 3: señales OR y filtros AND. No reinterpretar tandas antiguas. | Versión | 3 |
| `ema_cruce_signal` | Histórico (modo clásico) | En clásica permite cruce alcista compra y bajista venta. | Booleano | True / False |
| `ema_fast_above_slow_pct` | Vigente | Veto global si EMA rápida > EMA lenta × (1 + p/100); p positivo habilita el límite. En clásica depende también de flags y datos. | Porcentaje | 5 |
| `ema_fast_period` | Vigente | Ventana de EMA rápida. | Velas | 25 |
| `ema_price_above_fast_pct` | Vigente | Veto global si precio > EMA rápida × (1 + p/100); p positivo habilita el límite. En clásica depende también de flags y datos. | Porcentaje | 5 |
| `ema_price_above_slow_pct` | Vigente | Veto global si precio > EMA lenta × (1 + p/100); p positivo habilita el límite. En clásica depende también de flags y datos. | Porcentaje | 5 |
| `ema_sell_logic` | Histórico / efecto no acreditado | Selector histórico de venta EMA; la lógica clásica actual lee flags. | Texto | None |
| `ema_sell_logic_crossover` | Histórico / efecto no acreditado | Flag histórico de cruce de venta; no acredita señal efectiva. | Booleano | True / False |
| `ema_slow_ascendente` | Histórico (modo clásico) | EMA lenta ascendente: señal de compra; el modo clásico tiene además filtros globales propios. | Booleano | True / False |
| `ema_slow_descendente` | Histórico (modo clásico) | EMA lenta descendente: salida y veto de compra; el modo clásico tiene además filtros globales propios. | Booleano | True / False |
| `ema_slow_maximo` | Histórico (modo clásico) | máximo de EMA lenta: salida; el modo clásico tiene además filtros globales propios. | Booleano | True / False |
| `ema_slow_minimo` | Histórico (modo clásico) | mínimo de EMA lenta: señal de compra; el modo clásico tiene además filtros globales propios. | Booleano | True / False |
| `ema_slow_period` | Vigente | Ventana de EMA lenta. | Velas | 175 |

#### EMA v2 (52)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `ema_v2_buy_change_mode` | Histórico (modo v2) | Compra: cumulative aplica umbral al cambio total y exige dirección en cada tramo; per_bar exige umbral en cada comparación. | Texto | cumulative / per_bar |
| `ema_v2_buy_confirmation_bars` | Histórico (modo v2) | Compra: Número de comparaciones exigidas; no retrasa cruces ni extremos. | Comparaciones | 3 |
| `ema_v2_buy_cross_down` | Histórico (modo v2) | Compra: Cruce rápido bajo lento: anterior ≥ y actual <. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_cross_up` | Histórico (modo v2) | Compra: Cruce rápido sobre lento: anterior ≤ y actual >. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_distance_approaching` | Histórico (modo v2) | Compra: Disminución estricta de separación absoluta en comparaciones configuradas. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_distance_diverging` | Histórico (modo v2) | Compra: Aumento estricto de separación absoluta en comparaciones configuradas. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_fast_above_slow` | Histórico (modo v2) | Compra: Separación con signo > 0. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_fast_ascending` | Histórico (modo v2) | Compra: EMA rápida: sube estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_fast_below_slow` | Histórico (modo v2) | Compra: Separación con signo < 0. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_fast_descending` | Histórico (modo v2) | Compra: EMA rápida: baja estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_fast_maximum` | Histórico (modo v2) | Compra: EMA rápida: máximo local confirmado por tres velas: a < b > c. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_fast_minimum` | Histórico (modo v2) | Compra: EMA rápida: mínimo local confirmado por tres velas: a > b < c. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_lookback` | Histórico (modo v2) | Compra: Distancia entre comparaciones de tendencia/separación. | Velas | 2 |
| `ema_v2_buy_minimum_change_pp` | Histórico (modo v2) | Compra: Umbral de cambio: puntos porcentuales para distancia; porcentaje relativo para tendencia EMA. | pp o % según condición | 0.5 |
| `ema_v2_buy_slow_ascending` | Histórico (modo v2) | Compra: EMA lenta: sube estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_slow_descending` | Histórico (modo v2) | Compra: EMA lenta: baja estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_slow_maximum` | Histórico (modo v2) | Compra: EMA lenta: máximo local confirmado por tres velas: a < b > c. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_slow_minimum` | Histórico (modo v2) | Compra: EMA lenta: mínimo local confirmado por tres velas: a > b < c. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_spread_absolute_max` | Histórico (modo v2) | Compra: Separación absoluta ≤ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_spread_absolute_max_value` | Histórico (modo v2) | Compra: umbral de spread_absolute_max; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v2_buy_spread_absolute_min` | Histórico (modo v2) | Compra: Separación absoluta ≥ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_spread_absolute_min_value` | Histórico (modo v2) | Compra: umbral de spread_absolute_min; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v2_buy_spread_signed_max` | Histórico (modo v2) | Compra: Separación con signo ≤ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_spread_signed_max_value` | Histórico (modo v2) | Compra: umbral de spread_signed_max; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v2_buy_spread_signed_min` | Histórico (modo v2) | Compra: Separación con signo ≥ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v2_buy_spread_signed_min_value` | Histórico (modo v2) | Compra: umbral de spread_signed_min; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v2_sell_change_mode` | Histórico (modo v2) | Venta: cumulative aplica umbral al cambio total y exige dirección en cada tramo; per_bar exige umbral en cada comparación. | Texto | cumulative / per_bar |
| `ema_v2_sell_confirmation_bars` | Histórico (modo v2) | Venta: Número de comparaciones exigidas; no retrasa cruces ni extremos. | Comparaciones | 3 |
| `ema_v2_sell_cross_down` | Histórico (modo v2) | Venta: Cruce rápido bajo lento: anterior ≥ y actual <. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_cross_up` | Histórico (modo v2) | Venta: Cruce rápido sobre lento: anterior ≤ y actual >. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_distance_approaching` | Histórico (modo v2) | Venta: Disminución estricta de separación absoluta en comparaciones configuradas. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_distance_diverging` | Histórico (modo v2) | Venta: Aumento estricto de separación absoluta en comparaciones configuradas. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_fast_above_slow` | Histórico (modo v2) | Venta: Separación con signo > 0. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_fast_ascending` | Histórico (modo v2) | Venta: EMA rápida: sube estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_fast_below_slow` | Histórico (modo v2) | Venta: Separación con signo < 0. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_fast_descending` | Histórico (modo v2) | Venta: EMA rápida: baja estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_fast_maximum` | Histórico (modo v2) | Venta: EMA rápida: máximo local confirmado por tres velas: a < b > c. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_fast_minimum` | Histórico (modo v2) | Venta: EMA rápida: mínimo local confirmado por tres velas: a > b < c. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_lookback` | Histórico (modo v2) | Venta: Distancia entre comparaciones de tendencia/separación. | Velas | 2 |
| `ema_v2_sell_minimum_change_pp` | Histórico (modo v2) | Venta: Umbral de cambio: puntos porcentuales para distancia; porcentaje relativo para tendencia EMA. | pp o % según condición | 0.5 |
| `ema_v2_sell_slow_ascending` | Histórico (modo v2) | Venta: EMA lenta: sube estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_slow_descending` | Histórico (modo v2) | Venta: EMA lenta: baja estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_slow_maximum` | Histórico (modo v2) | Venta: EMA lenta: máximo local confirmado por tres velas: a < b > c. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_slow_minimum` | Histórico (modo v2) | Venta: EMA lenta: mínimo local confirmado por tres velas: a > b < c. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_spread_absolute_max` | Histórico (modo v2) | Venta: Separación absoluta ≤ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_spread_absolute_max_value` | Histórico (modo v2) | Venta: umbral de spread_absolute_max; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v2_sell_spread_absolute_min` | Histórico (modo v2) | Venta: Separación absoluta ≥ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_spread_absolute_min_value` | Histórico (modo v2) | Venta: umbral de spread_absolute_min; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v2_sell_spread_signed_max` | Histórico (modo v2) | Venta: Separación con signo ≤ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_spread_signed_max_value` | Histórico (modo v2) | Venta: umbral de spread_signed_max; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v2_sell_spread_signed_min` | Histórico (modo v2) | Venta: Separación con signo ≥ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v2_sell_spread_signed_min_value` | Histórico (modo v2) | Venta: umbral de spread_signed_min; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |

#### EMA v3 (88)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `ema_v3_buy_change_mode` | Vigente (modo v3) | Compra: cumulative aplica umbral al cambio total y exige dirección en cada tramo; per_bar exige umbral en cada comparación. | Texto | cumulative / per_bar |
| `ema_v3_buy_confirmation_bars` | Vigente (modo v3) | Compra: Número de comparaciones exigidas; no retrasa cruces ni extremos. | Comparaciones | 3 |
| `ema_v3_buy_cross_down` | Vigente (modo v3) | Compra: Cruce rápido bajo lento: anterior ≥ y actual <. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_cross_down_role` | Vigente (modo v3) | Compra: papel de cross_down; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_cross_up` | Vigente (modo v3) | Compra: Cruce rápido sobre lento: anterior ≤ y actual >. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_cross_up_role` | Vigente (modo v3) | Compra: papel de cross_up; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_distance_approaching` | Vigente (modo v3) | Compra: Disminución estricta de separación absoluta en comparaciones configuradas. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_distance_approaching_role` | Vigente (modo v3) | Compra: papel de distance_approaching; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_distance_diverging` | Vigente (modo v3) | Compra: Aumento estricto de separación absoluta en comparaciones configuradas. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_distance_diverging_role` | Vigente (modo v3) | Compra: papel de distance_diverging; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_fast_above_slow` | Vigente (modo v3) | Compra: Separación con signo > 0. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_fast_above_slow_role` | Vigente (modo v3) | Compra: papel de fast_above_slow; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_fast_ascending` | Vigente (modo v3) | Compra: EMA rápida: sube estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_fast_ascending_role` | Vigente (modo v3) | Compra: papel de fast_ascending; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_fast_below_slow` | Vigente (modo v3) | Compra: Separación con signo < 0. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_fast_below_slow_role` | Vigente (modo v3) | Compra: papel de fast_below_slow; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_fast_descending` | Vigente (modo v3) | Compra: EMA rápida: baja estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_fast_descending_role` | Vigente (modo v3) | Compra: papel de fast_descending; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_fast_maximum` | Vigente (modo v3) | Compra: EMA rápida: máximo local confirmado por tres velas: a < b > c. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_fast_maximum_role` | Vigente (modo v3) | Compra: papel de fast_maximum; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_fast_minimum` | Vigente (modo v3) | Compra: EMA rápida: mínimo local confirmado por tres velas: a > b < c. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_fast_minimum_role` | Vigente (modo v3) | Compra: papel de fast_minimum; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_lookback` | Vigente (modo v3) | Compra: Distancia entre comparaciones de tendencia/separación. | Velas | 2 |
| `ema_v3_buy_minimum_change_pp` | Vigente (modo v3) | Compra: Umbral de cambio: puntos porcentuales para distancia; porcentaje relativo para tendencia EMA. | pp o % según condición | 0.5 |
| `ema_v3_buy_slow_ascending` | Vigente (modo v3) | Compra: EMA lenta: sube estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_slow_ascending_role` | Vigente (modo v3) | Compra: papel de slow_ascending; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_slow_descending` | Vigente (modo v3) | Compra: EMA lenta: baja estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_slow_descending_role` | Vigente (modo v3) | Compra: papel de slow_descending; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_slow_maximum` | Vigente (modo v3) | Compra: EMA lenta: máximo local confirmado por tres velas: a < b > c. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_slow_maximum_role` | Vigente (modo v3) | Compra: papel de slow_maximum; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_slow_minimum` | Vigente (modo v3) | Compra: EMA lenta: mínimo local confirmado por tres velas: a > b < c. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_slow_minimum_role` | Vigente (modo v3) | Compra: papel de slow_minimum; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_spread_absolute_max` | Vigente (modo v3) | Compra: Separación absoluta ≤ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_spread_absolute_max_role` | Vigente (modo v3) | Compra: papel de spread_absolute_max; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_spread_absolute_max_value` | Vigente (modo v3) | Compra: umbral de spread_absolute_max; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v3_buy_spread_absolute_min` | Vigente (modo v3) | Compra: Separación absoluta ≥ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_spread_absolute_min_role` | Vigente (modo v3) | Compra: papel de spread_absolute_min; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_spread_absolute_min_value` | Vigente (modo v3) | Compra: umbral de spread_absolute_min; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v3_buy_spread_signed_max` | Vigente (modo v3) | Compra: Separación con signo ≤ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_spread_signed_max_role` | Vigente (modo v3) | Compra: papel de spread_signed_max; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_spread_signed_max_value` | Vigente (modo v3) | Compra: umbral de spread_signed_max; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v3_buy_spread_signed_min` | Vigente (modo v3) | Compra: Separación con signo ≥ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v3_buy_spread_signed_min_role` | Vigente (modo v3) | Compra: papel de spread_signed_min; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_buy_spread_signed_min_value` | Vigente (modo v3) | Compra: umbral de spread_signed_min; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v3_sell_change_mode` | Vigente (modo v3) | Venta: cumulative aplica umbral al cambio total y exige dirección en cada tramo; per_bar exige umbral en cada comparación. | Texto | cumulative / per_bar |
| `ema_v3_sell_confirmation_bars` | Vigente (modo v3) | Venta: Número de comparaciones exigidas; no retrasa cruces ni extremos. | Comparaciones | 3 |
| `ema_v3_sell_cross_down` | Vigente (modo v3) | Venta: Cruce rápido bajo lento: anterior ≥ y actual <. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_cross_down_role` | Vigente (modo v3) | Venta: papel de cross_down; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_cross_up` | Vigente (modo v3) | Venta: Cruce rápido sobre lento: anterior ≤ y actual >. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_cross_up_role` | Vigente (modo v3) | Venta: papel de cross_up; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_distance_approaching` | Vigente (modo v3) | Venta: Disminución estricta de separación absoluta en comparaciones configuradas. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_distance_approaching_role` | Vigente (modo v3) | Venta: papel de distance_approaching; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_distance_diverging` | Vigente (modo v3) | Venta: Aumento estricto de separación absoluta en comparaciones configuradas. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_distance_diverging_role` | Vigente (modo v3) | Venta: papel de distance_diverging; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_fast_above_slow` | Vigente (modo v3) | Venta: Separación con signo > 0. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_fast_above_slow_role` | Vigente (modo v3) | Venta: papel de fast_above_slow; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_fast_ascending` | Vigente (modo v3) | Venta: EMA rápida: sube estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_fast_ascending_role` | Vigente (modo v3) | Venta: papel de fast_ascending; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_fast_below_slow` | Vigente (modo v3) | Venta: Separación con signo < 0. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_fast_below_slow_role` | Vigente (modo v3) | Venta: papel de fast_below_slow; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_fast_descending` | Vigente (modo v3) | Venta: EMA rápida: baja estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_fast_descending_role` | Vigente (modo v3) | Venta: papel de fast_descending; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_fast_maximum` | Vigente (modo v3) | Venta: EMA rápida: máximo local confirmado por tres velas: a < b > c. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_fast_maximum_role` | Vigente (modo v3) | Venta: papel de fast_maximum; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_fast_minimum` | Vigente (modo v3) | Venta: EMA rápida: mínimo local confirmado por tres velas: a > b < c. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_fast_minimum_role` | Vigente (modo v3) | Venta: papel de fast_minimum; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_lookback` | Vigente (modo v3) | Venta: Distancia entre comparaciones de tendencia/separación. | Velas | 2 |
| `ema_v3_sell_minimum_change_pp` | Vigente (modo v3) | Venta: Umbral de cambio: puntos porcentuales para distancia; porcentaje relativo para tendencia EMA. | pp o % según condición | 0.5 |
| `ema_v3_sell_slow_ascending` | Vigente (modo v3) | Venta: EMA lenta: sube estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_slow_ascending_role` | Vigente (modo v3) | Venta: papel de slow_ascending; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_slow_descending` | Vigente (modo v3) | Venta: EMA lenta: baja estrictamente. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_slow_descending_role` | Vigente (modo v3) | Venta: papel de slow_descending; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_slow_maximum` | Vigente (modo v3) | Venta: EMA lenta: máximo local confirmado por tres velas: a < b > c. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_slow_maximum_role` | Vigente (modo v3) | Venta: papel de slow_maximum; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_slow_minimum` | Vigente (modo v3) | Venta: EMA lenta: mínimo local confirmado por tres velas: a > b < c. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_slow_minimum_role` | Vigente (modo v3) | Venta: papel de slow_minimum; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_spread_absolute_max` | Vigente (modo v3) | Venta: Separación absoluta ≤ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_spread_absolute_max_role` | Vigente (modo v3) | Venta: papel de spread_absolute_max; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_spread_absolute_max_value` | Vigente (modo v3) | Venta: umbral de spread_absolute_max; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v3_sell_spread_absolute_min` | Vigente (modo v3) | Venta: Separación absoluta ≥ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_spread_absolute_min_role` | Vigente (modo v3) | Venta: papel de spread_absolute_min; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_spread_absolute_min_value` | Vigente (modo v3) | Venta: umbral de spread_absolute_min; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v3_sell_spread_signed_max` | Vigente (modo v3) | Venta: Separación con signo ≤ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_spread_signed_max_role` | Vigente (modo v3) | Venta: papel de spread_signed_max; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_spread_signed_max_value` | Vigente (modo v3) | Venta: umbral de spread_signed_max; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |
| `ema_v3_sell_spread_signed_min` | Vigente (modo v3) | Venta: Separación con signo ≥ umbral correspondiente. Activa la condición. | Booleano | True / False |
| `ema_v3_sell_spread_signed_min_role` | Vigente (modo v3) | Venta: papel de spread_signed_min; signal aporta vía OR, filter exige AND dentro del bloque EMA. OFF no interviene. | Texto | signal / filter |
| `ema_v3_sell_spread_signed_min_value` | Vigente (modo v3) | Venta: umbral de spread_signed_min; solo si condición activa; absoluto no negativo. | Porcentaje | 2 |

#### MACD (12)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `macd` | Vigente | Activa indicador MACD. | Booleano | True / False |
| `macd_ascendente` | Histórico / efecto no acreditado | Flag histórico ascendente; selección actual por buy_logic/sell_logic. | Booleano | True / False |
| `macd_buy_logic` | Vigente | Compra por cruce alcista MACD/Signal o histograma de ≤0 a >0; None no aporta señal. | Texto | macd_cruce_up / macd_histogram_buy / None |
| `macd_buy_logic_crossover` | Histórico / efecto no acreditado | Flag histórico buy_logic_crossover; selección actual por buy_logic/sell_logic. | Booleano | True / False |
| `macd_descendente` | Histórico / efecto no acreditado | Flag histórico descendente; selección actual por buy_logic/sell_logic. | Booleano | True / False |
| `macd_fast` | Vigente | Ventana de EMA rápida. MACD = EMA rápida − EMA lenta; histograma = MACD − señal. | Velas | 12 |
| `macd_maximo` | Histórico / efecto no acreditado | Flag histórico maximo; selección actual por buy_logic/sell_logic. | Booleano | True / False |
| `macd_minimo` | Histórico / efecto no acreditado | Flag histórico minimo; selección actual por buy_logic/sell_logic. | Booleano | True / False |
| `macd_sell_logic` | Vigente | Venta por cruce bajista MACD/Signal o histograma de ≥0 a <0; None no aporta salida. | Texto | macd_cruce_down / macd_histogram_sell / None |
| `macd_sell_logic_crossover` | Histórico / efecto no acreditado | Flag histórico sell_logic_crossover; selección actual por buy_logic/sell_logic. | Booleano | True / False |
| `macd_signal` | Vigente | Ventana de EMA de señal del MACD. MACD = EMA rápida − EMA lenta; histograma = MACD − señal. | Velas | 9 |
| `macd_slow` | Vigente | Ventana de EMA lenta. MACD = EMA rápida − EMA lenta; histograma = MACD − señal. | Velas | 26 |

#### RSI (12)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `rsi` | Vigente | Activa RSI y su filtro de fuerza. | Booleano | True / False |
| `rsi_ascendente` | Vigente | Activa señal de RSI ascendente. | Booleano | True / False |
| `rsi_buy_logic` | Histórico / efecto no acreditado | Selector histórico; evaluación actual usa flags RSI. | Texto | None |
| `rsi_descendente` | Vigente | Activa salida por descenso RSI según condiciones del indicador. | Booleano | True / False |
| `rsi_high_level` | Vigente | Nivel alto de referencia para salida. | Escala RSI 0–100 | 70 |
| `rsi_low_level` | Vigente | Nivel bajo de referencia para compra. | Escala RSI 0–100 | 30 |
| `rsi_maximo` | Vigente | Activa salida por máximo RSI con nivel alto. | Booleano | True / False |
| `rsi_minimo` | Vigente | Activa señal de mínimo RSI con cruce de umbral si disponible. | Booleano | True / False |
| `rsi_period` | Vigente | Ventana de cálculo RSI. | Velas | 14 |
| `rsi_sell_logic` | Histórico / efecto no acreditado | Selector histórico; evaluación actual usa flags RSI. | Texto | None |
| `rsi_strength_threshold` | Vigente | Filtro global: bloquea compra si RSI inferior al umbral. | Escala RSI 0–100 | 50 |
| `rsi_trailing_limit` | Vigente | Umbral para elegir trailing dinámico por RSI. | Escala RSI 0–100 | 50 |

#### Estocástico (33)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `stoch_fast` | Vigente | Activa variante fast. | Booleano | True / False |
| `stoch_fast_ascendente` | Histórico / efecto no acreditado | Flag histórico ascendente; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_fast_buy_logic` | Vigente | Cruce alcista %K/%D y estado seleccionado (mínimo o ascendente); None desactiva. | Texto | stoch_fast_minimo / stoch_fast_ascendente / None |
| `stoch_fast_descendente` | Histórico / efecto no acreditado | Flag histórico descendente; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_fast_high_level` | Declarado / efecto parcial | Nivel alto configurado; no se acredita como requisito de salida en evaluador actual. | Escala 0–100 | 80 |
| `stoch_fast_low_level` | Vigente | Compra requiere %K inferior a este nivel además de cruce y estado. | Escala 0–100 | 20 |
| `stoch_fast_maximo` | Histórico / efecto no acreditado | Flag histórico maximo; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_fast_minimo` | Histórico / efecto no acreditado | Flag histórico minimo; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_fast_period` | Vigente | Ventana del rango de precios de %K. | Velas | 14 |
| `stoch_fast_sell_logic` | Vigente | Salida por máximo o descendente seleccionado; None desactiva. | Texto | stoch_fast_maximo / stoch_fast_descendente / None |
| `stoch_fast_smooth` | Vigente | Ventana de suavizado del oscilador. | Velas | 3 |
| `stoch_mid` | Vigente | Activa variante mid. | Booleano | True / False |
| `stoch_mid_ascendente` | Histórico / efecto no acreditado | Flag histórico ascendente; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_mid_buy_logic` | Vigente | Cruce alcista %K/%D y estado seleccionado (mínimo o ascendente); None desactiva. | Texto | stoch_mid_minimo / stoch_mid_ascendente / None |
| `stoch_mid_descendente` | Histórico / efecto no acreditado | Flag histórico descendente; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_mid_high_level` | Declarado / efecto parcial | Nivel alto configurado; no se acredita como requisito de salida en evaluador actual. | Escala 0–100 | 80 |
| `stoch_mid_low_level` | Vigente | Compra requiere %K inferior a este nivel además de cruce y estado. | Escala 0–100 | 20 |
| `stoch_mid_maximo` | Histórico / efecto no acreditado | Flag histórico maximo; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_mid_minimo` | Histórico / efecto no acreditado | Flag histórico minimo; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_mid_period` | Vigente | Ventana del rango de precios de %K. | Velas | 14 |
| `stoch_mid_sell_logic` | Vigente | Salida por máximo o descendente seleccionado; None desactiva. | Texto | stoch_mid_maximo / stoch_mid_descendente / None |
| `stoch_mid_smooth` | Vigente | Ventana de suavizado del oscilador. | Velas | 3 |
| `stoch_slow` | Vigente | Activa variante slow. | Booleano | True / False |
| `stoch_slow_ascendente` | Histórico / efecto no acreditado | Flag histórico ascendente; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_slow_buy_logic` | Vigente | Cruce alcista %K/%D y estado seleccionado (mínimo o ascendente); None desactiva. | Texto | stoch_slow_minimo / stoch_slow_ascendente / None |
| `stoch_slow_descendente` | Histórico / efecto no acreditado | Flag histórico descendente; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_slow_high_level` | Declarado / efecto parcial | Nivel alto configurado; no se acredita como requisito de salida en evaluador actual. | Escala 0–100 | 80 |
| `stoch_slow_low_level` | Vigente | Compra requiere %K inferior a este nivel además de cruce y estado. | Escala 0–100 | 20 |
| `stoch_slow_maximo` | Histórico / efecto no acreditado | Flag histórico maximo; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_slow_minimo` | Histórico / efecto no acreditado | Flag histórico minimo; lógica actual seleccionada por buy_logic/sell_logic. | Booleano | True / False |
| `stoch_slow_period` | Vigente | Ventana del rango de precios de %K. | Velas | 14 |
| `stoch_slow_sell_logic` | Vigente | Salida por máximo o descendente seleccionado; None desactiva. | Texto | stoch_slow_maximo / stoch_slow_descendente / None |
| `stoch_slow_smooth` | Vigente | Ventana de suavizado del oscilador. | Velas | 3 |

#### Margen de seguridad (6)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `margen_seguridad_active` | Vigente | Activa filtro AND de entrada MoS. | Booleano | True / False |
| `margen_seguridad_ascendente` | Vigente | Exige estado ascendente además de umbral; si ambos activos se exigen ambos. | Booleano | True / False |
| `margen_seguridad_descendente` | Histórico / efecto no acreditado | Flag declarado; no se acredita como filtro actual. | Booleano | True / False |
| `margen_seguridad_maximo` | Histórico / efecto no acreditado | Flag declarado; no se acredita como filtro actual. | Booleano | True / False |
| `margen_seguridad_minimo` | Vigente | Exige estado mínimo además de umbral. | Booleano | True / False |
| `margen_seguridad_threshold` | Vigente | Exige MoS superior al umbral; métrica propia en puntos porcentuales. | pp | 50 |

#### Volumen (11)

| Parámetro | Clasificación | Interpretación | Unidad / formato | Ejemplo |
|---|---|---|---|---|
| `volume_active` | Vigente | Activa filtro global de volumen. | Booleano | True / False |
| `volume_ascendente` | Vigente | Exige estado V-SMA ascendente; estados activos se combinan OR además del umbral obligatorio. | Booleano | True / False |
| `volume_avg_multiplier` | Vigente | Exige volumen actual > V-SMA × multiplicador. | Factor | 1.5 |
| `volume_descendente` | Compatible en evaluador; no opción actual acreditada | Exige estado V-SMA descendente; estados activos se combinan OR además del umbral obligatorio. | Booleano | True / False |
| `volume_maximo` | Compatible en evaluador; no opción actual acreditada | Exige estado V-SMA igual al máximo de ventana; estados activos se combinan OR además del umbral obligatorio. | Booleano | True / False |
| `volume_minimo` | Vigente | Exige estado V-SMA igual al mínimo de ventana; estados activos se combinan OR además del umbral obligatorio. | Booleano | True / False |
| `volume_overshoot_count` | Histórico / efecto no acreditado | Contador/umbral histórico de superaciones de media; no define tendencia actual. | Conteo | 3 |
| `volume_overshoot_threshold` | Histórico / efecto no acreditado | Contador/umbral histórico de superaciones de media; no define tendencia actual. | Conteo | 3 |
| `volume_period` | Vigente | Ventana de V-SMA y mínimo/máximo de referencia. | Velas | 20 |
| `volumen_max_entrada` | No acreditado | Límite de volumen declarado; aplicación efectiva no acreditada. | No acreditada | 0 (ilustrativo) |
| `volumen_min_entrada` | No acreditado | Límite de volumen declarado; aplicación efectiva no acreditada. | No acreditada | 0 (ilustrativo) |


---

## 25. Notificaciones

Si su usuario tiene habilitada la opción de correo, puede configurar el envío de una notificación al finalizar determinadas ejecuciones.

La configuración de correo no modifica la lógica de compra o venta. Solo afecta a la notificación.

El usuario no necesita arrancar ni detener procesos de servidor para utilizar esta función. La disponibilidad técnica del servicio corresponde al administrador.

---

## 26. Ayuda contextual

Las pestañas Global, EMA, RSI, MACD, ATR, Estocástico, Bollinger y Volumen/MoS disponen de botón **Ayuda**.

Estas ayudas explican, según la pestaña:

- qué mide o configura el apartado;
- cómo lo utiliza TradingCore;
- parámetros disponibles;
- condiciones de compra;
- condiciones de venta o bloqueo;
- relación con otros filtros;
- ejemplos;
- advertencias sobre el comportamiento real actual.

Cuando el manual y una ayuda contextual parezcan describir de forma distinta una opción concreta, comuníquelo al administrador para que la documentación sea revisada.

---

## 27. Problemas frecuentes

### No puedo iniciar sesión

Compruebe usuario y contraseña. Si persiste, contacte con el administrador.

### La aplicación no carga

No intente reiniciar el servidor. Informe al administrador.

### He cambiado parámetros y después han desaparecido

Es probable que la página se haya recargado antes de guardar. Utilice **Guardar Config** antes de salir o provocar una recarga.

### El backtest termina sin operaciones

Puede deberse a una combinación demasiado restrictiva de señales y filtros, al periodo seleccionado o a la falta de condiciones válidas en los datos analizados.

Revise especialmente:

- indicadores de compra activos;
- filtro RSI;
- rango ATR;
- volumen;
- MoS;
- fechas y temporalidad.

### El backtest muestra un error

Anote el mensaje mostrado y comuníquelo al administrador si el problema se repite.

### Un resultado parece extraño

Revise:

- rango de fechas;
- intervalo;
- símbolos;
- capital y comisión;
- indicadores activos;
- operaciones individuales;
- razones de entrada y salida;
- stops y protecciones.

### No recibo el correo esperado

Compruebe que la opción de notificación esté activada y que la dirección sea correcta. Si todo es correcto, contacte con el administrador.

---

## 28. Buenas prácticas de uso

- Cambie pocos parámetros cada vez cuando esté comparando estrategias.
- Guarde una configuración antes de abandonar la pantalla.
- Compare estrategias utilizando periodos y símbolos equivalentes.
- No valore una estrategia únicamente por rentabilidad.
- Revise también drawdown, número de operaciones y operaciones individuales.
- Utilice las ayudas contextuales antes de modificar parámetros cuyo efecto no conozca.
- Registre qué cambios ha realizado cuando esté realizando comparaciones sistemáticas.

---

## 29. Glosario

**ATR**: indicador de volatilidad basado en el rango verdadero del precio.
**Backtest**: simulación de una estrategia sobre datos históricos.
**Bandas de Bollinger**: bandas construidas alrededor de una media utilizando desviaciones de precio.
**B&H / Buy & Hold**: referencia o lógica base de mantener una posición según las condiciones implementadas.
**Break-even**: mecanismo de protección relacionado con el precio de entrada.
**Comisión**: coste simulado por operar.
**Drawdown**: caída desde un máximo previo de la curva de capital.
**EMA**: media móvil exponencial.
**Estocástico**: oscilador que compara el cierre con el rango reciente.
**Filtro**: condición que puede permitir o bloquear una señal generada por otra lógica.
**MACD**: indicador de tendencia e impulso basado en medias exponenciales.
**MoS**: Margen de Seguridad; filtro fundamental relacionado con valoración.
**RSI**: oscilador de fuerza relativa.
**Señal de compra**: condición que propone una entrada.
**Señal de venta**: condición que propone el cierre de una posición.
**Stop Loss**: nivel de protección destinado a limitar pérdidas.
**Swing low**: mínimo local reciente utilizado como referencia para determinadas protecciones.
**Trailing stop**: stop que acompaña favorablemente la evolución del precio.
**Win Rate**: porcentaje de operaciones positivas sobre el total.

---

## 30. Cuándo contactar con el administrador

Contacte con el administrador cuando:

- no pueda acceder a la aplicación;
- la aplicación no esté disponible;
- aparezca un error persistente;
- falten datos o símbolos esperados;
- una ayuda contextual contradiga el comportamiento observado;
- no funcionen notificaciones correctamente configuradas;
- necesite una función no disponible en la interfaz.

No es necesario que el usuario acceda al código, a la base de datos ni a procesos del sistema para resolver estas incidencias.

---

## 31. Estado de este manual

Este manual forma parte de la documentación viva de TradingCore. Debe revisarse siempre que cambie una función visible para el usuario, un parámetro, una pestaña, una regla de operación o una ayuda contextual.

Las modificaciones puramente técnicas que no afecten al comportamiento visible del usuario no requieren cambiar este manual.
