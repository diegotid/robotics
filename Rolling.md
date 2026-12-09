# Pato con ruedas

Robot doméstico pequeño y programable para jugar con música, sonidos y frases en español. La primera prueba no necesita robot: basta con que una persona pueda provocar un sonido en el Mac sin hablar, leer un menú ni acertar un gesto complejo.

**Estado:** propuesta de arranque. No hay hardware elegido, comprado ni validado. Este proyecto no depende del Microduck y no intenta imitar su marcha.

## Qué queremos probar

- Una acción cómoda y repetible provoca un sonido inmediato. Repetirla vuelve a hacer sonar el pato, sin tener que esperar a que termine una conversación.
- El sonido, la música y las frases cortas son el juego. La voz generada, la memoria y el movimiento pueden enriquecerlo, pero no son requisitos para empezar.
- El volumen y la parada están siempre a mano. Silencio o falta de respuesta no significan rechazo: solo cuentan las señales explícitas. No grabamos audio, vídeo ni datos personales por defecto.
- Se puede cambiar el modo de activación sin reescribir el juego: tecla para desarrollar, pulsador o sensor de distancia después, según qué resulte más cómodo en una prueba real.

## Primer hito: un sonido en el Mac

Usar Python 3.11+, `uv` y `pytest`. La consola basta: **Espacio** reproduce un sonido, **Esc** lo detiene y **Q** sale. En macOS, usar `afplay` como primer adaptador de audio y un WAV corto de prueba generado en local. La entrada no debe requerir Intro. No usar micrófono, cámara, LLM, cuenta, ROS 2 ni red durante la ejecución; instalar las herramientas o dependencias iniciales sí puede requerir conexión.

| Comportamiento | Criterio de aceptación |
| --- | --- |
| Activación | Una pulsación reproduce el sonido una vez. Mantener pulsada la tecla no debe acumular reproducciones; documentar cómo se limita la repetición del teclado. |
| Nueva pulsación durante un sonido | Reinicia el sonido, sin solapar ni encolar audio viejo. |
| Parada y salida | Esc corta el sonido y descarta lo pendiente. Q y Ctrl+C paran la reproducción y restauran el terminal. Otra pulsación tras Esc vuelve a funcionar. |
| Latencia | Objetivo: menos de 300 ms hasta oír el sonido en el Mac. Registrar por separado el tiempo hasta solicitar la reproducción: no equivale a medir cuándo se oye. |
| Validación | Pruebas automáticas con audio simulado y comprobación manual audible en macOS. No dar por verificado lo que solo cubran las pruebas simuladas. |

Primera sesión de juego: ofrecer dos sonidos en momentos distintos y observar si apetece repetir, sin pedir que elija entre opciones en pantalla. El resultado importante es si la activación resulta cómoda y el sonido invita a jugar, no cuántas funciones se han añadido.

## Arquitectura: el juego no depende del chasis

```text
Entrada (tecla → pulsador o distancia) → sesión de juego → salida de audio
                                       └→ voz y preferencias locales (opcional)

Control de movimiento → velocidad limitada, parada y watchdog en el robot
```

- **Núcleo:** procesa activación, parada y salida. No sabe si habla con el Mac, un altavoz o un robot. Los adaptadores físicos se añaden después.
- **Ordenador anfitrión:** Mac para el prototipo. Si compensa tenerlo siempre disponible, mini-PC doméstico en la red local para voz, memoria y navegación. Preferencias explícitas y editables; no guardar conversaciones completas por defecto.
- **A bordo:** control de ruedas y parada independiente del anfitrión. Si no llegan comandos válidos a tiempo, parar y no reanudar automáticamente. El agente de voz no manda potencia de motor ni anula la parada. Mantener los sonidos básicos utilizables sin nube.

## Hardware propuesto, todavía sin elegir modelos

| Bloque | Qué buscar |
| --- | --- |
| Base | Dos ruedas motrices y un apoyo pasivo, centro de gravedad bajo y ruedas protegidas. Encoders si luego queremos controlar trayectorias. |
| Control | Microcontrolador con controlador de motores compatible. Antes de pedir: revisar tensión, corriente de bloqueo, lógica de control y conectores en las fichas. |
| Alimentación | Batería y cargador compatibles, interruptor físico accesible y protección adecuada. Fijar batería y cables para que no se desplacen ni rocen las ruedas. |
| Entrada y audio | Altavoz y activación accesible. Probar primero un pulsador o un sensor de distancia para un juego tipo theremín; no hace falta comprar ambos. |
| Protección y aspecto | Caja de ABS atornillada al chasis, parachoques blando y cubierta ligera y desmontable. La espuma EVA sirve para probar la silueta. Si interesa una forma a medida, encargar una impresión en PETG; no comprar impresora para el prototipo. |

Antes de comprar, preparar `docs/bom.md` con referencias, cantidades, fichas, compatibilidades, precio total puesto en España y alternativas. No comprar ni dar por validado lo que todavía dependa de la prueba de juego o de una medida física.

## Hoja de ruta

1. **Fase 0 · Juego en el Mac.** Un sonido y una parada. Después de la prueba, decidir si añadir una frase grabada, cambiar la activación o ajustar el sonido.
2. **Fase 1 · Pato de sobremesa.** Pasar el juego a un pulsador o sensor real y probar altavoz, volumen y carcasa sin motores. Añadir voz local en español y preferencias solo si suman al juego. La respuesta sonora inmediata no espera al modelo de voz o lenguaje.
3. **Fase 2 · Primer movimiento.** Montar la base y verificar el corte físico, el límite de velocidad y la parada al perder comunicación. Probar primero con ruedas levantadas, luego a baja velocidad, con supervisión y en una zona despejada, sin escaleras. Empezar con mando manual; mantener el juego disponible con el robot parado.
4. **Fase 3 · Una ruta en casa.** Ir a un punto acordado y parar si se pierde o queda bloqueado. Empezar con odometría y referencias sencillas; evaluar ROS 2/Nav2 cuando una ruta real lo justifique. La cámara, la búsqueda de personas y la automatización de la casa quedan fuera del prototipo.
5. **Más adelante · IA si resuelve algo concreto.** No entrenar locomoción para un chasis a ruedas. Considerar un modelo pequeño solo si queda un problema medible, como reconocer una señal accesible que un sensor sencillo no capta con fiabilidad. Sin datos identificables en Git.

## Estructura inicial sugerida

```text
README.md
pyproject.toml
src/pato_ruedas/
  __main__.py
  game.py
  audio.py
tests/
```

No crear todavía paquetes para sensores, navegación o voz. Documentar el comando real de arranque y el de pruebas cuando exista el código. Mantener fuera del repositorio credenciales, grabaciones, fotos y configuraciones personales.

## Primer encargo para Codex

> Lee este README e implementa solo la fase 0 en este repositorio. Usa Python 3.11+, uv y pytest. Crea una CLI local para macOS: Espacio reproduce o reinicia un WAV corto, Esc lo para sin dejar audio pendiente y Q sale. Genera el WAV sin descargas y separa el núcleo de juego del adaptador de audio. Haz que Ctrl+C limpie también el reproductor y el terminal. Añade pruebas con audio simulado para activación, repetición, parada, reanudación tras parada y salida. Documenta cómo arrancar, probar y comprobar a oído el resultado. Ejecuta las pruebas disponibles y distingue lo verificado de lo que necesita una prueba manual. No añadas hardware, ROS 2, IA, cámara, micrófono ni servicios en red. No compres nada, no toques otros repositorios y no hagas commit ni push. Al terminar, dame el comando exacto para probarlo yo en el Mac.
