# Gufo, Qwen4, Inkling y autocompletado en el Halo

[English](en/gufo-qwen4-inkling-deployment.md) |
[Estado del proyecto](estado-proyecto.md) |
[Halo Control](../workspaces/halo-control/README.md)

El 4 de diciembre de 2026 se integraron Qwen4, Inkling y el autocompletado
en el mismo servicio de usuario **llama-swap v271**. Tras ampliar el GTT y
reiniciar el Halo, Qwen4 e Inkling quedaron configurados para precargarse
juntos. Halogen pasó a carga manual desde Halo Control. Este despliegue
sustituye la configuración de arranque del [informe de noviembre](validacion-halogen-0.20.md).

## Perfiles activos del gateway

Los contextos incluyen entrada y salida. Cada límite se aplica a una sesión.

| Alias | Motor y formato | Contexto | Sesiones | Carga |
| --- | --- | ---: | ---: | --- |
| `gufo-qwen4` | Gufo 0.41.0, Qwen4-35B-A3B `UD-Q4_K_XL`, DFlash2 `Q4_K_M`, visión | 262.144 | 6 | Precarga GPU |
| `gufo-inkling` | Gufo 0.41.0, Inkling 2 Mini `UD-Q4_K_XL`, DFlash2 `Q4_K_M`, visión | 131.072 | 2 | Precarga GPU |
| `code-fim` | llama.cpp, Qwen2.5-Coder-0.5B Base `Q8_0` | 4.096 | 1 | CPU bajo demanda, cuatro hilos |
| `flash-halogen` | Halogen 0.20.0, Qwen3.8-Flash-Next W4B Quality | 131.072 | 8 | Manual desde Halo Control |

Halogen tiene 8.192 tokens máximos de salida por petición y un pool KV
compartido de 1.048.576 posiciones. El límite global del gateway es de
**9 peticiones**. Qwen4 e Inkling pueden coexistir. Al cargar Halogen desde
el panel se descargan ambos, y cargar cualquiera de los dos desde Halogen
descarga Halogen. El grupo CPU persistente mantiene `code-fim` durante
los intercambios GPU. Tras reiniciar llama-swap, vuelve a cargarse desde
`POST /infill` o mediante **Cargar code-fim**.

Los servidores Docker de Gufo exponen `/ready` y los de autocompletado
`/health` en loopback. Los clientes usan el origen ya configurado de
llama-swap y su alias correspondiente. En OpenCode, selecciona
`gufo-qwen4` o `gufo-inkling` en el proveedor del Halo. Para autocompletado,
el editor envía `model: "code-fim"`, `input_prefix` e `input_suffix` a
`POST /infill` en el mismo origen. Conviene comprobar que los límites
locales del proveedor del editor reflejen los del gateway.

Los dos Gufo aceptan imágenes como partes `image_url` en Chat Completions.
Gufo admite PNG, JPEG o WebP en una *data URL* o en una URL HTTPS pública.
Rechaza direcciones privadas y de loopback, así que los clientes de la red
local deben enviar la imagen codificada en base64.

## Artefactos y aislamiento

- **Gufo.** Imagen OCI `ghcr.io/gufo-org/toolboxes/gufo-runtime:0.41.0`,
  fijada a `sha256:d7dd91fb093320dd655deaf8bf8a6c58ae38e383aaf5272c774ccf6a6a0a15c3`
  desde el 9 de diciembre. Sustituye a 0.40.0
  (`sha256:5879bce86eafb25d8fcd2e60098461487b44084f5d31fd932ebf772038e7afec`).
  0.41.0 corrige la decodificación MTP en prompts de unos 125.000 tokens y
  los *rotary embeddings* desde la posición 131.072, y añade DFlash2 para Qwen4.
  El diagnóstico del 4 de diciembre dentro de Docker, con 0.40.0, detectó `gfx1151` con ROCm 10.1.0.
  Ambos contenedores montan pesos en solo lectura y usan KFD y el nodo de
  render AMD. La caché RAM de checkpoints se desactivó con
  `--cache-ram-bytes off`. El estado vivo de cada sesión sigue existiendo.
- **Qwen4.** Los dos GGUF de Unsloth
  [Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)
  se fijaron a la revisión `85a51187d937d87d799be9a10fa30732ee31432c`.
  Ambos pasaron SHA-256. Se carga el primer archivo y Gufo encuentra el
  segundo. Desde el 9 de diciembre se sirve con `--speculative dflash2` y el
  [borrador DFlash2](https://huggingface.co/gufo-org/Qwen4-35B-A3B-DFlash2-GGUF)
  `Qwen4-35B-A3B-DFlash2-Q4_K_M.gguf`, fijado a la revisión
  `66d7eb473e4a26ce6331e7cf78a2551b439e341a` con SHA-256
  `a03cca1d7211e663fd032689fe8c128c7d7e8cb47f19632747875fa75cee0cac`.
  Las respuestas son las del modelo; el borrador solo acelera. Según Gufo,
  el MTP integrado es un 15 % más rápido al resumir documentos de más de
  30.000 tokens, y basta con volver a `--speculative mtp` sin otro archivo.
  El proyector de visión `mmproj-BF16.gguf`
  de la misma revisión se añadió el 9 de diciembre con SHA-256
  `db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e`
  y se pasa con `--mmproj`. Sin él, Gufo sirve el modelo solo como texto. [Gufo para Qwen4](https://github.com/gufo-org/gufo/blob/v0.41.0/docs/models/qwen4-35b-a3b.md).
- **Inkling.** El catálogo de Gufo instaló y verificó los pesos, el
  [borrador DFlash2](https://huggingface.co/gufo-org/Inkling-2-Mini-DFlash2-GGUF)
  y el proyector de visión. Desde el 9 de diciembre el perfil pasa ese
  proyector con `--mmproj`. Los reintentos de descarga conservaron
  los bloques completados y la verificación final cubrió los archivos enteros.
- **code-fim.** [GGUF Base Q8_0](https://huggingface.co/ggml-org/Qwen2.5-Coder-0.5B-Q8_0-GGUF)
  con SHA-256 comprobado. Imagen oficial CPU de llama.cpp fijada a
  `sha256:274fd90110965ee3c3bf519894745d139eb537c2ea045225c86a9fec8601a21c`.
  El contenedor tiene un límite de cuatro CPU, monta el GGUF en solo lectura
  y arranca con cero capas GPU. No tiene dispositivos de GPU asignados.

Los pesos, configuraciones, copias, herramientas instaladas y registros
operativos del Halo se conservan en ubicaciones privadas. Los ejemplos
públicos del workspace siguen siendo plantillas.

## Halo Control y Halogen manual

En **Servicios IA → Catálogo de modelos**, el panel muestra la residencia
que devuelve llama-swap. Cada perfil tiene botones **Cargar** y **Descargar**.
Las acciones pasan por el trabajador de Halo Control, comprueban que el
gateway está libre y verifican inferencia Chat o FIM según el motor. Para
Gufo y `code-fim`, descargar libera el backend y conserva el alias para la
siguiente petición.

Halogen se mantiene fuera de la precarga. Su launcher exige un permiso
local de un solo uso, ligado al arranque del sistema y con 30 segundos de
vigencia. Halo Control lo emite tras descargar los residentes GPU. El
grupo separado de Halogen permite rechazar peticiones cuando está apagado
sin desalojar Gufo. El bloqueo GPU es compartido entre los dos Gufo y
exclusivo para Halogen. El runtime de Halogen reconoce el PID del contenedor
`code-fim` tras verificar la imagen por digest, el ejecutable, el montaje
de pesos de solo lectura y la ausencia de dispositivos GPU.

En las pruebas, las peticiones a `flash-halogen`, su alias histórico y
`/upstream/flash-halogen/…` recibieron HTTP 500 con Halogen descargado.
El peer NPU devolvió HTTP 502 al no tener backend. El panel sí pudo activar
Halogen y servir una petición normal antes de descargarlo otra vez.
Los peers NPU necesitan el contenedor Halogen
activo para responder. Sus alias son `halogen-npu/decider-0.8b`,
`halogen-npu/qwen3-embedding-0.6b`, `halogen-npu/qwen3-reranker-0.6b`
y `halogen-npu/qwen3.5-2b`.

## GTT, pruebas y límites

El Halo pasó de **61,73 GiB a 96,00 GiB de GTT** con
`ttm.pages_limit=25165824` y páginas de 4 KiB. Se conservó la configuración
anterior de Limine, se regeneraron las entradas con `limine-mkinitcpio` y
se verificó el reinicio por el cambio de boot ID. El kernel arrancado fue
`7.3.6-3-cachyos`, con 2 GiB de UMA y la configuración IOMMU existente.
[Configuración de Limine en CachyOS](https://wiki.cachyos.org/configuration/boot_manager_configuration/#kernel-command-configuration).

| Prueba fechada del 4 de diciembre | Resultado |
| --- | --- |
| Qwen4 a 256K con seis sesiones, solo en GPU | Seis peticiones cortas concurrentes, 39,37 GiB de GTT |
| Inkling a 128K con dos sesiones, solo en GPU | Dos peticiones cortas concurrentes, 32,74 GiB de GTT |
| Qwen4 e Inkling residentes tras el reinicio | Seis peticiones Qwen4 más dos Inkling completadas juntas, 71,70 GiB de GTT usado y 47,68 GiB de RAM disponible |
| Pilotos de texto de Gufo a 32K/64K | Inferencia, fin de streaming SSE y llamada estructurada a herramienta. Primera petición en frío de 7,8 s para Qwen4 y 6,2 s para Inkling en peticiones cortas |
| Visión, 9 de diciembre | Antes del cambio ambos alias devolvían HTTP 400 («model does not support image input»). Tras añadir `--mmproj` y reiniciar el gateway drenado, ambos identificaron el color de una imagen PNG sintética. Texto y FIM siguieron funcionando, con 73,57 GiB de GTT usado y 45 GiB de RAM disponible en reposo |
| Gufo 0.41.0 y DFlash2, 9 de diciembre | Cambio drenado con vuelta atrás automática; ambos `ready`. Imagen, código, llamada a herramienta y FIM correctos; 6 + 2 peticiones cortas concurrentes completadas; un prompt de 165.187 tokens a Qwen4 recuperó un dato situado al principio (prefill a 3.039 tokens/s). 72,26 GiB de GTT y 46 GiB de RAM disponibles tras las pruebas |
| Compatibilidad de servicios | FIM de extremo a extremo, carga/descarga desde las acciones del panel, conmutación y recuperación de los embeddings NPU al volver a Halogen |

La consulta del **7 de diciembre de 2026** confirmó ambos Gufo en
`ready`, con los contextos y sesiones anteriores. Halogen y `code-fim`
estaban descargados en esa consulta. `code-fim` se había probado cargado
durante el despliegue y se sirve bajo demanda. Estas
pruebas no llenaron los diez contextos al máximo ni midieron carga sostenida
o latencia en agentes reales. Las cifras de GTT y RAM son observaciones
puntuales de memoria unificada. No se suman como si fueran bancos distintos.

## Cambios y recuperación

Para cambiar el gateway, verifica el launcher y perfil efectivos, drena
peticiones y usa el bloqueo de configuración con el servicio parado.
Valida con el binario instalado de llama-swap y conserva una copia antes
de escribir. Tras arrancar, verifica la precarga en la lista de residentes
y ejecuta una petición real en cada ruta afectada. Que un alias aparezca
en `/v1/models` no confirma que su backend esté listo.

Para volver a un GTT más bajo, restaura **primero** la configuración de
llama-swap con una sola precarga GPU y exclusión mutua entre Gufo. Después
restaura los parámetros de Limine desde la copia del administrador,
regenera las entradas y reinicia en una ventana acordada. Comprueba el
boot ID, el GTT efectivo y la inferencia tras el regreso.
