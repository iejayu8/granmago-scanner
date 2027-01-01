# Changelog

## 1.8.18

Pasada de calidad del 01/01/2027.

- **La señal Gran Mago caduca al cerrar la siguiente vela de confirmación.** En paper y en demo, la apertura solo comprobaba la antigüedad del escaneo (180 s). Un escaneo hecho justo antes de un cierre de 4H podía abrir una operación con la señal anterior después de ese cierre. Lo mismo ocurría si Blofin seguía sin publicar o confirmar la última vela 4H pasado el margen de 180 s y el escaneo volvía a ofrecer una señal anterior.
  - Ahora no se abre ninguna entrada cuando han pasado 4 h desde el cierre de la señal (12 h en la variante B de investigación). Se comprueba antes y después de pedir el precio, y el descarte se registra como `senal_caducada` sin enviar órdenes ni marcar la señal como usada. Las posiciones abiertas y sus salidas no cambian.
- Versión 1.8.18 porque 1.8.17 corresponde a la PR #39. Esta versión incluye también los cambios de 1.8.17.
- Tests: `tests/test_qa_1818.py`.

## 1.8.17

Pasada de calidad del 29/12/2026.

- **Stop máximo configurable también al abrir la operación:** en paper y en demo, la comprobación del precio de entrada (con slippage) seguía usando el 8 % fijo. Ahora usa granmago_max_stop_pct (por defecto 6 %, rango 1–15 %), igual que la generación de señales. Con el valor por defecto ya no se abre una operación cuyo stop supere el 6 %, y con un límite superior al 8 % se aceptan las señales permitidas por esa opción. El motivo de descarte indica el límite aplicado (por ejemplo sl_mayor_6pct). Las posiciones ya abiertas conservan su stop.
- Un entero enorme guardado en granmagoMinRr o granmagoMaxStopPct usa el valor por defecto con un aviso, en vez de impedir el arranque.
- README actualizado con las tres opciones configurables de 1.8.16.
- Tests: tests/test_qa_1817.py.


## 1.8.16

Pedido por Xavi: «pasa estos parametros a la configuracion. No quiero tener que hacer mas actualizaciones de codigo para cambio de parametros.»

- **Tres parámetros de la estrategia vuelven a ser opciones del complemento** (pestaña Configuración), aplicados en cada arranque:
  - `granmago_min_rr`: relación mínima beneficio/riesgo. Por defecto **0,75**, rango 0–3.
  - `granmago_max_stop_pct`: distancia máxima del stop como fracción del precio. Por defecto **0,06** (6 %), rango 0,01–0,15. Antes era fijo en 0,08 dentro de la estrategia; las llamadas de investigación sin el parámetro siguen usando 0,08.
  - `granmago_momentum_exit`: salida por agotamiento. Por defecto **activada**.
- `granmagoMinRr` y `granmagoMomentumExit` salen de `FIXED_BEHAVIOUR`. El stop máximo se pasa como parámetro a `find_signals` (sin variable global mutable).
- **Cambio de comportamiento por defecto:** el minRR efectivo pasa de 1,0 (1.8.15) a 0,75, elegido por Xavi tras una validación de 3 años: +131 % frente a +111 %, DD 7,6 % frente a 8,6 %. El stop máximo por defecto pasa de 8 % a 6 %, así que se descartan señales con stop entre el 6 % y el 8 %.
- Validación: un número fuera de rango se ajusta al límite y un valor no numérico usa el defecto; ambos casos dejan un aviso en el log.
- Migración: run.sh ya no borra `granmago_min_rr` ni `granmago_momentum_exit` como obsoletas. Desde 1.5.1 esas claves se borraban en cada arranque, así que al actualizar el Supervisor escribe los nuevos valores por defecto. El resto de claves `granmago_*` siguen siendo obsoletas y fijas.
- Tests: `tests/test_qa_1816.py` (6 tests); tests de versión y de opciones actualizados; `test_qa_187.py` fija minRR 0 mediante la opción.

## 1.8.15

- **minRR de la estrategia Gran Mago: de 0 a 1,0** (`granmagoMinRr` en `FIXED_BEHAVIOUR`), pedido por Xavi el 21/12/2026. Las entradas cuyo objetivo no alcanza 1R se descartan.
  - Motivo: walk-forward 2024–2026 (21/12/2026). Con minRR 1,0: +104 % y DD máx. 8,6 %; con el valor anterior (0): +17,7 % y DD 27,4 %. IC95 % del R medio [+0,18, +0,54]; unas 6 operaciones al mes.
  - No cambia nada más: margen de stop 0,2 %, salida a 24 velas, salida por momentum activada, breakeven y filtro de régimen desactivados; riesgo, máx. posiciones y apalancamiento igual.
  - `granmago_min_rr` sigue sin ser una opción del complemento (run.sh la quita); el valor fijo se reaplica en cada arranque.
- Tests: `tests/test_qa_185.py`, `tests/test_monitoring_parity.py` y las comprobaciones de versión fijan 1,0; `tests/test_qa_187.py` fija minRR 0 (prueba la frontera de velas, no el minRR).

## 1.8.14

Pasada de calidad del 21/12/2026.

- **Un cuerpo JSON que no es un objeto ya no da error 500.** `POST /api/reset` con `[1]` (o cualquier lista, número o cadena) respondía 500 (`AttributeError`), igual que `/api/kill_switch` con una lista que contenía `"enabled"` y `/api/close_position`. Ahora todos los POST con cuerpo lo tratan como vacío, como ya hacían `/api/start` y `/api/settings`: `/api/reset` usa el balance por defecto y `/api/kill_switch` / `/api/close_position` responden 400 (`falta_enabled` / `falta_par`).
- **`true`/`false` ya no cuentan como números.** `/api/start`, `/api/settings` y `/api/reset` aceptaban booleanos JSON en `initialBalance`, `riskPct` y `leverage` (`float(True) == 1.0`: `true` dejaba el balance en 1 USDT o el apalancamiento en 1x). Ahora responden 400 `valor_no_numerico` con el campo, sin cambiar nada. Números y cadenas numéricas, como envía el panel, se siguen aceptando.
- Tests: `tests/test_qa_1814.py` (2 tests).

## 1.8.13

Pasada de calidad del 17/12/2026. Incluye 1.8.12 (PR #34).

- **En DEMO, «Iniciar» ya no cambia el riesgo ni el apalancamiento.** En demo ambos salen solo de las opciones del complemento (`/api/settings` responde 409 y el panel desactiva los dos campos), pero `POST /api/start` aplicaba el `riskPct` y el `leverage` del cuerpo, y el panel los envía en cada Iniciar. Así el tamaño de las entradas DEMO (riesgo) y el margen nocional (apalancamiento) cambiaban hasta el siguiente reinicio, mientras Blofin seguía con el apalancamiento de las opciones. Reproducido contra el servidor con la Blofin falsa: `{"riskPct":5,"leverage":0}` dejaba riesgo 5 % y 1x en demo.
- **Un apalancamiento o riesgo de las opciones fuera del rango del panel ya no se pisa al pulsar Iniciar/Reset.** Con `leverage` 4 o 10 (las opciones admiten hasta 50) el selector del panel (1/2/3/5) quedaba vacío y el panel enviaba `leverage: 0`, que el servidor convertía en 1x; un `risk_pct` de 0,25 % se subía a 0,5 % en cada Iniciar. Ahora el selector añade el valor de las opciones, el panel no envía campos vacíos o no válidos, y el servidor deja igual un valor que coincide con el actual e ignora 0, negativos, NaN e Infinity (`leverage: Infinity` respondía 500).
- Tests: `tests/test_qa_1813.py` (4 tests).

## 1.8.12

Pasada de calidad del 13/12/2026.

- **Una respuesta privada de Blofin cortada a mitad de lectura ya es «ambigua», no una excepción suelta.** `requests_transport()` solo convertía `Timeout` y `ConnectionError` en `AmbiguousResult`. Si la conexión se cortaba mientras se leía el cuerpo (`requests` lanza `ChunkedEncodingError` «Connection broken: IncompleteRead», reproducido con un socket local) o fallaba la descompresión (`ContentDecodingError`), la excepción salía tal cual:
  - `POST /api/v1/trade/order`: Blofin ya tenía la orden, pero `open_position` no la buscaba por `clientOrderId`; la intención quedaba `pending`, el servidor marcaba `error_entrada` y la posición real (con su SL/TP en el exchange) no entraba en el libro local.
  - `GET /api/v1/account/positions` (y el resto de lecturas) en `reconcile()`: sin informe ni `reconciliacion_fallida`; el trader seguía en estado seguro mientras la conciliación (comprobación del SL en el exchange) abortaba en cada ciclo.
  - Ahora cualquier `requests.RequestException` es `AmbiguousResult`: la entrada se consulta por `clientOrderId` sin reenviarse y la conciliación queda `ok: false` con `reconciliacion_fallida`.
- **`arranque_trading` ya no bloquea las entradas para siempre.** Si `start_trading()` fallaba al arrancar, `main()` marcaba `arranque_trading: <tipo>` (1.8.10) y nada lo borraba: aunque el reintento de `prepare_account` saliera bien, el trading DEMO seguía bloqueado hasta reiniciar a mano. Ahora el ciclo de trading (en cada conciliación) rehace el paso de arranque que se saltó (`resolve_pending_intents`) y borra `arranque_trading`; la conciliación de ese mismo ciclo revisa el libro. Una entrada pendiente con fill real sigue bloqueando con su propio motivo (`intenciones_sin_resolver`).
- Tests: `tests/test_qa_1812.py` (5 tests).

## 1.8.11

Pasada de calidad del 09/12/2026.

- **El reintento de `prepare_account` (1.8.10) ahora desbloquea de verdad la cuenta DEMO.** Al salir bien solo se borraba `cuenta_no_preparada`; los otros motivos que pone el propio `prepare_account` se quedaban para siempre y el trading seguía bloqueado (health en rojo) hasta reiniciar a mano:
  - `reloj_desfasado_<s>s`: además, mientras el reloj estaba desfasado, cada reintento (cada 60 s) añadía un motivo NUEVO con el valor del desfase y una alerta de error nueva: la lista de motivos crecía sin límite (unos 1440 al día). Ahora hay un único motivo (se actualiza el valor, sin alerta repetida) y se borra cuando el reloj vuelve a estar bien.
  - `api_key_solo_lectura` (permisos de la clave corregidos en Blofin) y `position_mode_no_net_con_posiciones` (posiciones cerradas y modo `net_mode` aplicado): se borran cuando `prepare_account` sale bien.
  - Los demás motivos (`intenciones_sin_resolver`, `arranque_trading`, discrepancias de conciliación…) no cambian.
- Tests: `tests/test_qa_1811.py` (5 tests).

## 1.8.10

Pasada de calidad del 05/12/2026.

- **Una respuesta mal formada de Blofin al arrancar ya no tumba el complemento.** `GET /api/v1/user/query-apikey` y `GET /api/v1/account/position-mode` (en la documentación, `data` es un objeto) con `code "0"` y `data` que no era un objeto (una lista, un texto), o `ips` que no era una lista, hacían que `DemoTrader.prepare_account` lanzara `AttributeError`/`TypeError` en vez de quedar en `cuenta_no_preparada`. Lo mismo pasaba con `GET /api/v1/trade/order-detail` en `resolve_pending_intents`. Las dos se ejecutan en `start_trading()`, que `main()` llamaba sin protección: el proceso terminaba antes de servir el panel y la API, el monitor de posiciones abiertas no arrancaba y el supervisor lo reiniciaba en bucle.
  - Ahora esas respuestas pasan por `_dict_answer`: si `data` falta, sigue siendo vacío; cualquier otra forma es `BlofinError("parse")`. `prepare_account` queda en `cuenta_no_preparada` (sin entradas y sin cambiar el modo de posición), `order_detail` falla con `parse` y una intención de entrada sin confirmar queda en `intenciones_sin_resolver`.
  - `main()` protege `start_trading()`: un error inesperado deja el trading en estado seguro (`arranque_trading: <tipo>`) y el complemento arranca igualmente.
- **`prepare_account` se reintenta si falló al arrancar.** Solo se ejecutaba al arrancar, así que un error transitorio de Blofin en ese momento (5xx, timeout, respuesta mal formada) dejaba la cuenta DEMO «no preparada» y sin entradas hasta reiniciar a mano. Ahora el ciclo de trading lo reintenta en cada conciliación (60 s) mientras la cuenta no esté preparada. Si sale bien, se borra `cuenta_no_preparada`. Los demás motivos de estado seguro no cambian.
- Tests: `tests/test_qa_1810.py` (7 tests).

## 1.8.9

Pasada de calidad del 29/11/2026, reaplicada sobre 1.8.8 (la rama `fix/1.8.7-qa-20261129` salía de 1.8.6 y no llegó a main).

- **La señal Gran Mago ya no se calcula con una serie a la que le falta la vela recién cerrada.** Justo después de un cierre, Blofin deja fuera la vela que acaba de cerrar o la sirve provisional (`confirm = "0"`, que 1.8.6 descarta) durante unos segundos. Cada serie (4H, 1D, 1W) es una petición distinta, así que a las 00:00 UTC el escaneo podía tener el cierre 4H confirmado y la serie diaria sin el día de ayer: la señal usaba la tendencia y los pivotes diarios de anteayer.
  - Con velas reales de Blofin (GET público del 29/11): BNB-USDT el 24/10 a las 00:00 UTC no tiene señal con los datos completos, pero sin el día recién cerrado salía un SHORT B (entrada espuria). BCH-USDT el 06/11 tiene un SHORT A que sin ese día desaparecía. En 624 cierres diarios de 16 pares, 2 cambiaban de señal.
  - Con la vela 4H recién cerrada provisional o ausente, la barra anterior (de hace 4 h) pasaba por «recién cerrada» y su señal se volvía a ofrecer.
  - Ahora, en los `CANDLE_CLOSE_GRACE_SECONDS` (180 s) tras un cierre de 4H, 1D o 1W (la semana de Blofin abre el lunes 00:00 UTC), si esa vela recién cerrada aún no está publicada y confirmada, la señal se aplaza al escaneo siguiente (90 s). No se pierde: se evalúa con los datos completos. Pasado ese margen, todo funciona como antes.
- Tests: `tests/test_qa_187.py` (6 tests) con dos fixtures de velas reales de Blofin.

## 1.8.8

Pasada de calidad del 01/12/2026. (1.8.7 es la rama `fix/1.8.7-qa-20261129`, pendiente de PR; esta rama sale de `main` 1.8.6.)

- **Respuestas de Blofin mal formadas en las listas privadas ya no se saltan la conciliación.** Si `GET /api/v1/trade/orders-tpsl-pending` o `GET /api/v1/trade/orders-pending` respondían `code "0"` con `data` que no era una lista de objetos (un objeto, `null` dentro de la lista, un texto), `DemoTrader.reconcile` lanzaba `AttributeError`: no había informe ni `reconciliacion_fallida`, el trader seguía en estado seguro (`safe: true`, `ok: true` en `/api/health`) y abría entradas mientras la comprobación de SL en el exchange no se hacía nunca. Solo quedaba un traceback en el log.
  - `GET /api/v1/account/positions` con un objeto en vez de lista se leía como «sin posiciones»: cada posición local salía como `missingOnExchange`, `close_position` daba la posición por cerrada y `prepare_account` podía cambiar el modo de posición con posiciones abiertas. Un elemento ilegible de la lista se ignoraba (en `prepare_account`, contra su propio comentario «ilegible = abierta»).
  - Ahora esas tres respuestas pasan por `_dict_rows`: `data` vacío o ausente sigue siendo lista vacía; cualquier otra forma es `BlofinError("parse")`. La conciliación queda `ok: false` con `reconciliacion_fallida` (sin entradas nuevas hasta una conciliación buena, que la limpia), `prepare_account` falla con `cuenta_no_preparada`, `ensure_protection` aplica su cierre de seguridad y `close_position` devuelve «no cerrada» con alerta en vez de «cerrada».
- **Régimen y `signal_events` con el modo configurado cuando el trading está bloqueado.** Con `trading_mode: demo` sin claves (o `live`), `trading_mode()` es `blocked` y el registro etiquetaba las filas como `paper`: un escaneo manual de un complemento demo bloqueado escribía en la serie paper y el panel mostraba el régimen paper. Ahora la etiqueta es el modo configurado (`demo`, o `real` para `live`, como ya preveía el código). Solo registro.
- Tests: `tests/test_qa_188.py` (10 tests).

## 1.8.6

Pasada de calidad del 25/11/2026.

- **Vela recién cerrada «provisional» de Blofin ya no cuenta como cerrada.** Durante unos segundos tras el cierre, `GET /api/v1/market/candles` devuelve la vela que acaba de cerrar con `confirm = "0"` y un OHLC que todavía cambia. Sondeo público del 25/11 a las 10:15 (hora de Madrid), BTC-USDT 15m: de +0 a +3 s, mínimo 59049,6 y cierre 59060,6 con `confirm` 0; desde +4 s, mínimo 59029,8 y cierre 59051,5 con `confirm` 1.
  - Antes, el motor daba la vela por cerrada solo por la hora. Si el escaneo pasaba por un par en esos segundos, la señal Gran Mago, la salida por agotamiento y el registro de régimen 4H usaban ese OHLC provisional. El régimen se guarda una sola vez por vela, así que el valor provisional quedaba fijado.
  - Ahora `fetch_candles` marca esas filas (`confirm: false`) y `drop_forming` las quita del final de la serie, como la vela en curso. La señal se evalúa en el escaneo siguiente (90 s) con la vela definitiva.
  - En el régimen, una vela provisional cuenta como «no publicada»: se espera, como con una vela que falta (hasta 30 min). Si sigue provisional, queda en `missing` como `PAR:vela … sin confirmar`.
  - Las filas sin columna `confirm` (fixtures y backtests) se tratan como antes.
- **`signal_events` registra también los descartes previos al plan.** 1.8.4 promete que cada señal abierta o descartada queda registrada, pero `maybe_open` descartaba algunas antes de `_granmago_plan` sin anotarlas. Ahora salen como `descartada`, una vez por señal, con estos motivos:
  - `kill_switch`: kill switch activo;
  - `par_degradado`: par degradado o en su ciclo de prueba;
  - `sin_ticker_fresco`: sin ticker Blofin fresco y coherente, o con el escaneo caducado.
  - Es solo registro: ninguna decisión ni orden cambia.
- Docstring de la estrategia actualizado: salida por tiempo a 24 velas.
- Tests: `tests/test_qa_186.py` (8 tests).

## 1.8.5

- **Resultado de la optimización semanal del 23/11/2026 aplicado** (`granmago-optim/2026-11-23.md`, veredicto «ROBUSTA SÍ», aprobado por Xavi). Solo cambian dos valores fijos de la estrategia Gran Mago:
  - salida por tiempo: de **15 a 24 velas** de confirmación (`granmagoMaxHoldBars`);
  - margen del stop: de **0,3 % a 0,2 %** del precio (`granmagoStopPadPct`; el stop sigue siendo `max(0,5 × ATR14 4H, margen)`).
  - La salida por agotamiento (momentum) y el minRR (0) no cambian. No cambia ninguna otra lógica.
  - Out-of-sample (5 folds de 30 días): 174 operaciones, +84,65 USDT, ΣR 8,4, PF 1,16 y DD máx. 7,5 %. Con los valores anteriores: 186 operaciones, −5,62 USDT, ΣR −0,5, PF 0,99 y DD 9,4 %. El IC95 % del R medio incluye 0, así que la evidencia es débil.
- **Instalaciones existentes:** estos valores no son opciones del complemento (no están en `config.yaml` desde 1.5.1). El motor los fija en cada arranque desde `FIXED_BEHAVIOUR`, por encima de lo guardado en `state.json`. Al actualizar a 1.8.5 se aplican solos, sin tocar la configuración.
  - Las posiciones ya abiertas conservan su propio máximo de 15 velas y su stop.
  - Las entradas nuevas usan 24 velas y 0,2 %.
- README actualizado. Tests: `tests/test_qa_185.py`. `tests/test_monitoring_parity.py` compara ahora contra la configuración 1.8.5.

## 1.8.4

- **Registro del régimen de mercado (solo registro, no cambia ninguna decisión).** En cada vela de 4 h cerrada se calcula y se guarda el régimen con las mismas definiciones y la misma cesta que el análisis de la demo del 21/11/2026 (`PREREGISTRO.md` / `week_sim.py`):
  - ratio = ATR14 4H (Wilder) / su media de 30 días (180 velas, desde la vela 194); vr = máx(ratio de BTC, mediana de los ratios de la cesta);
  - mv = movimiento de 12 h en ATR (|cierre − cierre de hace 3 velas| / ATR14), máx(BTC, mediana);
  - tranquilo si vr < 1,0 y mv < 1,5; brusco si vr ≥ 1,4 o mv ≥ 3,0; movido en el resto (con los valores sin redondear);
  - cesta fija de 27 pares (los 28 por defecto menos IOST, BTC incluido).
- **Datos:** solo las velas públicas 4H de Blofin que el escaneo ya descarga (sin peticiones nuevas). Si falta algo no se inventa: queda NULL y la causa en `missing` (`PAR:sin datos del escaneo`, `PAR:sin vela …`, `PAR:historial N<194 velas`). Sin BTC el régimen es «insuficiente». Si a la vela le faltan pares, se espera hasta 30 min a que Blofin la publique y luego se registra con lo que haya.
- **Una vez por vela e idempotente tras reinicios:** clave primaria (vela, modo) en `DATA_DIR/market_regime.sqlite`, aparte del ledger y del diario fiscal, cuyos esquemas no cambian. Retención de 400 días.
- **Señales:** cada señal abierta o descartada queda en la tabla `signal_events` (hora, par, dirección, vela de la señal, resultado `abierta`/`descartada` y motivo: `max_positions`, `cooldown`, `fuera_de_stop_objetivo`, `sl_mayor_8pct`, `tope_riesgo_direccion`, `orden_no_ejecutada`…) con la vela 4H de régimen vigente (`regime_candle_close_utc`). La vista `signal_events_regime` las une con su régimen.
- **Exportación:** `market_regime.csv` y `signal_events.csv` se exportan junto al diario fiscal (staging y destino) como ficheros aparte y salen en el `manifest.json`. Si fallan, el diario fiscal se exporta igual.
- **Sin efecto en el trading:** todo va en try/except y un error solo deja un WARNING; el escaneo sigue. Un test comprueba que las decisiones, el tamaño y las órdenes son las mismas sin el registro, con él y con el cálculo fallando.
- **Panel y `/api/state`:** `marketRegime` con el último régimen; en el panel, una línea de solo lectura.
- Tests: `tests/test_market_regime_184.py`, con una fixture de las velas 4H del análisis (`tests/fixtures/regime_week_20261121.json.gz`) que reproduce sus valores (16/11 09:00 brusco 1,51/0,17 … 19/11 21:00 movido 1,18/1,23).

## 1.8.3

- **Cierre por tiempo etiquetado como «TP (exchange)».** Pasó con ADA-USDT en demo el 18/11 a las 21:01: la salida fue por tiempo y quedó como «TP (exchange)».
  - Qué pasó: el motor pidió el cierre `time` y Blofin ejecutó la orden a mercado. Justo después, `fills-history` todavía no listaba el fill, así que el bucle de cierres no pudo liquidar la operación. La reconciliación vio que la posición ya no estaba en Blofin y la liquidó sin motivo, deduciéndolo por la distancia del precio de salida a SL y TP. ADA salió más cerca del TP.
  - Arreglo: se anota cuándo sale nuestra orden de cierre (`closeSentMs`). Si los fills de cierre no son anteriores a esa hora (con 5 s de margen por el reloj), el motivo es el del motor (`time`, `manual`, `sin_sl`…), en el historial, el log y el diario fiscal.
  - Si Blofin responde que la posición ya estaba cerrada (102005/102022: saltó el SL o el TP antes), se mantiene el motivo del exchange.
  - El histórico de ADA no se toca: el diario es append-only y el historial live no se reescribe.
- **Señales descartadas por `max_positions`:** ahora se registran como las demás causas, con «No se abre LONG/SHORT PAR: máximo de posiciones alcanzado (3/3).» (INFO). Una sola vez por par, dirección y vela; la memoria de deduplicación está acotada a 500 entradas.
- **Panel:** una línea nueva «Objetivo» con tooltip. En modo Gran Mago dice que el objetivo es el pivote diario y que takeProfitR (1,7R) no aplica; en modo scanner muestra takeProfitR. La línea de arranque del log también lo aclara.
- Tests: `tests/test_qa_183.py`, con FakeBlofin capaz de listar los fills con retraso.

## 1.8.2

Pasada de calidad del 21/11/2026.

- **Exportación fiscal: el NAS nunca mezcla dos exportaciones.** Si una copia al NAS superaba el timeout y se reanudaba después de una exportación local más nueva, copiaba el sqlite de la exportación antigua y el CSV y el `manifest.json` de la nueva. El SHA-256 del manifest no coincidía con el sqlite que tenía al lado, y no se avisaba. Ahora los ficheros de cada exportación se abren antes de lanzar el hilo de copia, y la copia usa esos descriptores: aunque el staging se regenere, el hilo copia un conjunto coherente. La siguiente copia deja el NAS al día.
- **Funding de Blofin mal formado = «no disponible», nunca 0.** Si `GET /api/v1/account/funding-fees` respondía con un objeto en vez de una lista o con algún cargo ilegible (`fundingFee` no numérico, NaN o una fila que no es objeto), se anotaba funding 0 USDT como dato del exchange (`funding_status` `exchange`). Ahora se anota como `unavailable`, igual que cuando la petición falla. Una lista vacía (o `data: null`) sigue siendo 0. Se ajusta el test de 1.7.2 que daba por buena la suma ignorando los cargos ilegibles.
- **Mensaje de copia fallida sin duplicar:** un error del sistema al copiar (p. ej. disco lleno) salía como «copia a X fallida: copia a X fallida: OSError(...)». Ahora sale una vez, con la causa (`OSError: [Errno 28] No space left on device`).
- Tests: `tests/test_qa_1_8_2.py` (4 tests). Cubren una copia colgada que se reanuda después de una exportación nueva, el disco lleno durante la copia (sin ficheros parciales) y las respuestas de funding mal formadas.

## 1.8.1

- **Exportación fiscal al NAS sin colgarse.** En 1.8.0, con `fiscal_export_dir` en una carpeta SMB/CIFS (`/share/nas_ugreen/granmago-fiscal`), el backup de SQLite se hacía directamente sobre el NAS. El bloqueo de ficheros de SQLite sobre CIFS se colgaba y solo quedaba un `.fiscal_journal_demo.sqlite.*.tmp` de 0 B, sin CSV, sin manifest y sin nada en el log.
- **Staging local:** la exportación completa (backup sqlite, CSV y `manifest.json`, por modo) se genera siempre primero en local, con la misma escritura atómica y el mismo control de secretos que en 1.8.0.
  - La carpeta es `/share/granmago-fiscal` (disco local de HA). Si no se puede escribir, se usa `/data/granmago-fiscal-staging`.
  - Si el destino es el propio staging (el valor por defecto), no se copia nada.
- **Copia al destino:**
  - se copian los ficheros ya generados, enteros: cada uno a un `.tmp` en el destino, fsync, comprobación de tamaño y SHA-256, y `os.replace`;
  - `manifest.json` va el último;
  - en el NAS no se hace ninguna escritura sqlite.
- **Timeout:**
  - la copia corre en un hilo aparte con un límite de `fiscal_export_timeout_seconds` (opción nueva, por defecto 60 s, de 5 a 600);
  - un montaje colgado no bloquea ni el hilo de exportación ni el motor;
  - mientras una copia siga colgada no se lanza otra.
- **NAS no montado o con fallo:**
  - motivos: que falte la carpeta padre, que falte la carpeta, que `/share/<nombre>` no sea un punto de montaje, que no haya permiso de escritura, un timeout o un error de copia;
  - se registra un WARNING con la ruta y la causa (la 1.ª vez, cuando cambia la causa y cada 10), con un único aviso deduplicado en el panel;
  - la exportación local queda intacta;
  - la ruta del NAS nunca se crea.
- **Limpieza:** antes de cada exportación se borran los `.tmp` huérfanos (`.fiscal_journal_*.tmp`, `.manifest.json.*.tmp`) del destino y del staging.
- Tests: `tests/test_fiscal_export_181.py` (10 tests). Cubren un destino lento que supera el timeout, un destino ausente, un punto de montaje ausente, la limpieza de `.tmp` huérfanos, que staging y destino tengan el mismo contenido (SHA-256), que no se abra sqlite en el destino, la elección del staging y los secretos. Se ajustan los tests de 1.8.0 para usar un staging temporal.

## 1.8.0

- **Exportación del diario fiscal a /share.** El complemento copia cada `fiscal_journal_<modo>.sqlite` (demo ahora, `real` cuando exista) a `/share/granmago-fiscal/` para que se pueda leer fuera de él:
  - `fiscal_journal_<modo>.sqlite`: copia consistente con la API de backup de SQLite, nunca `cp` en caliente. Queda en `journal_mode=DELETE` y conserva los triggers append-only.
  - `fiscal_journal_<modo>.csv`: la vista `trades_eur` (operaciones + tipo BCE), con la columna `mode` (paper/demo/real).
  - `manifest.json`: hora, versión, filas y SHA-256 de cada fichero.
  - Escritura atómica: fichero temporal en la misma carpeta, fsync y rename. Permisos 0644.
  - El diario original se abre en solo lectura y no se modifica nunca.
- **Opciones nuevas:**
  - `fiscal_export_dir` (por defecto `/share/granmago-fiscal`). Para el NAS: `/share/nas_ugreen/<carpeta>`.
  - `fiscal_export_minutes` (por defecto 15; 0 = solo tras cada cierre).
  - `map: share:rw` en `config.yaml`.
- **Cuándo se exporta:** tras cada cierre y cada N minutos, en un hilo propio. Un NAS lento o desmontado nunca bloquea el trading.
- **Fallos:** si la carpeta no existe (NAS desmontado) o no se puede escribir, solo se registra un aviso deduplicado (contador y última vez), que desaparece al volver a exportar bien. La carpeta por defecto se crea si existe `/share`; cualquier otra ruta tiene que existir ya, para no crear en local una carpeta que debería estar en el NAS. Una ruta dentro de `/data` se rechaza.
- **Sin secretos:** antes de publicar cada fichero se comprueba que no contiene la API key, el secret, la passphrase, el token de control ni los tokens de HA. Si apareciera alguno, esa exportación se cancela y no se publica nada.
- **Traza fiscal por operación (demo/real), esquema 2 del diario.** Migración idempotente con `ALTER TABLE ADD COLUMN`: no reescribe ninguna fila existente (las antiguas quedan con NULL en las columnas nuevas).
  - Faltaba y se añade:
    - `entry_trade_ids`: tradeIds de los fills de entrada, leídos en `fills-history` filtrando por el orderId de entrada;
    - `entry_fee_usdt` y `exit_fee_usdt`: comisiones separadas, la de entrada ahora sale de los fills y no del detalle de la orden;
    - `fee_source`;
    - hora de apertura del primer fill de entrada (`open_time_source`/`close_time_source`; antes salía del `updateTime` de la orden);
    - `missing_fields`, que señala lo que Blofin no dio;
    - `row_hash_version`.
  - Funding: sin dato de Blofin, `funding_status = unavailable` (antes `pending` con 0) y el CSV lo deja vacío. Si la operación dura más de 7 días (la consulta de funding de Blofin cubre como máximo 7), queda como `exchange_partial_7d`.
  - Ya estaban y se comprueban: orderId de entrada y salida, tradeIds de salida, comisiones de los fills de salida, `fundingUsdt` y horas de apertura y cierre.
- Tests: `tests/test_fiscal_export_180.py` (13 tests). Cubren los campos fiscales en demo y en `real` con el simulador, la migración sin tocar filas, la exportación sqlite/CSV/manifest, la columna `mode`, la exportación tras un cierre y por intervalo, la ruta configurable, la ruta inexistente y la ausencia de secretos.

## 1.7.7

- **Alerta de saldo Blofin.** El 20/11 entre las 07:18 y las 07:30 (Madrid), `GET /api/v1/account/balance` devolvió `code=500 «Server internal error»`. El panel siguió mostrando 4 veces «Balance demo no disponible» después de que Blofin volviera a responder.
  - **Reintento con espera:** la lectura del saldo (un GET, nunca órdenes) se reintenta ante errores transitorios: código 5xx de Blofin, timeout, conexión cortada o HTTP 5xx. Son 3 intentos con esperas de 0,5 s y 1,5 s, como máximo 2 s por ciclo. Un 429/403 o un error de negocio no se reintenta.
  - **Deduplicación:** una alerta repetida (misma clave o mismo texto) es una sola entrada con `count`, `firstAt` y `at` (última vez). El panel muestra «(×N, última hh:mm:ss)». El log la anota la 1.ª vez y cada 10 repeticiones.
  - **Limpieza:** «Balance demo no disponible» desaparece en cuanto el saldo se vuelve a leer bien.
  - **Sin datos inventados:** si Blofin no da el saldo, se mantiene la última lectura real con su antigüedad. No se usa ninguna otra fuente.
- Tests: `tests/test_blofin_alerts_177.py` simula el 500 de Blofin. 5 de sus 6 tests fallan en 1.7.6; el sexto comprueba que no se reintentan los errores de negocio.

## 1.7.6

- **Demo: Equity y PnL total en USDT.** Blofin devuelve `totalEquity` "en USD" (según su documentación), y el panel lo mostraba como la Equity en USDT. El saldo inicial demo también salía de ese campo. Por eso las tarjetas no cuadraban.
  - Ejemplo con la cuenta real (19/11, 16:56): saldo libre 742,54 + margen 255,41 + PnL no realizado de Blofin 15,82 = **1013,77 USDT** (`details[USDT].equity`). El panel mostraba 1012,79, que es la misma cantidad en USD (USDT ≈ 0,99904 USD).
  - Ahora la Equity demo y el saldo demo salen de `details[USDT].equity`; `totalEquity` solo se usa si falta la fila de USDT.
- **Saldo inicial demo en USDT.** La migración única `1.7.6-demo-usdt-base` convierte el saldo inicial que había en USD con la relación USDT/USD de la propia cuenta. En la cuenta real: 999,416 USD → 1000,38 USDT.
  - El PnL total pasa de +13,37 (en USD) a +13,39 USDT, el mismo resultado económico ya en la misma unidad que la Equity.
  - Deja constancia en el registro y en `demoBaseMigration`. No toca el historial, las posiciones ni Blofin.
- Si el saldo inicial demo se fija con una posición abierta, se descuenta el PnL no realizado de esa posición (antes quedaba dentro de la base).
- FakeBlofin devuelve `totalEquity` en USD (×0,999035), como la cuenta real.
- Tests: `tests/test_pnl_demo_176.py` (5 tests, todos fallan en 1.7.5) con las cifras reales del 19/11. Se ajustan los tests que daban por hecho que Equity = `totalEquity`.

## 1.7.5

- **Libro paper con el saldo demo de 1.7.0 (999,282 en vez de 10.382,24 USDT).**
  - **Qué pasaba:** en el complemento (1.7.4, demo) la migración `1.7.1-ledgers` constaba como hecha, pero la copia del libro paper seguía con el saldo de Blofin de 1.7.0: 999,282 USDT, inicial 10.000, 8 operaciones, fecha 14/11 20:24. Al volver a `trading_mode: paper` se habría restaurado 999,282.
  - **Causa:** la migración 1.7.1 solo daba la copia por contaminada si su saldo era igual al saldo actual. Cuando arrancó la 1.7.1, `trading_cycle` ya había actualizado el saldo con una lectura nueva de Blofin (999,416), así que la copia se conservó tal cual y la migración se marcó como hecha.
  - **Arreglo:** nueva migración única `1.7.5-paper-rebuild`, que funciona aunque `1.7.1-ledgers` ya esté marcada.
    - Comprueba el libro paper (la copia en demo o el libro activo en paper) contra su propia regla: saldo = `initialBalance` + PnL realizado de sus operaciones paper − comisiones de entrada de sus posiciones abiertas.
    - Lo reconstruye solo si se dan las dos condiciones que deja la contaminación de 1.7.0. La primera: la diferencia supera 5 USDT o el 1 % del saldo inicial. La segunda: el saldo coincide (±5 %) con una cifra demo de Blofin que ya tenemos (saldo o inicial del libro demo, o `exchangeAccount`).
    - Con el estado del 19/11 el resultado es 10.000 + 382,24 = **10.382,24 USDT** con sus 8 operaciones. Un libro paper que no cuadra pero no parece demo solo se registra.
    - Guarda la copia anterior en `/data/paper_snapshot_backup_<libro>_<fecha>.json`, lo anota en el registro (`Migración 1.7.5: …`) y deja el resumen en `lastPaperRebuild`.
    - No toca el libro demo, sus posiciones (el SOL-USDT abierto) ni Blofin: no hace ninguna llamada.
    - No adivina nada: si falta `initialBalance` o el historial está truncado a 200 filas, solo lo registra.
    - Es idempotente: un libro correcto no se toca, ni siquiera forzando otra pasada.
- Tests: `tests/test_paper_rebuild_175.py` (7 tests; 5 fallan en 1.7.4). Reproducen el estado del 19/11 y comprueban la idempotencia, que el libro demo queda intacto, el caso paper activo, que los libros sanos no se tocan y la causa raíz.

## 1.7.4

Pasada de calidad del 17/11/2026 (smoke paper/demo + exploratorio sobre 1.7.2–1.7.3).

- **Demo: las órdenes usan las especificaciones del exchange demo.** El tamaño (`lotSize`, `minSize`, `maxMarketSize`) y el redondeo de SL/TP (`tickSize`) de las órdenes demo se calculaban con `GET /api/v1/market/instruments` del exchange **real**. Las listas públicas del 17/11/2026 difieren en pares configurados: ADA, DOGE, XRP y PEPE (lote 0,01 real / 0,1 demo), LINK y ZEC (0,1 / 1), DOT, ENA y PEPE (tick 10 veces mayor en demo) y `maxMarketSize` de SOL, TAO, WLD, XRP, INJ y ETH. Blofin demo podía rechazar esas entradas o el SL/TP. Ahora la entrada y el movimiento del SL leen `instruments?instId=` de `demo-trading-openapi.blofin.com` (caché propia de 10 min). Precios y escaneo siguen saliendo del mercado real.
- **Trading bloqueado con el libro demo activo.** Con `trading_mode: demo` sin claves (o `live`), el libro activo sigue siendo el demo, pero el panel lo calculaba como paper: Equity = saldo (que ya es `totalEquity` de Blofin) + PnL no realizado, contando dos veces el PnL. Ahora manda el libro (`ledgerMode`): Equity de Blofin mientras el saldo sea reciente y "sin saldo Blofin reciente" después. Además, cerrar una posición DEMO (botón o kill switch con `closeAll`) se rechaza con `409 trading_bloqueado` en vez de quedar en cola y dispararse en Blofin cuando vuelva el modo demo.
- `/api/reset` y `/api/start` ignoran un `initialBalance` `NaN`/`Infinity` (por API; `NaN` pasaba el filtro `bal <= 0` y dejaba el saldo en NaN). Las respuestas de `start`, `stop`, `reset`, `settings` y `close_position` pasan por el mismo filtro de NaN que `/api/state`.
- Panel: un error al dibujar la respuesta de un botón (Iniciar, Detener…) muestra "Error del panel" en vez de "Sin conexión con el servidor", igual que el refresco.
- `tools/run_tests.sh`: crea el `package.json` del directorio de jsdom antes de `npm install` (npm 11 fallaba en silencio y la suite salía con código 1 sin ejecutar nada).
- Tests: `tests/test_qa_1_7_4.py` (8 tests, todos fallan en 1.7.3).

## 1.7.3

- **Panel demo: saldo libre y margen en uso.** En demo la tarjeta "Balance (Blofin demo)" mostraba `details[USDT].balance` ("Cash balance"), que excluye el margen aislado de las posiciones abiertas: 838 junto a una Equity de 1000,43 parecía dinero perdido. Ahora:
  - La tarjeta se llama **"Saldo libre (fuera de posiciones)"** y muestra `details[USDT].available` ("Available balance" en la doc de Blofin), con 2 decimales. Si Blofin no lo envía, usa `balance`.
  - Nueva tarjeta **"Margen en uso"** (solo en demo). Es la suma del campo `margin` de cada posición en `GET /api/v1/account/positions` (`initialMargin` en las de margen cruzado), leída en la misma reconciliación que el saldo. Si las posiciones no se pueden leer, se usa `details[USDT].isolatedEquity − isolatedUnrealizedPnl`.
  - Las dos tarjetas llevan un tooltip: "Equity = saldo libre + margen en uso + PnL no realizado (Blofin)".
  - La Equity sigue siendo `totalEquity`. Paper no cambia.
- `exchangeAccount` guarda además `positionsMargin`, `currencyIsolatedEquity`, `frozen`, `orderFrozen` y `availableEquity`. `display` añade `balanceSource`, `marginUsed` y `marginSource`.
- Tests:
  - contrato del panel con la etiqueta, la tarjeta y los tooltips en los 14 estados, y la identidad saldo libre + margen + no realizado = Equity;
  - ejemplos literales de la doc (balance y positions) con sus alternativas de reserva;
  - FakeBlofin descuenta el margen aislado del saldo, como la cuenta demo real.

## 1.7.2

- **"Equity: Sin precio Blofin fresco" / "No disponible" intermitente.** 1.7.0 bajó el límite de frescura del precio a 10 s (ts del libro) pero el vigilante de posiciones seguía refrescando cada 20 s: durante ~la mitad de cada ciclo el panel marcaba las posiciones como sin precio. Ahora el vigilante refresca cada 5 s y el panel solo llama "sin precio" a un precio de más de 30 s (`DISPLAY_MAX_AGE_SECONDS`). La ejecución (SL/TP, entradas, cierres) sigue exigiendo un precio de ≤ 10 s pedido justo antes de actuar.
- Con el bot detenido y posiciones abiertas (en demo viven en Blofin) el precio y el PnL siguen actualizándose para el panel, sin ejecutar SL/TP desde el bot.
- Demo: la cuenta Blofin se lee con el formato de la documentación (`totalEquity`, `details[USDT].equity/balance/available/isolatedUnrealizedPnl`) y se guarda en `exchangeAccount`; la Equity del panel en demo es la de Blofin (sin sumar dos veces el PnL no realizado). Cada posición demo guarda `markPrice` y `unrealizedPnl` de Blofin (`exchangeMark`), que el panel muestra si falta un precio local fresco.

**Auditoría de robustez 1.7.2** (mismo tipo de fallo: dos piezas con supuestos distintos):

- Panel: un fallo puntual de refresco ya no borra un precio que sigue dentro de los 30 s; la frescura de pantalla depende solo de la edad del último precio Blofin bueno.
- Panel: la edad del saldo Blofin se calcula en el servidor (`ageSeconds`), no con el reloj del navegador contra un ts del servidor. El sello `fetchedAtMs` lo pone el servidor.
- Panel: balance, equity, no realizado y PnL salen de un único cálculo del servidor (`display`). En demo la Equity es `totalEquity` de Blofin, nunca saldo + no realizado; la tarjeta Balance muestra `details[USDT].balance`. Marcas Blofin de más de 180 s no se muestran.
- Panel: un error de dibujo ya no se presenta como "Sin conexión con el servidor"; se ve "Error del panel: …" y va a la consola. Celdas del escaneo/historial sin "undefined"/"NaN" con datos incompletos; historial escapado.
- `/api/state` y `/api/health` nunca emiten `NaN`/`Infinity` (JSON inválido que dejaba el panel en "Sin conexión").
- Demo: los pares que no existen en Blofin demo (IOST-USDT) se excluyen del escaneo y de las entradas; la lista se carga al arrancar, antes del primer escaneo, y se conserva si una recarga falla.
- Demo: lectura defensiva de las respuestas de Blofin (`num()`): una posición ilegible nunca cuenta como "sin posición" (estado seguro), fills con tamaño 0 o ts ilegible ya no dan ZeroDivisionError/ValueError, funding no numérico se ignora, un `averagePrice` "0.000" (orden aún sin fill, como en la doc) nunca se apunta como entrada a 0, NaN/inf se descartan.
- Demo: un rechazo del limitador de peticiones antes del POST es una negativa limpia (`not_sent`), no una orden ambigua (antes: estado seguro falso). La consulta tras ambigüedad tolera límites y errores.
- Demo: el SL/TP adjunto que aparece tarde en `orders-tpsl-pending` se reconsulta antes de colocar un segundo TPSL (sin SL duplicado).
- Demo: los cierres que fallan se reintentan cada 15 s (antes cada 5 s), con el control en memoria para que un reinicio reintente de inmediato.
- Reloj: se mide la desviación del reloj local contra la cabecera `Date` de Blofin (mediana de 20); con más de 2 s hay alerta y sale en `/api/health` (`clockSkewSeconds`).
- Pares: el disyuntor solo degrada por fallos seguidos; fallos aislados separados más de 60 s ya no se acumulan.
- Hilos: escaneo, vigilante y trading se supervisan (se reinician si fallan o terminan, con alerta) y laten en cada vuelta y en cada par del escaneo; `/api/health` muestra `threads` y `ok=false` si alguno se para.
- El escaneo registra su duración (`lastScanSeconds`) y avisa si se acerca a la vigencia de las señales.
- Tests nuevos: invariantes de tiempos (fallan con los valores de 1.7.0), contrato panel↔API con render headless real de `index.html` (jsdom) en 14 estados, simulación de ~6 h con reloj falso (latencia, timeouts, 5xx, 429, libros vacíos, IOST, reinicios, paper→demo→paper→demo, bot parado, kill switch), ejemplos literales de la doc de Blofin y variantes malformadas, universo demo, desviación de reloj, disyuntor, supervisión y estrés concurrente.

## 1.7.1

- **El estado sobrevive a los reinicios.** `load_state()` solo conservaba las claves de `default_state()`, así que `killSwitch`, `paperSnapshot`, `balanceSource` y `lastReconcileAt` se perdían en cada reinicio: un kill switch activado por API se desactivaba al reiniciar y la copia del libro paper se volvía a tomar con el saldo demo. Ahora son claves persistentes (más `ledgerMode`, `demoLedger` y `migrations`).
- **Libros paper y demo separados.** En demo el libro activo es el de la cuenta Blofin: historial propio (solo operaciones demo) y saldo inicial = primer saldo que devuelve Blofin. El libro paper se guarda una sola vez al pasar de paper a demo y nunca con un saldo de Blofin. Al volver a `trading_mode: paper` se restaura tal cual; el libro demo queda guardado para la próxima vez. En demo, Iniciar ignora el saldo inicial del formulario y Reset sigue desactivado; un Reset en paper conserva el kill switch y el libro demo.
- **Migración única 1.7.1** para estados de 1.7.0 en demo: si la copia paper falta o tiene el saldo demo, se reconstruye con `initialBalance` + suma del PnL de las operaciones paper (las filas sin `exchange`), p. ej. 10000 + 382,24 = 10382,24 USDT con sus 8 operaciones; el libro demo se queda solo con las operaciones de Blofin. Se ejecuta una vez (`migrations`).
- **Panel**: insignia de modo (PAPER / DEMO / BLOQUEADO), insignia de ESTADO SEGURO con sus motivos y avisos (error de trading, kill switch, alertas de trading). PnL del libro activo; "—" mientras demo espera el primer saldo. En demo se desactivan Reset, saldo inicial, riesgo y apalancamiento (vienen de las opciones del complemento).

## 1.7.0

- **Trading en Blofin Demo (opcional).** `trading_mode: paper` sigue siendo el defecto y no cambia nada. Con `trading_mode: demo` y las tres claves de una API key de *Demo Trading*, las entradas Gran Mago se ejecutan en `https://demo-trading-openapi.blofin.com`: orden a mercado con `clientOrderId` determinista por señal, SL y TP adjuntos a la orden (y, si no aparecen, TP/SL de posición), margen aislado, modo `net`, tamaño redondeado a `lotSize`/`minSize`/`maxMarketSize` y precios a `tickSize` por el lado seguro. Tras un timeout se consulta por `clientOrderId`, nunca se reenvía a ciegas; si el resultado sigue siendo desconocido el bot entra en **estado seguro** y no abre nada más. Reconciliación al arrancar y cada minuto (posiciones, TP/SL vivos, órdenes pendientes). Presupuesto de 25 peticiones privadas por 10 s (Blofin permite 30). Cierres, PnL, comisiones y funding salen de los fills reales de Blofin. Diario fiscal propio `fiscal_journal_demo.sqlite` (modo `demo`, campos del diario de la PR #14).
- **`trading_mode: live` (dinero real) bloqueado en código**: el bot no arranca el trading y muestra el error.
- **Kill switch**: opción `kill_switch` y `POST /api/kill_switch {"enabled": true, "closeAll": true|false}`. Bloquea entradas nuevas y, si se pide, cierra todas las posiciones (en demo, a mercado en Blofin).
- **Seguridad (C5)**: los endpoints que cambian algo (`start`, `stop`, `reset`, `settings`, `scan`, `close_position`, `kill_switch`) solo responden desde el panel de HA (ingress), loopback, o con la cabecera `X-GranMago-Token` igual a la opción `control_token`. Las lecturas (`/api/state`, `/api/health`) siguen abiertas. Las claves son opciones `password`, se pasan por entorno, se censuran en logs y nunca salen en el estado.
- **Robustez de datos Blofin (informe P0–P4)**: precio de ejecución = mid de `books?size=1` y frescura por el `ts` del libro (≤ 10 s), en vez del `last`/`ts` del ticker, que envejece en pares sin trades (C1). La vela recién cerrada se acepta 180 s tras el cierre de 4H (Blofin publica la nueva a los ~70 s, C2). Los pares fallidos se reintentan al final del escaneo. Motivo exacto de cada rechazo y contadores por endpoint (ok, fallos por motivo, p50/p95) en `/api/state` → `market` y `/api/health`. Sesión HTTP compartida, instrumentos en caché 10 min, timeouts (3 s, 3 s) y backoff con jitter. Un par con 3 fallos seguidos o 60 s sin precio válido queda **degradado** (sin entradas) y necesita un ciclo sano antes de volver a abrir.
- Nuevo `GET /api/health` (versión, modo, estado seguro, kill switch, pares degradados, alertas) para sensores REST de HA.

## 1.6.2

- Fuente de mercado exclusiva Blofin para velas y ticker fresco de entradas, PnL y todos los cierres; se elimina el fallback externo y el uso de cierres de vela como fills en vivo.
- Validación de instrumento, timestamps/frescura, valores finitos, libro y coherencia de entrada. Sin precio válido no se ejecuta; la interfaz no presenta PnL/equity obsoletos como actuales.
- Reintentos GET Blofin acotados con backoff, presupuesto, limitación global de tasa y Retry-After. Monitor por posición en paralelo, sin red bajo lock ni duplicación de operaciones.
- Auditoría de proveedor/timestamp/precio para nuevos fills. No reescribe historial, no ajusta la pérdida XMR ni cambia estrategia o fórmula de riesgo. Tests aislados de regresión, errores, frescura, reintentos y concurrencia; replays históricos separados de las puertas en vivo.

## 1.6.1

- No cambia el comportamiento respecto a 1.5.2. El complemento ya estaba instalado como 1.6.0 por una etiqueta anterior, puesta sin implementar la estrategia v7, y Home Assistant no ofrece una versión más baja. Esta sube a 1.6.1 para que la actualización sí aparezca.
- Trae las correcciones de 1.5.2: una señal (par, dirección y cierre de la vela de 4H) abre como máximo una operación; no se entra si el precio del escaneo ya está en el stop o más allá, o ya ha llegado al objetivo, y la entrada usa ese precio; `pairs: []` vuelve a los 28 pares y sustituye la lista guardada en el estado. La estrategia v7 sigue sin estar implementada.

## 1.5.2

- Una señal (par, dirección y cierre de la vela de 4H) abre como máximo una operación. El escaneo de cada 90 s seguía viendo la misma señal hasta el siguiente cierre, y al saltar el stop volvía a entrar al precio de esa vela aunque el mercado ya estuviera por debajo. La entrada usa el precio del escaneo. Si ese precio ya está en el stop o más allá, o ya ha llegado al objetivo, la operación no se abre.
- `pairs: []` usa los 28 pares de la monitorización y sustituye la lista guardada en el estado (por ejemplo los 12 de 1.5.0). bashio exporta una lista vacía como cadena vacía; antes eso se leía como opción ausente y ganaba el `state.json`.

## 1.5.1

- El complemento arranca. 1.5.0 copiaba una lista fija de archivos y no metía `granmago_strategy.py` en la imagen, así que el proceso moría con `ModuleNotFoundError` antes de escanear. El Dockerfile copia ese módulo, y un test falla si `server.py` importa un módulo local que la imagen no incluye.
- La página de configuración se queda en lo que un usuario cambia de verdad: `log_level`, `initial_balance`, `risk_pct` (1), `leverage` (3), `max_positions` (3), `fee_pct_per_side` (0,06), `slippage_pct_per_side` (0,02) y `pairs` (los 28 del walk-forward). El resto de la monitorización queda fijo: estrategia Gran Mago, variante A, estilo sweep, setups both, sin promedios, salida por agotamiento, 15 velas, margen de stop 0,3 %, objetivo 1,7 R, trailing apagado, sin filtro de régimen, sin enfriamiento y escaneo cada 90 s.
- Una instalación que venga de 1.5.0 trae las claves viejas (`strategy`, `entry_threshold`, `trailing_*`, `regime_*`, `granmago_*` y el resto). El esquema ya no las declara. El arranque las ignora y, si la API del Supervisor responde, las borra para que no se queden avisos. Si esa API no responde, el proceso arranca igual. El Supervisor solo rellena el defecto de una clave que falta: riesgo, apalancamiento, máximo de posiciones, comisiones y pares que ya estuvieran guardados se conservan. Una instalación nueva usa los defectos de arriba.
- El estado de `/data` (balance, posiciones e historial), incluido un `openPosition` de versiones anteriores o un libro de 1.5.0, se carga sin cerrar operaciones.

## 1.5.0

- Modo de estrategia seleccionable. `strategy: scanner` (el defecto) deja el bot de 1.4.0 igual. `strategy: granmago` entra y sale con las reglas del curso de Gran Mago, no con el score.
- Variante `a`: largos y cortos, confirmación con dos cierres de 4H, sin promediar. Variante `b`: solo largos, confirmación con un cierre de 12H (las velas de 12H salen de tres velas de 4H de Blofin, 00:00 y 12:00 UTC).
- Tendencia por la EMA50 semanal y diaria. Si se contradicen, manda la diaria. Hacen falta dos cierres seguidos al otro lado de la media para cambiar de fase.
- Setup A: barrido del pivote de cierre diario más extremo aún no barrido (5 velas a cada lado, ventana de 30 días) y los cierres de confirmación al otro lado del nivel con más toques (±0,2 %). Una ventana de 90 días dejaba el origen de la tendencia sin barrer y bloqueaba el setup. Setup B: retroceso a favor de tendencia hacia la EMA50 diaria, un máximo/mínimo roto, un imbalance de tres velas o el 50 % de una mecha grande. No se persigue una vela posterior.
- Estocástico 14, 3, 3 como veto (no hay largo con %K > 80 ni corto con %K < 20). El squeeze es el de LazyBear (BB 20/2, KC 20/1,5 sobre la media del true range) y el ADX(14) tiene que estar subiendo. El detalle está en el README.
- El stop queda más allá del extremo barrido, con margen `max(0,5 × ATR14 de 4H, granmago_stop_pad_pct)`. El objetivo es el clúster del swing diario anterior, un 0,1 % por dentro. `granmago_min_rr` en 0 no exige una relación mínima, porque en sus cifras el beneficio medio es menor que la pérdida media.
- Salida opcional por agotamiento del estocástico y del squeeze (`granmago_momentum_exit`, activa) y por tiempo a las 15 velas de confirmación. Sin trailing en este modo. El breakeven (`granmago_breakeven_r`) sale en 0.
- Promedios opcionales (`granmago_max_adds`, 0, 1 o 2) solo al tocar el extremo barrido y antes del stop. La primera entrada reserva el riesgo de los añadidos. Un cierre de confirmación al otro lado del extremo no añade más.
- El riesgo por defecto sigue en 2 % y el apalancamiento en 3, que es lo que él publica para esta estrategia. No hay filtro de noticias: el curso y X se contradicen y aquí no hay calendario.
- `granmago_style: sweep` relaja el setup A para que el barrido sea la entrada. El nivel puede ser un pivote diario de los últimos 20 días, un pivote de 4H de los últimos 30 bars o el máximo/mínimo del día anterior; si se barren varios, se usa el más extremo. El cierre tiene que volver al otro lado de ese precio en las velas de confirmación, y si una vela no lo recupera el barrido se cancela. La tendencia es solo el último cierre diario contra la EMA50. El estocástico confirma con un cruce fuera de 20 (largo) u 80 (corto) en vez de vetar. El squeeze y el ADX se anotan y no bloquean. `granmago_setups` elige `both`, `sweep` o `pullback`. El defecto sigue siendo `strict` y `both`.
- `pairs` elige qué swaps USDT se escanean. El defecto sigue siendo BTC, ETH, SOL, XRP, BNB, ADA, DOGE, AVAX, LINK, DOT, LTC y BCH. El README lista los 28 pares líquidos del walk-forward (esos 12 más ZEC, PEPE, 1000BONK, NEAR, XMR, INJ, SUI, TAO, IOST, XLM, TRX, HBAR, ENA, WLD, AAVE y QNT). Una lista vacía o inválida vuelve a los 12. Como máximo 40 símbolos. Una posición ya abierta fuera de la lista se sigue vigilando.

## 1.4.0

- Comisión taker y slippage en el paper y en el backtest (`fee_pct_per_side`, `slippage_pct_per_side`). Por defecto 0, así que el balance de una instalación actual no cambia hasta que se pongan. El taker de Blofin ronda 0,06 % y un slippage de 0,02 % por lado es el supuesto usado en la evaluación.
- El trailing puede armarse en múltiplos de R (`trailing_activation_r`). Con 0 se mantiene la activación en porcentaje del nocional. `trailing_keep_tp` deja el objetivo puesto al armarse; por defecto se sigue quitando.
- Objetivo configurable (`take_profit_r`, 1,7) y parcial opcional (`partial_tp_r` en 0, `partial_tp_fraction` 0,5). Tras el parcial el stop puede pasar a breakeven.
- Stop por ATR(4H) opcional (`stop_mode`: `swing` o `atr`). El defecto sigue siendo el swing de 10 velas, con el mismo suelo del 1,2 % y el mismo tope del 8 %.
- Enfriamiento por par (`pair_cooldown_minutes`, 0) y tope de riesgo abierto en la misma dirección (`max_same_direction_risk_r`, 0). El tope cuenta el riesgo inicial de cada posición hasta que se cierra del todo.
- El historial guarda `initialSl`, `riskAmt`, `initialRiskAmt`, `rMultiple` y, si hubo parcial, `tradePnl` y `tradeR` de la operación completa.
- El score ya no recorta 105 a 100. El sesgo pasa de 35 a 30 puntos para que el bonus de estocástico quepa en 100. 100 exige el bonus; 95 es el setup completo sin él. 90 sigue coincidiendo con 95, porque el siguiente score real es 80.
- Filtro de régimen opcional (`regime_filter`: `off`, `slope`, `adx`, `er`, `slope_adx`, `slope_er`). `off` no cambia las entradas. `slope` usa la pendiente de la EMA50 diaria (5 velas): no abre largos si baja ni cortos si sube. ADX(14) y el efficiency ratio de Kaufman (20 velas de 4H) exigen un mínimo (`regime_adx_min` 20, `regime_er_min` 0,2).
- `risk_pct` y `leverage` del complemento se aplican en cada arranque y pisan los valores guardados en `state.json`. La página puede cambiarlos hasta el siguiente reinicio.

## 1.3.0

- Hasta `max_positions` operaciones abiertas a la vez (entero, por defecto 5, de 1 a 12). Cada una va en una moneda distinta: no se repite el par ni se cubre el mismo activo en largo y corto.
- En cada escaneo automático se rellenan los huecos libres con los pares que llegan a `entry_threshold`, el mejor score primero. Varios pares del mismo escaneo pueden abrirse. Un escaneo manual no abre operaciones.
- Cada posición lleva su propio SL, TP y trailing (activación sobre su nocional, distancia sobre su riesgo inicial, breakeven, solo se aprieta). Los motivos de cierre siguen siendo SL, TP, trailing y manual.
- El riesgo de cada entrada sigue siendo `risk_pct` del balance realizado en ese momento. Con 5 posiciones el riesgo a stop puede llegar a 5 × `risk_pct`. El 2% por defecto no cambia.
- El nocional nuevo se recorta, o no se abre, si la suma de nocionales pasaría de balance × apalancamiento. Una posición ya abierta no se recorta ni se cierra por ese tope.
- La página muestra la tabla de posiciones, el PnL no realizado, el equity y «x/5 posiciones». `POST /api/close_position` recibe `{"pair": "ETH-USDT"}`.
- Un `state.json` de 1.2.0 con `openPosition` (la short de ETH-USDT incluida) pasa a la lista al arrancar, sin cerrarla. Balance e historial se conservan.

## 1.2.0

- La entrada automática exige el score máximo: opción `entry_threshold` (entero, por defecto 100, de 0 a 100). Con el valor por defecto solo abre si el score es 100.
- El ranking marca LONG/SHORT solo cuando el score llega a ese umbral. El escaneo, una sola posición, el cierre manual y el trailing no cambian.

## 1.1.0

- El escaneo automático sigue cada intervalo aunque haya una posición abierta. Actualiza las señales y no abre una segunda posición.
- Botón **Cerrar posición** y `POST /api/close_position`: cierra a mercado, motivo `manual`, mismo cálculo de balance que un SL/TP.
- Trailing stop (activo por defecto). Se arma cuando el PnL no realizado llega a `trailing_activation_pct` (1% del nocional). Entonces desaparecen el TP y el SL iniciales y solo puede cerrar el trailing, con motivo `trailing`, o un cierre manual. La distancia es `trailing_distance` (0.5 del riesgo inicial) desde el mejor precio. Al activarse el stop queda como mínimo en el breakeven y después solo se aprieta.
- `trailing_enabled` en false deja el SL y el TP fijos.
- No hay cierre por tiempo. Un estado de 1.0.0 con posición abierta se carga, se rellenan los campos que falten y la operación sigue.

## 1.0.0

- Versión inicial del complemento.
