# H1 · Banco de medida, pieza 7

> **Current — 24 dic 2026.** Procedimiento de medida reutilizable; no constituye una aceptación de la integración de Turtle Duo. Véase [la dirección vigente](../../README.md).

## TL;DR

H1 tools and earlier phone-bench observations exist; the physical H1 acceptance measurements and mounted Turtle Duo audiovisual qualification remain pending. A accepted in the isolated E1 motion-contract lab does not pass H1 or any physical gate.

**Current traceability — reviewed 30 December 2026:** [Phase 3 / parked AV](../platform/turtle-duo-roadmap.md#phase-3--lean-pi-runtime-and-parked-accessible-av-e2-e3-early-e7), [E3/E4/E7 method and current targets](turtle-duo-inference-experiments.md#4-e3e4e7-av-camera-and-placement), [architecture §7](turtle-duo-distributed-architecture.md#7-accessible-audiovisual-behavior-and-charging) and [S13](../platform/turtle-duo-safety.md#verification-matrix) govern current integration. Links to the historical phase plan below identify the source of the original H1 method/thresholds, not an active purchase or implementation gate. No fallback purchase or charging/physical activity is released by this record.

## Original H1 record — 20 December 2026, retained in Spanish

The original procedure, measurements, pending rows and limitations below are preserved. “Current”, “next” and environment/device statements refer to that record's date; obtain an authorized current setup before another run. This documentation review runs no new tests and changes no threshold or result.

Preparado el 20 de diciembre de 2026. **H1 pendiente de medidas físicas**, no aprobado. La tabla viva está en [head-h1-results.md](head-h1-results.md). Los requisitos siguen siendo los de [phases.md](../platform/historical/phases.md#h1--the-eye-that-listens-iphone-7-bench). No se modifica el protocolo v1 ni su schema.

## Preparación

Host: **MacBook Pro M1 Pro**, no el iMac de 8 GB. El iMac sigue siendo la estación de compilación/instalación para los iPhones. Target existente: **iOS 15.6**; teléfonos según el inventario local: iPhone 7 `eyes` y 6s `mouth`, iOS 15.8.8. Registrar la versión realmente instalada, no deducirla del target.

Desde la raíz del proyecto:

```sh
cd apps/head-bridge
source .venv/bin/activate
python -m head_bridge.h1 --help
```

Dependencias adicionales del banco: Python con Tk, `espeak-ng`, `whisper-server` y modelo **multilingüe** `ggml-base.bin`. En este Mac se instalaron con `brew install espeak-ng whisper-cpp python-tk@3.12`; el modelo está en `/private/tmp/head-h1-ggml-base.bin` (temporal, fuera de Git). Homebrew actualizó Python a 3.12.16; se actualizó el venv con `python3.12 -m venv --upgrade .venv`. Si `/private/tmp` se limpia, descargar el modelo del [repositorio indicado por whisper.cpp](https://huggingface.co/ggerganov/whisper.cpp/tree/main). No es una grabación.

Abrir las apps en primer plano, dar antes permisos de cámara/micrófono y cerrar otros bridges: solo se permite uno por teléfono. No bloquear la pantalla ni abrir Control Center durante una medida. No ejecutar dos comandos H1 sobre `eyes` a la vez. Comprobar la salud de la batería antes de las dos horas enchufado y supervisar la sesión, como exige `phases.md`.

Todos los comandos descubren por Bonjour; `--url ws://…/head` permite una dirección puntual, que no se registra. Para reconexión, preferir descubrimiento porque el puerto puede cambiar. Argumentos globales **antes** del subcomando. `--output /tmp/h1-….jsonl` crea un archivo nuevo exclusivamente con métricas, sin sobrescribir otro. Sin `--output` solo imprime las métricas. `--placement bench` es el valor predeterminado; usar `mounted` solo tras montar de verdad. No incluir IP, nombre Bonjour, UDID, caras, audio ni transcripciones en resultados o Git.

### Motor normal y motor con `engineIdleStopMs: nil`

La única modificación de la app es un argumento de arranque **Debug**, `--h1-keep-audio-warm`, en `HeadLink`. Con él el inicializador recibe `nil`; sin él mantiene 5.000 ms. Release conserva siempre 5.000 ms. No cambia ninguna API iOS ni mensaje. Compilar/instalar con Xcode 26.3 en el iMac, activar el argumento en *Scheme → Run → Arguments Passed On Launch* y lanzar desde ese esquema. El argumento no persiste al abrir desde el icono: no etiquetar esa ejecución como `warm-nil` sin comprobar cómo se lanzó. No se debe cambiar de variante durante una serie.

`--condition warm-nil` **etiqueta** el ensayo, no configura el teléfono remotamente. Tras inicializar el motor espera 7 s antes de cada evento para verificar el caso con nil más allá del tiempo normal de parada. Confirmar en Setup/Audio o con el banco puntual de logs que el motor se mantiene; el bridge no puede demostrarlo por heartbeat. Para `cold`, relanzar sin el argumento y confirmar parada del motor y desaparición del punto naranja durante los 7 s de espera. Con permiso ya concedido se mide el perfil de conversación real, con voice processing.

## 1 · Cara → pupila, L2

```sh
python -m head_bridge.h1 --output /tmp/h1-gaze.jsonl gaze --seconds 420
```

La cámara solo envía `faces`. El bridge elige la caja de mayor área y manda `gaze.set` con transición de 80 ms (la normal). Buzón de un solo objetivo pendiente: no forma una cola de tareas atrasadas. Una lista vacía centra la mirada. No usa el yaw del ISP, que no tiene signo. La transformación de centro de caja a ángulo usa FOV **supuesto** 57° × 44°; sirve para este banco, no sustituye la calibración montada. Comprobar visualmente izquierda/derecha y arriba/abajo antes de medir.

La ventana del Mac alterna cada 2 s: ocultar cara → mostrar en el centro → mover a izquierda → derecha. Usar una cara real, sin fotografías: tapar/destapar con una cartulina opaca y alternar dos posiciones marcadas. Mantener distancia, luz y amplitud. Para filmar a **240 fps reales de captura**, encuadrar pupila, aparición/movimiento de la cara y marcador del Mac a la vez (un espejo puede ayudar). El marcador es una instrucción repetible; **no** es el instante de aparición de la cara. El estímulo se mide en el vídeo, no al recibir `faces`.

Hacer al menos **50 apariciones y 50 movimientos** en series separadas, incluyendo fases desfavorables respecto a los 15 fps del sensor. Por ensayo anotar primer fotograma del estímulo y primer movimiento coherente de la pupila hacia el objetivo, confirmado en el fotograma siguiente. Anotar además llegada al 90 % del desplazamiento para no esconder la transición. Mantener la misma definición en toda la serie. No eliminar ensayos lentos ni caras no detectadas: un ensayo sin respuesta invalida la serie y se registra como fallo. Al revisar, solo trasladar números; no copiar el vídeo al repositorio ni al bridge.

CSV numérico por tipo de estímulo (cabecera `event_frame,response_frame`):

```sh
python -m head_bridge.h1 score --kind gaze --csv /tmp/h1-face-appearance.csv
python -m head_bridge.h1 score --kind gaze --csv /tmp/h1-face-movement.csv
```

Latencia = diferencia de fotogramas × 1000/240. p95 por rango más próximo (`ceil(0,95·n)`), no interpolado. Resolución de cuantización 4,167 ms (no incluye exposición ni rolling shutter); registrar aparte esos límites del grabador y no aprobar un caso fronterizo si son desconocidos. El evaluador exige p95 + un fotograma <150 ms y n≥50 para un aprobado conservador. Un clip exportado a 30 fps en cámara lenta conserva **240** como frecuencia de captura; no calcular con la reproducción. El criterio H1 es físico: ni el tiempo `t_capture → send` ni el simulador lo sustituyen.

## 2 · Evento → sonido local, L1

```sh
python -m head_bridge.h1 --output /tmp/h1-sound-cold.jsonl sound --condition cold --manual-event
python -m head_bridge.h1 --output /tmp/h1-sound-warm.jsonl sound --condition warm --manual-event
# Relanzar app Debug con el argumento nil antes de esta serie:
python -m head_bridge.h1 --output /tmp/h1-sound-nil.jsonl sound --condition warm-nil --manual-event
```

30 ensayos por condición, incluido el **primer** sonido tras parar el motor; no descartarlo como calentamiento. `warm` inicializa el perfil de conversación y mantiene el micrófono abierto, renovándolo mientras espera ESPACIO para garantizar que el motor no se pare aunque tarde el operador. Descarta los frames recibidos: no hay STT ni almacenamiento en esta serie. Registrar esta condición de micrófono abierto, que también puede afectar al ducking. `warm-nil` cierra la sesión tras inicializar el motor y comprueba su permanencia sin captura. `cold` espera 7 s entre ensayos; `warm-nil` también, pero el motor debe seguir encendido. Sonido `tick`, gain 0,3 predeterminado; fijar volumen físico y posición del teléfono y anotarlos. Si no se oye de forma útil, un resultado de latencia no basta. Mantener el 6s mudo.

El modo manual espera ESPACIO y registra `key_event_us` y el intervalo `send_before_us`–`send_after_us` en el reloj común (µs); después dispara `sound.play` sin `at`. El destello registra también el intervalo de **llamada de dibujo**. El modo automático sin `--manual-event` permite repeticiones sin tocar el teclado, pero exige calibrar la presentación del destello para medidas absolutas.

Grabar en **otro dispositivo**, encuadrando tecla/dedo y ventana del Mac, con audio y vídeo sincronizados del mismo archivo. Preferir vídeo normal a 60 fps y audio ≥48 kHz: muchos modos de 240 fps no conservan audio. No usar el micrófono del robot para fechar su propio altavoz. Medir del inicio visible de la pulsación física al primer sonido sobre el ruido de fondo, con umbral fijo y documentado. Ese intervalo es una **cota superior** de la latencia desde el evento que procesa el bridge, porque incluye la entrada del teclado y su despacho; es útil para demostrar <300 ms conservadoramente. Si esa cota falla, no demuestra aún que el tramo bridge→altavoz falle: hace falta la medida absoluta calibrada.

Para el CSV (`event_common_ms,onset_common_ms,uncertainty_ms`), poner el instante común registrado del evento y sumarle el intervalo observado para obtener `onset_common_ms`. En el método de tecla, etiquetar expresamente este segundo número como **cota superior reconstruida**, no como timestamp acústico absoluto. Incluir incertidumbre de fotogramas, sincronía A/V del grabador, elección del umbral y propagación acústica (aprox. 2,9 ms por metro, geometría anotada). No dar por conocida la sincronía A/V del grabador.

```sh
python -m head_bridge.h1 score --kind sound --csv /tmp/h1-sound-cold.csv
```

El evaluador exige n≥30 y **máximo + incertidumbre <300 ms**, más conservador que limitarse a la mediana. Conservar también p95. **El dibujo de Tk no equivale a fotones**: compositor, refresco y scanout pueden retrasarlo. No restar un destello del sonido y atribuir todo el resultado al iPhone sin medir/acotar ese retraso. Si no se puede acotar la presentación o el desfase A/V, dejar la medida absoluta pendiente; no asignarle arbitrariamente ±16,7 ms.

## Desfase de la pieza 6 · `started_at`

```sh
python -m head_bridge.h1 --output /tmp/h1-tts-16k.jsonl timing --condition warm --rate 16000 --tone-seconds 5
python -m head_bridge.h1 --output /tmp/h1-tts-24k.jsonl timing --condition warm --rate 24000 --tone-seconds 5
python -m head_bridge.h1 --output /tmp/h1-tts-48k.jsonl timing --condition warm --rate 48000 --tone-seconds 5
python -m head_bridge.h1 --output /tmp/h1-tts-15s.jsonl timing --condition warm --rate 24000 --tone-seconds 15
```

Repetir también `cold` y `warm-nil`. El PCM se sintetiza en RAM, en tramas de 20 ms, con ritmo fijado contra un origen monotónico (no sleeps acumulados). Registra duración enviada, `started_at`, `ended_at`, exceso de duración, underruns y error del reloj. **El exceso de duración no mide por sí mismo el inicio real.**

En la grabación externa obtener inicio y final reales **mapeados al reloj común con referencia óptica calibrada**, o con cotas explícitas de presentación y A/V suficientemente pequeñas frente a 450 ms. Registrar los dos residuos `inicio_real - started_at` y `final_real - ended_at`, con incertidumbre. No usar `started_at` como ancla de la grabación que pretende contrastarlo. CSV como el de sonido, con `event_common_ms=started_at`, admite residuos negativos:

```sh
python -m head_bridge.h1 score --kind timing --csv /tmp/h1-tts-start-offset.csv
```

Comparar con las líneas numéricas ya disponibles en HeadAudio: recepción de primera trama, entrega al player, inicio planificado, latencia de sesión, primer sample renderizado frente al plan y error de reloj. Revisarlas en vivo con el banco puntual de logs; no volcar mensajes arbitrarios a archivos de resultados.

**Decisión a completar con medida, no tomada aún:**

- Si el inicio acústico llega ~450 ms tarde frente a `started_at`, el final ya coincide y el reloj/node-render permiten predecir el inicio real, corregir el cálculo del timestamp a partir de esos puntos. No sumar una constante de 450 ms sin validar todos los perfiles y tasas.
- Si la demora proviene de audio extra en cola antes del player y se puede reducir manteniendo underruns cero, reducir ese búfer, repetir la matriz y volver a medir ambos extremos. Comparar además `sound.play`: mover timestamps no arregla una latencia acústica ≥300 ms.
- Si ambos extremos tienen igual residuo, investigar la referencia común/A-V y la latencia de salida antes de tocar el prebuffer. Si depende de tasa, estado del motor o carga, no es una constante universal.

Cambiar una implementación para cumplir la semántica existente no cambia v1. Cualquier redefinición incompatible del significado de `started_at` requiere aviso y decisión aparte con Opus alto; no se hace en esta pieza sin ese aviso.

## 3 · Eco y STT local, cinco minutos

En un terminal del **MacBook Pro**, iniciar el servidor así, sin `--convert` y descartando stdout/stderr (pueden contener texto):

```sh
whisper-server -m /private/tmp/head-h1-ggml-base.bin --host 127.0.0.1 --port 8080 -l es -nt >/dev/null 2>&1
```

En otro terminal, con el venv activo y app Debug con el motor nil:

```sh
python -m head_bridge.h1 --output /tmp/h1-echo.jsonl echo
```

El [servidor de whisper.cpp](https://github.com/ggml-org/whisper.cpp/tree/master/examples/server) acepta multipart WAV. El adaptador genera ese WAV en RAM y solo permite HTTP loopback sin proxies ni redirecciones. En el [código del servidor](https://github.com/ggml-org/whisper.cpp/blob/master/examples/server/server.cpp), la ruta sin `--convert` decodifica el contenido en memoria; `--convert` escribe temporales y está prohibido para este ensayo. No usar modo debug, redirecciones a archivos, `--save`, grabaciones de pantalla ni el convertidor ffmpeg. Apagar el servidor con Ctrl-C al terminar.

Primero hay control positivo del modelo con la frase sintética; después decir **«mi bicicleta azul tiene cuatro ruedas»** cuando lo pida la ventana: valida el camino del micrófono real. La frase humana no comparte palabras con la sintética. Ambos requieren recall≥0,5 y el control humano requiere señal de micrófono no nula (RMS≥0,0001); un STT vacío por avería no puede contar como cancelación de eco. Desde «SILENCIO» no hablar durante la prueba. El robot reproduce una frase española sintética conocida a través de `tts.begin`/PCM/`tts.end`, con el micrófono abierto. Repetir después el control humano o una prueba de voz humana sobre la voz del robot como ensayo separado, fuera de los cinco minutos, si se quiere comprobar barge-in.

**Límite explícito del protocolo:** cada `mic.open` dura como máximo 30 s. La herramienta usa ventanas de 29 s y renueva solo cuando ha terminado la voz y su cola. Acumula **al menos 300 s de PCM recibido**, de modo que la duración de pared será algo mayor. Informa tiempo capturado, tiempo de voz enviado y hueco máximo entre ventanas, incluyendo el tiempo sin captura en las renovaciones. El motor nil evita perder la convergencia entre sesiones. No se presenta esto como un micrófono abierto sin un solo hueco durante 300 s: `continuous_open` siempre es falso. Si se exige esa lectura literal del criterio, este ensayo aporta evidencia segmentada pero el criterio sigue pendiente; no se extiende el máximo de v1 a escondidas.

STT trabaja concurrentemente con captura. Máximo dos ventanas pendientes en RAM; si no da abasto se aborta, no se descarta audio. Se inspeccionan secuencias y discontinuidades >10 ms sobre los pasos esperados de 20 ms (pequeños cambios de `clock.set` no cuentan como pérdida). Falta de PCM, ventana <27 s, error STT, cancelación, underrun o pérdida del enlace invalidan el ensayo. La app y el transporte pueden seguir conservando datos en sus buffers de RAM; no se promete borrado físico seguro de memoria.

Por ventana solo salen números: palabras reconocidas, coincidencias ordenadas con lo enviado, WER, recall, RMS y pico del micrófono, y RMS/pico durante el intervalo de envío/planned playout, incluida la cola. Ese intervalo es aproximado mientras `started_at` siga pendiente; **no es ERLE** ni una calibración dB SPL. La transcripción solo aparece en la ventana, en RAM, para poder atribuir el eco; no se imprime ni guarda. Dos palabras coincidentes levantan candidato, pero incluso una palabra del robot confirmada al revisar basta para fallar: el umbral automático no reemplaza el criterio. Una transcripción ajena o alucinada requiere revisión; nunca contar silencio del STT con falta de captura como éxito.

**Plan B:** voz propia reconocida en el ensayo válido → criterio fallido, recomendar XVF3800 + altavoz (C1/C2). No se compra nada automáticamente. Sin eco observado y con controles positivos/cobertura válidos, registrar el resultado segmentado y sus huecos; no declarar H1 superado ocultándolos. Repetir montado: la geometría y reflexiones sobre la mesa no representan la cabeza.

## 4 · Dos horas enchufado

```sh
python -m head_bridge.h1 --no-window --output /tmp/h1-health-eyes.jsonl health --seconds 7200 --audio-load
# En otro proceso, para el 6s, sin carga de audio:
python -m head_bridge.h1 --role mouth --no-window --output /tmp/h1-health-mouth.jsonl health --seconds 7200
```

`eyes`: pantalla, detección de caras, faces→gaze y ciclos de voz sintética + micrófono (sin guardar PCM ni ejecutar STT). `mouth`: pantalla y heartbeat. Sin `--audio-load` el banco es solo cámara/pantalla: anotar esa carga menor, no extrapolarla al uso de voz. Registrar brillo, volumen, cargador, funda, temperatura ambiente y posición/ventilación, sin datos personales. El registro minuto a minuto guarda batería, estado de carga, thermal y fps; se inspecciona **cada heartbeat**, para que un `serious` breve no se pierda entre minutos.

El tiempo empieza después de activar la carga. Parada ante `serious`/`critical` o pérdida de enlace/carga de audio; una ejecución interrumpida no aprueba. `pass_observed` exige ≥7200 s, heartbeats sin huecos >3 s, reloj sincronizado, batería conocida y cargando/full, sin serious ni interrupciones. El final también se contrasta con el último heartbeat. Comprobar al terminar que la app sigue en primer plano y que no hubo cierres observados.

Una pérdida de heartbeat señala **interrupción, causa no demostrada**, no un crash probado. Anotar si se vio salir/cerrar la app; revisar en vivo diagnósticos del iMac si hace falta distinguir crash de caída de Wi-Fi, sin exportar identificadores ni logs personales. No reiniciar el contador automáticamente ni sumar dos sesiones separadas como si fueran dos horas continuas. No se implementa en esta pieza la escalera térmica propuesta en el diseño: su tabla es una recomendación, no evidencia de que se haya activado. El criterio H1 falla al alcanzar serious aunque la app pudiera reducir carga.

## 5 · Reconexión

```sh
python -m head_bridge.h1 --output /tmp/h1-reconnect.jsonl reconnect --seconds 120
```

Esperar a la ventana preparada y al heartbeat inicial. Pulsar **C** inmediatamente antes del corte físico; **R** al restaurar la red. Cortar/restaurar en el punto de acceso manteniendo la app en primer plano: hacerlo desde Control Center suspende la app y mezcla dos causas. El bridge observa la pérdida y reconecta con el backoff normal 0,5/1/2/5 s, redescubriendo el servicio en cada intento. Se fecha `hello` al recibirlo (antes del intercambio inicial del reloj) y el primer heartbeat de la conexión nueva, no después de `connect()`.

C y R son marcas manuales, no sensores del estado Wi-Fi. Filmar la acción y el marcador para corregir su diferencia con el corte/restauración efectivos, o aportar tiempos efectivos con incertidumbre. El JSON informa corte-marcado→hello, corte-marcado→heartbeat y ambos desde restauración-marcada. **La aceptación se decide desde el corte efectivo**, no desde la detección de timeout ni desde que vuelve la red. Incluir la duración del corte: si tarda más de 5 s en volver, la prueba literal de <5 s no puede aprobar, aunque la recuperación tras volver sea rápida. Probar cortes breves y repetir al menos 10 veces; registrar el peor caso y los fallos sin descartarlos. Exigir hello y primer heartbeat <5 s, incluyendo incertidumbre. Si el backoff normal no lo consigue, registrar fallo, no modificar los timeouts de v1 para mejorar el número.

## Registro y cierre

Conservar solo CSV de números y JSONL de métricas revisados; el usuario revisa el material externo y traslada números sin entregarlo al bridge. Completar la tabla con valor, n, método/definición, incertidumbre, fecha real, hardware, montaje y configuración de la app. Cada resultado de mesa lleva **[MESA]**, especialmente eco, temperatura y latencia acústica; ninguno valida el montaje final. H1 solo se declara superado con los cinco criterios sustentados. La corrección de los ~450 ms y la decisión de plan B requieren evidencia física; no son tareas que pytest pueda resolver.
