# Microduck: agente local de juego sonoro

Proyecto personal de robótica. Objetivo: crear un compañero pequeño que habla en español, hace sonidos y música, se desplaza y responde a una señal sencilla. La persona que juega no tiene que hablar, elegir entre varios comandos ni usar una pantalla. Lo primero es que pueda provocar otra respuesta porque quiere oírla, a su ritmo.

**Estado:** diseño inicial; no hay código todavía. El prototipo debe poder probarse en un MacBook Pro M1 Pro sin tener el Microduck. Este documento se puede subir a Git sin añadir datos personales, rutas privadas ni datos del hogar.

## Decisiones de partida

- **Conservar la marcha de fábrica.** No entrenar locomoción, sustituir el controlador ni mandar posiciones articulares. Añadir percepción, navegación e interacción sobre el software del fabricante.
- **Local primero.** Sin API de ChatGPT, cuenta de ChatGPT, servicios externos ni conexión a internet para el juego básico. Descargar dependencias o pesos es una operación de preparación, no una dependencia durante el juego.
- **Un estímulo, una respuesta inmediata.** Empezar con un sonido o una frase preparada. Generar voz y conversación después, sin hacer esperar al jugador en silencio.
- **El agente propone; el controlador valida.** El modelo no toca motores, no llama a la red directamente y no tiene acceso libre a archivos, credenciales, automatizaciones de Casa ni comandos del sistema.
- **Robótica y conversación evolucionan por separado.** El audio no depende de la navegación. La marcha y la parada no dependen del modelo, de Siri ni de la red.
- **No hace falta entrenar un modelo desde cero.** La adaptación inicial es ajustar preferencias y tiempos a partir de señales explícitas. Solo evaluar entrenamiento si una limitación concreta lo justifica.

## Arquitectura

```text
Señal accesible / tecla de prueba / Atajo de Apple
                        │
                        ▼
             Controlador de la sesión
              ├── respuesta inmediata ──→ audio local
              ├── preferencias ──────────→ SQLite local
              ├── diálogo opcional ───────→ LLM local + TTS
              └── acción validada ────────→ adaptador del robot
                                              ├── simulado (primero)
                                              └── Microduck (más adelante)

Opcional: ROS 2 para navegación/telemetría · búsqueda web bajo petición
```

| Capa | Dónde | Responsabilidad |
| --- | --- | --- |
| Juego, memoria y voz | MacBook en desarrollo; mini-PC Linux con Ethernet si se deja funcionando en casa | Estado de sesión, sonidos, frases, preferencias y acceso a funciones permitidas. |
| Control del movimiento | Microduck | Marcha y equilibrio del fabricante; validar las órdenes que recibe. Parada local independiente del asistente. |
| Navegación | Nodo local o de la red doméstica, más adelante | Localización, mapa, rutas, zonas prohibidas y estado. No delegar la reacción inmediata ante un problema a un LLM remoto. |
| Interfaz opcional | iPad, Atajos o Casa | Activar acciones concretas sin convertirse en requisito para jugar. |

Un mini-PC con **16 GB** es un punto de partida para un modelo pequeño; **32 GB** da margen para voz, modelos mayores y ROS 2. Son referencias, no requisitos ni garantías de latencia. No comprar hardware hasta medir el prototipo en el Mac. Un Mac mini es otra opción si pesa más macOS que ROS 2. Un servidor propio en la nube puede ejecutar el mismo modelo sin pagar una API de LLM, pero habría coste de servidor, dependencia de internet y datos fuera de casa. El Microduck tiene **1 GB de RAM** según su ficha: reservarlo para su control, sensores y audio, no para el modelo conversacional.

## Fases y criterios de aceptación

### 0 · Juego de sonido en el Mac (primer PR)

- Repo nuevo en **Python 3.11+**, con `uv`, `pyproject.toml`, `uv.lock` y tests con `pytest`. No usar Docker, ROS 2, cuentas ni servicios de IA en esta fase.
- Una tecla de la interfaz de prueba activa un sonido; un archivo WAV sintético y tres respuestas de ejemplo bastan. El audio de prueba debe poder generarse sin descargar grabaciones. En macOS se puede usar `afplay` detrás de un adaptador; los tests no necesitan altavoz.
- Solo una reproducción activa. Pensar explícitamente qué ocurre si la señal se repite: agrupar las pulsaciones accidentales sin perder la posibilidad de pedir otra respuesta cuando termine. Sin cola infinita.
- Incluir **parar audio** y **salir**. Parar cancela el audio y cualquier respuesta pendiente; un resultado que llegue tarde no se reproduce.
- Registrar con reloj monotónico la latencia entre señal e inicio **solicitado** al reproductor. No llamarla latencia por el altavoz: medir el inicio audible por separado cuando haga falta. Como objetivo de prototipo, buscar que el sonido inmediato comience en menos de 300 ms en el Mac y documentar cómo se midió.
- Aceptación: se puede iniciar el juego en el Mac sin Microduck ni internet; una señal produce sonido; se puede repetir, cancelar y salir; los tests validan repetición, cancelación y fallo del reproductor. No implementar nada de las fases siguientes.

### 1 · Voz en español y preferencias locales

- Separar banco de sonidos, síntesis de voz (TTS) y generación de texto. Probar primero frases fijas. Evaluar después un modelo pequeño con Ollama o llama.cpp y voz local con Piper u otra opción que suene bien en español. Empezar por 3–4B cuantizado como hipótesis, no como requisito; comparar latencia y calidad antes de subir de tamaño.
- No activar micrófono por defecto. Si se añade entrada de voz, activarla de forma explícita y probar STT local (por ejemplo, whisper.cpp). La voz del robot debe seguir disponible sin reconocimiento de voz.
- Guardar solo datos mínimos: sonidos repetidos por petición explícita, pausas, volumen y preferencias editables. No interpretar silencio como rechazo. Incluir borrado y reinicio fáciles; no guardar conversaciones completas, audio, vídeo ni transcripciones por defecto. Preferencias explicables, sin entrenamiento obligado.
- Aceptación: responde en español mediante el altavoz del Mac, funciona sin internet, la preferencia sobrevive al reinicio y se puede borrar. Medir por separado primer sonido y primera frase audible. Si el LLM se cae, mantener el banco de sonidos y las frases preparadas.

### 2 · Adaptar Microduck sin cambiar su marcha

- Verificar en la **unidad comercial** y en su firmware: acceso de desarrollo, API de control, reproducción de audio propio, lectura del sensor ToF y opciones de privacidad. Que tenga altavoz y software abierto no garantiza que la vía de audio personalizada esté lista de fábrica.
- Probar primero **sentado o quieto**, a volumen moderado: un sonido, una frase y parar. Probar el modo theremin documentado por Pollen si el gesto de acercar la mano resulta cómodo y apetece usarlo. No exigir una señal concreta.
- Usar las interfaces documentadas del fabricante (por ejemplo, la API local de `robotd` donde proceda); encapsularlas en un adaptador. No publicar la API local directamente en internet. Si hace falta un servicio remoto en la LAN, limitar acciones y autenticarlo.
- Aceptación: el pato responde al activador sin hablarle, la pérdida de conexión no provoca movimiento ni reanuda órdenes antiguas, y el juego sonoro básico sigue disponible cuando el asistente no responde. Mantener el altavoz externo como alternativa durante la integración.

### 3 · Navegación de una ruta en casa

- Primer recorrido: **pasillo → rincón de juego**, en llano, a baja velocidad y bajo supervisión. Usar una señal de destino conocida (por ejemplo, una marca fija) antes de abordar un mapa de toda la casa. No empezar por reconocimiento facial ni por seguir a alguien entre habitaciones.
- El seguimiento de personas que documenta Pollen es **seguimiento visual**, no identificación individual ni búsqueda por la casa. Si hace falta saber adónde ir, preferir una señal voluntaria o un punto acordado. Cualquier uso de cámara o identificación requiere acuerdo previo; no guardar ni enviar imágenes por defecto.
- Para un segundo recorrido, valorar **ROS 2/Nav2** con un puente propio entre sus nodos y la interfaz de Microduck. No se ha verificado ROS 2 nativo en el pato. Revisar odometría, sensores y compatibilidad real antes de depender de Nav2.
- Aceptación: llega al punto acordado y se detiene a distancia; si pierde la orientación, hay un obstáculo, la orden caduca o se cae la conexión, **se para en vez de insistir**. Al principio, no habilitar escaleras, zonas estrechas ni movimiento autónomo sin supervisión.

### 4 · Extras opcionales, uno cada vez

- **Atajos / Casa de Apple.** Primero un atajo local «Que cante el pato». Si interesa verlo en Casa, exponer acciones limitadas mediante Home Assistant + HomeKit Bridge. No asumir soporte nativo HomeKit o Matter. Nunca hacer de Casa la parada de emergencia.
- **Búsqueda web.** Función explícita, desactivada por defecto. Enviar solo la consulta necesaria, no audio, nombres, preferencias o contexto privado. Los resultados son datos no confiables y no pueden ordenar acciones del robot.
- **Edge.** Comparar la misma interacción en el mini-PC y en un nodo remoto, con latencia y cortes simulados. Medir tiempo hasta primer audio, tiempo hasta la frase, fallos y qué conserva el modo local. Sin credenciales, datos ni infraestructura de trabajo.
- **Entrenamiento selectivo.** Evaluar un detector pequeño solo si existe una señal concreta que las reglas o un modelo existente no reconozcan con suficiente fiabilidad. No es requisito para voz, memoria, navegación ni para la primera versión.
- **Simulación.** MuJoCo en CPU permite probar una política ya entrenada en Apple Silicon. El entrenamiento masivo documentado por Pollen usa CUDA; Isaac Lab + Newton ofrece otro camino sim-to-real con ONNX. Ninguno es necesario para el MVP ni para reutilizar la marcha de fábrica.

## Contexto y decisiones aplazadas

- **Hardware elegido: Microduck de Pollen Robotics.** Combina un personaje móvil pequeño, sensores, altavoz y una plataforma abierta. El aviso de preventa que motivó este plan situaba los pedidos nuevos después de abril de 2027; no es una fecha de envío confirmada. Por eso las fases 0 y 1 no dependen de comprarlo. PuppyPi Pro (cuadrúpedo con ROS 2), MentorPi M1 (rover de navegación) y Bittle X V2 (mascota programable) son referencias, no objetivos de compatibilidad.
- **ChatGPT Plus y Dot no son el backend.** Una API comercial sería otra integración y otro coste. No se presupone una API pública para conectar a un Dot personal ni transferir su memoria. Este proyecto usa memoria propia y prioriza un modelo local. Si se evalúa un proveedor más adelante, hacerlo mediante un adaptador optativo y con los mismos límites de privacidad.
- **No sustituir el comunicador existente.** El juego y la comunicación asistida son proyectos distintos. Si más adelante se prueba un cliente para iPad, que sea un activador opcional y no un paso obligatorio para usar el robot.
- **Evitar compras por anticipado.** Probar primero el sonido y la primera frase en el Mac; usar la latencia observada para elegir el equipo permanente. Un PC con GPU NVIDIA solo tendría sentido como compra separada si se quiere entrenar locomoción u otros modelos con CUDA.

## Estructura inicial sugerida

```text
README.md
pyproject.toml
uv.lock
src/duck_agent/
  __main__.py
  session.py
  audio.py
  robot.py
tests/
  test_session.py
.gitignore
```

`session.py` no debe depender del hardware. `audio.py` y `robot.py` definen interfaces pequeñas con implementaciones falsas para tests. Evitar crear carpetas de ROS, entrenamiento o despliegue hasta que una fase las necesite. Ignorar bases de datos locales, registros, archivos multimedia reales, pesos de modelos y secretos en Git. Usar únicamente datos sintéticos en fixtures y demostraciones.

## Primer encargo para Codex

Copia esto en una sesión abierta en el repo nuevo:

> Lee README.md y cualquier AGENTS.md aplicable. Implementa únicamente la fase 0: prototipo local de juego sonoro para macOS en Apple Silicon. Inspecciona el repo primero y conserva los cambios existentes. Usa Python y uv; construye una CLI que permita activar un sonido, repetirlo y pararlo. Separa la lógica de sesión del reproductor y del adaptador simulado, usa datos sintéticos y añade tests sin hardware para reproducción, repetición, cancelación y error. Asegúrate de que un audio pendiente no vuelva a sonar tras cancelar. No uses internet en tiempo de ejecución, micrófono, cámara, LLM, ROS 2, HomeKit ni un robot real. No leas otros repos, no compres hardware y no hagas commit o push automáticamente. Ejecuta los tests y deja en el README los comandos verificados para probarlo en el Mac, cómo mide la latencia y qué quedó sin verificar. Si no tienes altavoz, separa el resultado automatizado de la comprobación audible que haré yo.

## Referencias

- [Microduck: especificaciones y ficha oficial](https://store.pollen-robotics.com/products/microduck)
- [Código de Microduck y arquitectura](https://github.com/pollen-robotics/microduck)
- [Comandos del fabricante: audio, theremin y seguimiento](https://github.com/pollen-robotics/microduck/blob/main/docs/robot/cheatsheet.md)
- [Pollen: simulación y entrenamiento de marcha en MuJoCo](https://github.com/pollen-robotics/microduck_rl)
- [NVIDIA y Hugging Face: Microduck en Isaac Lab + Newton](https://huggingface.co/blog/nvidia/microduck-isaac-lab-sim-to-real)
- [Nav2: mapas y localización](https://docs.nav2.org/rolling/configuration_and_development/first_time_robot_setup_guide/sensors/mapping_localization/)
- [llama.cpp: inferencia local](https://github.com/ggml-org/llama.cpp)
- [Home Assistant: voz local](https://www.home-assistant.io/voice_control/voice_remote_local_assistant/) y [HomeKit Bridge](https://www.home-assistant.io/integrations/homekit/)
