# Gufo, Qwen4, Inkling and autocomplete on the Halo

[Español](../despliegue-gufo-qwen4-inkling.md) |
[Project status](project-status.md) |
[Halo Control](../../workspaces/halo-control/README.en.md)

On December 4, 2026, the Halo integrated Qwen4, Inkling and autocomplete
into its existing **llama-swap v271** user service. After a GTT increase
and reboot, both Gufo models were configured to preload together.
Halogen moved to manual activation from Halo Control. This supersedes
the startup configuration in the [November report](validation-halogen-0.20.md).

## Gateway profiles

The context limit applies per session and includes input and output.

| Alias | Engine and format | Context | Sessions | Startup |
| --- | --- | ---: | ---: | --- |
| `gufo-qwen4` | Gufo 0.41.0, Qwen4-35B-A3B `UD-Q4_K_XL`, DFlash2 `Q4_K_M`, vision | 262,144 | 6 | GPU preload |
| `gufo-inkling` | Gufo 0.41.0, Inkling 2 Mini `UD-Q4_K_XL`, DFlash2 `Q4_K_M`, vision | 131,072 | 2 | GPU preload |
| `code-fim` | llama.cpp, Qwen2.5-Coder-0.5B Base `Q8_0` | 4,096 | 1 | On demand, four CPU threads |
| `flash-halogen` | Halogen 0.20.0, Qwen3.8-Flash-Next W4B Quality | 131,072 | 8 | Manual in Halo Control |

Halogen has an 8,192-token output limit per request and a shared
1,048,576-position KV pool. The gateway limit is **9 requests**.
Qwen4 and Inkling can run together. Loading Halogen in the panel unloads
both Gufo models. Loading either Gufo model unloads Halogen. The persistent
CPU group keeps a loaded `code-fim` across GPU switches. After a gateway
restart, load it with `POST /infill` or the panel button.

The Gufo Docker backends use `/ready` on loopback. Autocomplete uses
`/health`. Clients use the existing llama-swap origin. OpenCode selects
`gufo-qwen4` or `gufo-inkling` in the Halo provider. An editor configured
for fill-in-the-middle sends `model: "code-fim"`, `input_prefix` and
`input_suffix` to `POST /infill` at the same origin. Check that the editor's
provider limits reflect the gateway contexts.

Both Gufo models accept images as `image_url` parts in Chat Completions.
Gufo takes PNG, JPEG or WebP as a data URL or a public HTTPS URL. It
refuses private and loopback addresses, so local-network clients must send
the image base64-encoded.

## Artifacts and isolation

- **Gufo.** OCI image `ghcr.io/gufo-org/toolboxes/gufo-runtime:0.41.0`,
  pinned to `sha256:d7dd91fb093320dd655deaf8bf8a6c58ae38e383aaf5272c774ccf6a6a0a15c3`
  since December 9. It replaces 0.40.0
  (`sha256:5879bce86eafb25d8fcd2e60098461487b44084f5d31fd932ebf772038e7afec`).
  0.41.0 fixes MTP decoding on prompts near 125,000 tokens and rotary
  embeddings from position 131,072, and adds DFlash2 for Qwen4.
  The December 4 diagnostics inside Docker, on 0.40.0, detected `gfx1151` with ROCm 10.1.0.
  Both containers mount weights read-only and use KFD and the AMD render
  node. RAM checkpoint caching is off via `--cache-ram-bytes off`. Live
  session state still consumes memory.
- **Qwen4.** Both Unsloth
  [Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)
  shards are pinned to revision `85a51187d937d87d799be9a10fa30732ee31432c`.
  Both passed SHA-256 verification. Point Gufo to the first shard and it
  finds the second. Since December 9 it runs with `--speculative dflash2` and the
  [DFlash2 drafter](https://huggingface.co/gufo-org/Qwen4-35B-A3B-DFlash2-GGUF)
  `Qwen4-35B-A3B-DFlash2-Q4_K_M.gguf`, pinned to revision
  `66d7eb473e4a26ce6331e7cf78a2551b439e341a` with SHA-256
  `a03cca1d7211e663fd032689fe8c128c7d7e8cb47f19632747875fa75cee0cac`.
  Output matches the model alone; the drafter only adds speed. Gufo reports
  the embedded MTP head as 15% faster for summaries of documents over
  30,000 tokens; switching back to `--speculative mtp` needs no other file.
  The `mmproj-BF16.gguf` vision
  projector from the same revision was added on December 9 with SHA-256
  `db3ccef727493272bd338ca87a3e186caaf5fe442118de1c561f7e07ac15a70e`
  and is passed with `--mmproj`. Without it, Gufo serves the model as text only. [Gufo for Qwen4](https://github.com/gufo-org/gufo/blob/v0.41.0/docs/models/qwen4-35b-a3b.md).
- **Inkling.** Gufo's model catalog installed and verified the weights,
  the [DFlash2 drafter](https://huggingface.co/gufo-org/Inkling-2-Mini-DFlash2-GGUF)
  and the vision projector. Since December 9 the profile passes that
  projector with `--mmproj`. Download retries reused completed
  blocks and the final check covered the full files.
- **code-fim.** [Base Q8_0 GGUF](https://huggingface.co/ggml-org/Qwen2.5-Coder-0.5B-Q8_0-GGUF)
  checked against its published SHA-256. The official CPU llama.cpp image
  is pinned to
  `sha256:274fd90110965ee3c3bf519894745d139eb537c2ea045225c86a9fec8601a21c`.
  The container has a four-CPU limit, a read-only model bind mount, zero GPU
  layers and no GPU device assignments.

Weights, live configurations, installed tools, backups and operational
logs stay in private storage. Public workspace examples remain templates.

## Halo Control and manual Halogen activation

Under **Servicios IA → Catálogo de modelos**, Halo Control shows the
gateway-reported residency and offers **Cargar** and **Descargar** per
profile. The panel worker checks that the gateway is idle and verifies
chat or FIM inference. Unloading Gufo or `code-fim` releases the backend and
keeps its alias available for the next request.

Halogen stays out of the preload list. Its launcher requires a local
single-use permit, tied to the current system boot and valid for 30 seconds.
Halo Control issues it after unloading the GPU residents. The separate
Halogen group lets stopped-model requests fail without evicting Gufo.
The two Gufo containers share the GPU lease. Halogen requires it exclusively.
The Halogen runtime recognizes the `code-fim` container PID after verifying
its digest-pinned image, executable, read-only model mount and lack of GPU
devices.

During the test, requests to `flash-halogen`, its historical alias and
`/upstream/flash-halogen/…` returned HTTP 500 while Halogen was unloaded.
The NPU peer returned HTTP 502 while its backend was down. Panel activation
succeeded and a normal inference request worked before unloading it again.
The NPU peers require a running Halogen container. Their aliases are
`halogen-npu/decider-0.8b`, `halogen-npu/qwen3-embedding-0.6b`,
`halogen-npu/qwen3-reranker-0.6b` and `halogen-npu/qwen3.5-2b`.

## GTT, tests and limits

The Halo moved from **61.73 GiB to 96.00 GiB GTT** using
`ttm.pages_limit=25165824` with 4 KiB pages. The previous Limine configuration
was backed up and the entries regenerated with `limine-mkinitcpio`.
A changed boot ID confirmed the reboot. The booted kernel was
`7.3.6-3-cachyos` with the existing 2 GiB UMA and IOMMU configuration.
[CachyOS Limine configuration](https://wiki.cachyos.org/configuration/boot_manager_configuration/#kernel-command-configuration).

| December 4 test | Observed result |
| --- | --- |
| Qwen4 at 256K with six sessions, sole GPU resident | Six concurrent short requests, 39.37 GiB GTT used |
| Inkling at 128K with two sessions, sole GPU resident | Two concurrent short requests, 32.74 GiB GTT used |
| Both Gufo models resident after reboot | Six Qwen4 plus two Inkling requests completed together, 71.70 GiB GTT used and 47.68 GiB RAM available |
| Gufo text pilots at 32K/64K | Inference, completed SSE streaming and a structured tool call. Cold short requests took 7.8 s for Qwen4 and 6.2 s for Inkling |
| Vision, December 9 | Before the change both aliases returned HTTP 400 ("model does not support image input"). After adding `--mmproj` and restarting the drained gateway, both identified the colour of a synthetic PNG. Text and FIM kept working, with 73.57 GiB GTT used and 45 GiB RAM available at idle |
| Gufo 0.41.0 and DFlash2, December 9 | Drained change with automatic rollback; both `ready`. Image, code, tool call and FIM passed; 6 + 2 concurrent short requests completed; a 165,187-token Qwen4 prompt recovered a fact placed at its start (prefill at 3,039 tokens/s). 72.26 GiB GTT used and 46 GiB RAM available after the tests |
| Service compatibility | End-to-end FIM, panel load/unload, model switching and restored NPU embeddings after returning to Halogen |

The **December 7, 2026** check found both Gufo models ready with the profiles
above. Halogen and `code-fim` were unloaded at that check. `code-fim`
was verified while loaded during deployment and starts on demand. The tests did not fill all ten contexts or measure sustained
load or latency on real agent workloads. GTT and RAM readings are point
observations of unified memory and should not be added as separate banks.

## Changes and recovery

For gateway changes, confirm the active launcher and profile, drain
requests and take the settings lease with the service stopped. Validate
using the installed llama-swap binary and retain a backup before writing.
After restart, verify the preload in the running inventory and send real
requests to the affected endpoints. An alias in `/v1/models` alone does not
confirm backend readiness.

To roll back to a smaller GTT, **first** restore the gateway to one GPU
preload and mutually exclusive Gufo residency. Then restore the Limine
settings from the administrator's backup, regenerate the entries and
reboot in an agreed window. Confirm the new boot ID, effective GTT and
inference afterwards.
