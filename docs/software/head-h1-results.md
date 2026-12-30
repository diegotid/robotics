# H1 · Resultados de la pieza 7

> **Evidence — 24 dic 2026.** Resultados de banco conservados; no validan la integración física de Turtle Duo. Véase [la dirección vigente](../../README.md).

## TL;DR

H1 tools and earlier phone-bench observations exist; the physical H1 acceptance measurements and mounted Turtle Duo audiovisual qualification remain pending. A accepted in the isolated E1 motion-contract lab does not pass H1 or any physical gate.

**Current traceability — reviewed 30 December 2026:** [Phase 3 / parked AV](../platform/turtle-duo-roadmap.md#phase-3--lean-pi-runtime-and-parked-accessible-av-e2-e3-early-e7), [E3/E4/E7 method and current targets](turtle-duo-inference-experiments.md#4-e3e4e7-av-camera-and-placement), [architecture §7](turtle-duo-distributed-architecture.md#7-accessible-audiovisual-behavior-and-charging) and [S13](../platform/turtle-duo-safety.md#verification-matrix) govern current integration. Links to the historical phase plan below identify the source of the original H1 method/thresholds, not an active purchase or implementation gate. No fallback purchase or charging/physical activity is released by this record.

## Original H1 record — 20 December 2026, retained in Spanish

The original procedure, measurements, pending rows and limitations below are preserved. “Current”, “next” and environment/device statements refer to that record's date; obtain an authorized current setup before another run. This documentation review runs no new tests and changes no threshold or result.

Estado al **20 de diciembre de 2026**: herramientas preparadas y comprobadas en el Mac; **H1 no se da por superado**. **Plan B sin decidir**: no hay todavía un ensayo de eco válido sobre el robot que justifique comprar XVF3800 + altavoz. No se ha corregido `started_at` ni reducido el búfer sin medir el inicio acústico.

Procedimiento y comandos: [head-h1-measurement.md](head-h1-measurement.md). Fuente de los umbrales: [phases.md](../platform/historical/phases.md#h1--the-eye-that-listens-iphone-7-bench). La premisa de trabajo es que las piezas 1–6 están hechas y probadas en `eyes` y `mouth`, según el autor; no se vuelven a certificar aquí.

## Tabla de aceptación

**[MESA]** identifica resultados de banco, que deben repetirse montados. Aquí marca el montaje previsto del próximo ensayo, no una medida realizada. «Pendiente» significa que no existe un número físico medido en esta pieza; un simulador o una estimación no rellenan ese hueco.

| Criterio | Valor físico medido en pieza 7 | Método preparado | Fecha de medida | Hardware del ensayo previsto | Resultado |
| --- | --- | --- | --- | --- | --- |
| Pupila sigue cara <150 ms p95 | **Pendiente [MESA]**; n, p95 e incertidumbre por completar | `gaze`; cara real que aparece/se mueve y pupila en vídeo de 240 fps, ≥50 ensayos de cada tipo; rango próximo para p95 | Pendiente | iPhone 7 eyes + MacBook Pro M1 Pro + cámara externa 240 fps | Pendiente |
| Sonido local <300 ms tras evento | **Pendiente [MESA]** en cold, warm y `engineIdleStopMs: nil`; no excluir el primer sonido | `sound`; evento en reloj común, grabación externa con audio; cota superior desde tecla visible o referencia óptica calibrada; ≥30 por condición | Pendiente | iPhone 7 eyes + MacBook Pro + grabador externo; 6s mudo | Pendiente |
| STT no transcribe voz propia durante 5 min | **Pendiente [MESA]**; coincidencias, nivel, cobertura y huecos por completar | `echo`; voz sintética conocida, micrófono real, STT local whisper.cpp, controles positivos y métricas en RAM; renovaciones de 29 s explícitas | Pendiente | iPhone 7 eyes, MacBook Pro M1 Pro; whisper.cpp base multilingüe; 6s mudo | Pendiente; ensayo segmentado no demuestra apertura literalmente ininterrumpida |
| 2 h enchufado sin serious/critical ni cierres | **Pendiente [MESA]**; duración, máximo thermal, huecos, caídas y carga por completar | `health --seconds 7200 --audio-load` en eyes; heartbeat cada segundo inspeccionado y fila cada minuto; confirmar app viva al final | Pendiente | iPhone 7 eyes; 6s mouth en proceso separado sin audio; cargadores/configuración por anotar | Pendiente |
| Reconexión <5 s desde corte Wi-Fi | **Pendiente [MESA]**; corte→hello y corte→primer heartbeat, duración del corte e incertidumbre por completar | `reconnect`; C/R con corrección respecto al corte real, observador de hello antes del sync, backoff normal, ≥10 cortes | Pendiente | iPhone 7 eyes + MacBook Pro + punto de acceso; repetir mouth aparte | Pendiente |
| Pendiente de pieza 6: desfase `started_at`→sonido real | **Pendiente [MESA]**; no es una sexta puerta de H1, sí una decisión pendiente de esta pieza | `timing`, 16/24/48 kHz, 5 y 15 s, cold/warm/nil; inicio/final externos frente a timestamps y probes de HeadAudio | Pendiente | iPhone 7 eyes + MacBook Pro + grabador externo con referencia común calibrada | **Decisión pendiente de medida** |

## Medido o verificado automáticamente en esta sesión

Estos resultados verifican las herramientas, **no** los cinco criterios físicos.

| Comprobación | Valor observado | Método | Fecha | Hardware/entorno | Límite |
| --- | --- | --- | --- | --- | --- |
| Suite Python del bridge | **365 passed, 1 skipped**, 94,18 s | `pytest -q`, simulador en loopback, aritmética de p95, signos de gaze, privacidad del adaptador, puertas térmicas, hello/heartbeat de reconexión | 2026-12-20 | MacBook Pro, Python 3.12.16; sin iPhones | Omisión heredada del corpus; sin certificación acústica/térmica |
| Lógica Swift HeadAudio | **118 tests**, 0 fallos | `swift test --package-path apps/head/HeadAudio` | 2026-12-20 | MacBook Pro; sin AVFoundation real | No certifica el hardware ni la nueva variante instalada |
| Marcador Tk | Se creó la ventana, se ejecutó dibujo y se cerró sin error | Smoke nativo Tk 9.1 | 2026-12-20 | MacBook Pro | No mide cuándo emite fotones ni el refresco real |
| TTS→STT local sintético | **6,32 s** sintetizados; **0,943 s** de petición STT; 15 palabras de referencia, 19 transcritas, 12 coincidentes; recall **0,80**, WER **0,467** | eSpeak NG stdout → PCM/WAV en RAM → whisper-server HTTP loopback; sin guardar audio ni transcripción | 2026-12-20 | MacBook Pro M1 Pro; eSpeak NG 1.52.0, whisper.cpp 1.9.6, modelo base multilingüe | Verifica conectividad y control positivo; no prueba AEC, micrófono del teléfono ni calidad suficiente de STT humano |
| Compilación app, variante Debug nil | Build **arm64 de simulador completado** (exit 0), target 15.6 | `xcodebuild … ARCHS=arm64 ONLY_ACTIVE_ARCH=YES CODE_SIGNING_ALLOWED=NO build` | 2026-12-20 | MacBook Pro, SDK iphonesimulator27.3 | **Pendiente gate Xcode 26.3/iMac e instalación real.** El intento genérico arm64+x86_64 falló en FaceStore para x86_64; no se ha cambiado esa parte |

Después de separar el vocabulario de los dos controles positivos y exigir señal humana no nula, se repitieron las tres pruebas afectadas: **3 passed** en **38,05 s** (ciclo completo de una ventana de eco en simulador, rechazo de STT vacío y comparación de texto).

La instalación del banco actualizó dependencias Homebrew, incluido Python. Se actualizó el venv existente para evitar mezclar binario y biblioteca estándar de versiones distintas. Dependencias de banco y modelo temporal fuera de Git; sin grabaciones generadas.

## Evidencia anterior, no medida nueva de H1

Según [HeadAudio/README](../../apps/head/HeadAudio/README.md#measurement-points-for-piece-7), en el iPhone 7 el **20-12-2026** se midió en timestamps de software `ended_at - started_at` de **5,44–5,51 s** para tonos enviados de 5 s a 16/24/48 kHz, y **15,47 s** para uno de 15 s, sin underruns. Eso mide un exceso de **440–510 ms** en el intervalo reportado, **no** el retraso real de inicio del altavoz. La hipótesis de ~450 ms de desfase de inicio y la de búfer extra siguen por discriminar mediante grabación externa. Geometría exacta de ese banco no registrada: no extrapolar al montaje.

La pieza 6 también documenta min/media/max de captura→entrega de micrófono de **27,5/79,3/132,2 ms**, y error de reloj **6,6 ms** ([HeadApp/README](../../apps/head/HeadApp/README.md)). Son datos previos, no latencia de pupila ni latencia de salida acústica, y no aprueban H1.

## Supuestos y decisiones que faltan

- Teléfonos: modelos y roles según el autor; iOS **15.8.8** según inventario local, target **15.6**. Registrar la versión real y build utilizado en cada fila cuando se ensaye.
- FOV de gaze **57° × 44°**, transformación sin extrínsecos montados: supuesto del diseño. La prueba exige validar signos y ver el estímulo real.
- El tiempo del destello en el JSON es el de la llamada de dibujo. Su presentación física y la sincronía A/V externa no están calibradas. No atribuirles un error inventado de un frame.
- Una pérdida de heartbeat es una interrupción observada, no prueba de crash. Hace falta registrar observación/diagnóstico para atribuirla.
- `warm-nil` requiere lanzar la build Debug con `--h1-keep-audio-warm`; la etiqueta del bridge no configura el teléfono. Pendiente compilar con Xcode 26.3 y validar en el 7.
- v1 limita sesiones de micrófono a 30 s. La herramienta mide ≥300 s de captura con renovaciones silenciosas y declara sus huecos; el criterio continuo literal queda pendiente si esa evidencia segmentada no basta. No hay un cambio de protocolo implícito.
- No se autoriza plan B por el control sintético (que debe transcribir voz) ni por una alucinación no atribuida al robot. Sí corresponde recomendarlo si la voz propia se reconoce en la prueba válida. La compra necesita una decisión explícita del autor.

Para cerrar: aportar solo números de las pruebas físicas, rellenar las cinco filas con fechas/configuración/incertidumbre, decidir la corrección del desfase con los residuos de inicio y final, y actualizar aquí la conclusión H1/plan B. No hay commit ni push de esta pieza.
