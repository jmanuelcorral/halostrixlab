# Cockpit, llama-swap and independent Docker runtimes

[Spanish operational guide](README.md) |
[December Halo deployment](../../docs/en/gufo-qwen4-inkling-deployment.md) |
[Architecture research](../../docs/en/docker-toolboxes-halogen.md) |
Laya CPU alongside Halogen |
Testing Laya |
Gufo Qwen3.8-27B live trial |
[Winnow-12B on Ollaya CPU](OLLAYA.en.md) |
[Professional headshot from your photo](PORTRAIT.en.md)

**Dated historical status, 2026-09-17:** [actual Halo deployment](../../docs/en/halogen-128k-deployment.md)
validated Halogen W4B Quality 128K under a persistent user llama-swap service.
Lemonade is disabled; Coder Vulkan was tested and removed from serving without
deleting its weights. Cold boot, soak and parallel slots remain pending.
The September 16 implementation had only offline/synthetic validation.

This README describes **authenticated loopback public defaults**. The private
lab deployment uses an operator-authorized LAN HTTP/no-key exception and a
private unit/launcher that a clone does not transfer. Read the deployment
report before running these commands against the existing service.

## Components

- [manage.py](manage.py): pinned isolated installation, private initialization,
  config generation/validation, foreground gateway, Cockpit, status and unload.
- [runtime.py](runtime.py): allowlisted runtime kinds, digest-required Docker
  images, read-only model mounts, loopback ports and owned-container shutdown.
- [profiles.example.json](profiles.example.json): disabled Coder Vulkan/ROCm,
  Halogen and vLLM profiles. Operator-supplied artifacts are required.
- [compose.yaml](compose.yaml): TLS API edge, with `.env.example` and `Caddyfile`.
- [opencode.example.json](opencode.example.json): provider fragment using private
  environment references, not a replacement for existing client configuration.

llama-swap runs on the host. Runtime servers run in independent Docker
containers. Caddy uses host networking to reach the loopback gateway but has
no GPU or Docker socket. Its pinned binary has a file capability requiring
`NET_BIND_SERVICE` in the container capability bounding set even with a high
port; dropping all capabilities without restoring that one failed in testing.
This is not a privileged container.

## Setup and operation

From the repository root on the target host:

```bash
python3 workspaces/inference/manage.py install
python3 workspaces/inference/manage.py init
```

Requires Linux x86_64, Python venv/pip, Git, authenticated/authorized GitHub CLI
access and Docker access. No sudo, shell-profile changes or system service
installation. llama-swap v255 is downloaded with a fixed SHA256 check; Cockpit
is installed at commit `6959d068c020f3f33bfb8ef743e7ba44a6390dda` in its own
venv. Transitive Python dependencies are resolved and recorded, not hash-locked.

`data/` is private mode 0700 and ignored by Git and the static site.
`data/profiles.json`, `admin.key` and `client.key` are created mode 0600 without
overwriting existing files or printing credentials. Never publish this directory.

On the actual Halo, review driver, GPU/GTT/RAM, current workloads and a private
Lemonade rollback snapshot. Prepare and inspect a pinned image and complete
model files; enable only the intended profile in the private configuration.
Start with Coder Vulkan, 32768 context, 8192 output and one slot. Explicitly
drain/stop the existing inference service before model activation. The launcher
refuses detected existing `lemond`, `llama-server`, `flash_serve` or `vllm`
processes; it does not stop unrelated services.

```bash
python3 workspaces/inference/manage.py generate
bash workspaces/inference/start.sh
```

Generated JSON is valid YAML and is checked using the real `llama-swap
-validate` command. No models preload in this generated configuration; the
separate Halogen gateway on the Halo preloads `flash-halogen` (see
[Halogen 0.20.0 validation](../../docs/en/validation-halogen-0.20.md)). The gateway listens only on
**127.0.0.1:18080**; its authenticated web UI is `/ui/`. Port 13305 remains
untouched. Use an approved local tunnel for remote administration, not direct
LAN exposure of port 18080.

The `/v1/models` catalogue publishes each profile's effective context through
`context_length`, `context_window` and `meta.n_ctx`, and its configured output
budget through `meta.llamaswap.max_output_tokens`. These are derived from
`context` and `output`, not the weights' theoretical maximum. Discovery metadata
does not truncate requests or establish that a particular client consumes it
for automatic history compaction.

```bash
python3 workspaces/inference/manage.py status
python3 workspaces/inference/manage.py unload
python3 workspaces/inference/manage.py cockpit
```

The [Cockpit adapter](cockpit_launch.py) converts Halogen's named `video` and
`render` groups to host device GIDs for Docker without changing upstream files.
Restart Cockpit through `manage.py` to apply it. For the first trial, set both
Context and KV Pool to 32768 and Slots to 1; lowering Context or Slots alone
does not shrink a previously saved pool.

The Cockpit launcher selects Docker, isolates its XDG configuration and holds
the same cooperative GPU lease as managed runtimes. Unload managed models first;
close Cockpit's servers and exit the TUI before serving again. Raw Docker,
training and Cockpit launched outside this wrapper bypass the lease; it is not
GPU isolation or a complete detector of other workloads. Requests during the
manual Cockpit window can fail rather than wait for the TUI to close.

Ctrl+C stops the foreground gateway. Runtime shutdown checks ownership labels
and stops by container ID, never a global stop/prune. The specific `runtime.py
stop` action does not require surviving model/config files. A future service
supervisor must honor at least 90 seconds of shutdown and preserve private state;
no boot-time service is installed before actual Halo validation.

## Runtime-specific limits

- llama.cpp profiles use one slot, Jinja, Flash Attention, full GPU offload and
  no mmap. They are baseline candidates, not validated EngramHalo fork recipes.
  For binaries accepting `--load-mode none` instead of `--no-mmap`, set
  `"load_mode": "none"` in the private profile. Omitting this field preserves
  the older contract. Check `--help` and argument parsing without loading weights.
- Halogen keeps the shipped `all` entrypoint, no download and a 16384 prefill
  arena by default. Optional `slots` accepts integers 1-8 (default 1);
  `kv_pool` ranges from `context` to 1048576 (default `context`). Model admission
  follows `slots`; global admission uses the maximum across enabled profiles,
  preserving exclusive runtime switching. Pool capacity includes all requests'
  input and output. Profile C selects context 131072, pool 524288, four slots
  and output 8192; memory fit and concurrency still require local validation. Optional `halogen_overlay`
  and `halogen_tokenizer` select paths relative to `model_dir`; the latter
  must contain `tokenizer.json`. `halogen_max_tok` explicitly selects a prefill
  arena up to 32768, not the response budget. Preserve and revalidate the
  artifacts and arena of a working Cockpit recipe when migrating it.
  Complete HGN or supported GGUF with tokenizer/sidecars is required.
  Q4_K_M and UD-Q4_K_XL are not substitutes.
  A smaller pool does not prove fit with the historical 61.73 GiB GTT.
- vLLM uses a complete local model export and a separate writable cache.
  `vllm_args` carries reviewed model-specific parsers/settings, not network,
  identity or `trust-remote-code` overrides. Hardware/model support is pending.
- Halogen/vLLM retain the image's default user; no unverified non-root claim
  is made. ROCm/engine IPC and memlock requirements weaken isolation. Docker
  rootful authority remains effectively root authority.

## Remote OpenCode API

Configure a private environment based on `.env.example`: verified image digest,
operator UID/GID, authorized bind address, certificate DNS name, TLS directory
and the value of `data/client.key`. Supply `server.crt` and `server.key`, readable
by the container user, and trust the issuing CA on the client. Never disable TLS
verification or substitute `admin.key` for the client key.

```text
docker compose --env-file <PRIVATE_ENV> -f workspaces/inference/compose.yaml config --quiet
docker compose --env-file <PRIVATE_ENV> -f workspaces/inference/compose.yaml up -d
docker compose --env-file <PRIVATE_ENV> -f workspaces/inference/compose.yaml down
```

Caddy listens on the chosen address at **18443**, with a supplied certificate
and no ACME. Only the client bearer key plus `/v1/models`,
`/v1/chat/completions`, `/v1/completions` or `/v1/responses` is allowed.
All other routes, including admin/UI/logs/upstream access, return 403.
Firewall/VPN policy is still required and is not changed by these files.
The underlying llama-swap keys are equivalent; this separation depends on
remote clients being unable to bypass the edge and reach port 18080.

Merge only the provider fragment into OpenCode. Set `HALO_BASE_URL` to the
approved HTTPS base ending in `/v1`, and `HALO_CLIENT_KEY` privately. Remove
models that remain disabled and match actual context/output limits. This
provider uses Chat Completions; Responses requires a separately tested
`@ai-sdk/openai` configuration. No private OpenCode config was read or changed.

## Manual ComfyUI on Strix Halo

`comfyui.py` prepares the
[kyuz0 toolbox](https://github.com/kyuz0/amd-strix-halo-comfyui-toolboxes)
without changing llama-swap profiles, services or automatic startup:

```bash
python3 workspaces/inference/comfyui.py prepare
python3 workspaces/inference/comfyui.py start
python3 workspaces/inference/comfyui.py status
python3 workspaces/inference/comfyui.py stop
```

Run commands separately as needed. `prepare` pulls `latest` on first use and
keeps its private digest on subsequent runs. Bundled workflows are copied without
overwriting existing files. Model weights are not downloaded: prepare the chosen
workflow's checkpoints, encoders, VAE and LoRAs separately under
`workspaces/inference/data/comfyui/models/`. Do not mount your complete home or
run upstream download helpers against your real HOME.

Reserve a maintenance window, drain requests and stop the existing LLM service
before starting ComfyUI. For the documented deployment:

```bash
systemctl --user stop llama-swap.service
python3 workspaces/inference/comfyui.py start
```

The foreground server serves `http://127.0.0.1:8188` only. Ctrl+C or `stop` from
another terminal stops its owned container and preserves all data. Restore
`llama-swap.service` manually with `systemctl --user start llama-swap.service`
only if it was previously running. The launcher never stops Halogen for you.
There is no authentication on the ComfyUI UI; use locally or an approved tunnel,
not direct public port exposure. For an explicit trusted-LAN exception,
`start --bind <PRIVATE_LAN_IP>` publishes port 8188 only on that local IPv4.
There is no authentication or TLS; anyone who can reach the port can use
ComfyUI. Do not configure router port forwarding. Loopback remains the default;
public addresses and `0.0.0.0` are rejected. Changing the bind requires a restart
after draining the job queue. Repeat the option on each start; no persistent
configuration is changed. No automatic llama-swap integration is added.

Models, inputs, outputs, user workflows and caches persist in ignored
`data/comfyui/`. Startup shares the existing cooperative GPU lock and rejects
busy managed runtimes. Requests to the LLM can fail during this reservation;
there is no maintenance queue, and external GPU processes can bypass the lock.

The ROCm recipe uses render/KFD devices with host numeric group IDs,
`--disable-mmap`, `--reserve-vram 4`, `--disable-smart-memory`, `--cache-none` and
`--bf16-vae`, allowing CPU offload. `--gpu-only` was removed after BF16 LoRA
patching exhausted the 61.73 GiB ROCm budget: original weights and patched copies
could not remain on the GPU together. The 4 GiB reserve is ComfyUI memory-manager
headroom, not a guaranteed GPU partition for another service.
It runs as the operator with read-only models and narrow mounts,
without the Docker socket, full HOME, privileged mode or host IPC. Upstream's
`seccomp=unconfined` exception remains; the kernel/GPU driver is shared.
Offline HF settings do not constitute network isolation. Review upstream
workflow dependencies: the Qwen Image 2512 four-step recipe referenced an
Edit 2511 LoRA, which must not be mistaken for the matching 2512 download.

**Initial 2026-09-22 verification:** downloaded/pinned image, ComfyUI 0.31.0, PyTorch
2.14.0a0 with ROCm 7.15.0 and 30 bundled workflows. A temporary CPU-only UI
returned HTTP 200 and was stopped, without passing GPU devices. Manual GPU
startup correctly refused the occupied lease and left Halogen untouched.
That first test did not validate weights or GPU generation; later trials are
recorded below. The `test_inference*.py` suite covers command construction,
pinning, GPU exclusion and cleanup.

### Qwen Image download and runtime options

After preparing the image, from the repository root:

```bash
python3 workspaces/inference/download_comfyui_models.py
```

The pinned image's helpers download Qwen Image 2512 BF16, encoder, VAE and the
four-step Lightning LoRA, about 51.35 GB in addition to the image. The foreground
job uses no GPU and changes no services; it has an isolated HOME, narrow cache/
model mounts and a separate download lock. Ctrl+C interrupts; rerunning delegates
resume/existing-file skipping to the upstream helper. This is not cryptographic
verification or a generation test. Reserve disk/network resources and do not
change weights while they are in use.

`service_options.py` validates ComfyUI/LlamaBoard options stored privately in
`inference/data/`. Launchers read them on startup and hold a settings lease for
their lifetime, inherited by the Docker client. The [Halo Control editor](../halo-control/README.en.md)
checks stopped state, revision and locks before saving, with no automatic restart.
ComfyUI keeps 4 GiB reserve and CPU offload by default, not `--gpu-only`.
Closing the Cockpit browser tab does not release the GPU; stop the engine.

### Inventory, persistence and recovery

Docker reports **21825254570 bytes (21.8 decimal GB)** for the downloaded image;
this is not transfer size and excludes weights. Inspected PyTorch was
`2.14.0a0+rocm7.15.0a20260721`. The actual digest stays in private
`data/comfyui/image.ref`, mode 0600, and is preserved on repeated preparation.
The mutable `latest` tag does not promise these versions on future installs.
There is no automatic update or update command; preserve the pin and data before
evaluating another image.

| Path relative to `data/comfyui/` | Purpose |
| --- | --- |
| `models/` | Weights, mounted read-only while serving |
| `input/` | Input images and UI uploads |
| `output/` | Workflow images and other saved outputs |
| `user/` | Workflows, preferences and ComfyUI database |
| `cache/` | Isolated HOME and library caches |
| `image.ref` | Immutable installed image reference |

Top-level directories require the current owner and mode 0700. Preparation uses
a brief container with neither networking nor GPU access to copy workflows.
Startup occupies the terminal and displays logs. Use Ctrl+C or `stop`, not
closing the terminal, and check `status`. There is no daemon mode or boot
startup. Stop does not need weights or the pin file: it verifies ownership and
stops the container by ID, or does nothing if absent. It deletes neither the
image nor persistent files.

| Situation | Safe response |
| --- | --- |
| GPU reserved | Stop the owning engine or drain/stop the LLM; closing Cockpit's browser tab does not stop it. Never delete `gpu.lock` |
| Residual owned container | Run `stop`, check `status`, then retry |
| Container name belongs to another owner | Inspect it; the launcher refuses to stop it |
| Pinned image missing | Recover the exact `image.ref` reference with Docker, not a blind pin replacement |
| Permission error | Use the original operator, not sudo or chmod 777 |
| Port 8188 occupied | Resolve the conflicting service explicitly; the launcher will not stop it |
| Missing model | Prepare every workflow dependency with matching directories and filenames |
| OOM or ROCm failure | Stop ComfyUI and inspect logs/resources before restoring the LLM; no automatic BIOS/kernel changes |

The temporary HTTP test used loopback port 18188, `--cpu`, no `--gpu-only` and
no GPU devices; it did not change normal startup mode. Subsequently, all four
weights were downloaded (51.35 GB), the local workflow's LoRA was corrected,
Halogen was stopped and ComfyUI started with ROCm on the authorized LAN.
The first `--gpu-only` generation exhausted memory during LoRA patching and
terminated with segmentation fault (exit 139), not a LAN connectivity error.
BIOS, kernel and GTT were unchanged. After enabling CPU offload and 4 GiB
headroom, a real 1024x1024 four-step batch-one request completed successfully
(about 45 seconds server execution, 50 seconds client polling) and saved a PNG.
Halogen was subsequently restored and an HTTP 200 response verified. This single
smoke does not prove repeated-run stability, higher resolutions or GPU cancellation.
Synthetic tests do not establish those GPU results. Initially, all 38 inference tests and 14 site tests passed; the complete
site remains blocked by the pre-existing `scripts/engramhalo/.dockerignore`
link outside its publication allowlist.

AI Toolbox Cockpit (kyuz0's TUI) was already installed, but its ComfyUI model
manager uses Toolbx/Distrobox. This direct Docker procedure needs neither. Do not
confuse the TUI with Cockpit Linux web, which later hosted Halo Control. ComfyUI retains its workflow API; this installation does not implement
`/v1/images/generations`. The investigated alternative is
[stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp/tree/master/examples/server)
with Vulkan and llama-swap; it has not been deployed. TLS edge permissions were
not expanded to expose images or ComfyUI.

## Tests and deployment boundaries

```bash
python3 -m unittest discover -s scripts/tests -p 'test_inference*.py' -v
.venv-site/bin/python -m unittest discover -s scripts/tests -p test_build_site.py -v
git diff --check
```

Offline tests cover profile validation, mounts, command construction, ownership
and fail-closed behavior. Optional real-binary tests validate generated config
and run a temporary loopback llama-swap against a synthetic HTTP backend,
checking auth, UI, model IDs, tool payload passthrough and Chat/Responses SSE.
This is not a model-quality, GPU cancellation or memory-fit test.
Compose/Caddy and later loopback certificate, TLS handshake and route-rejection
tests passed as recorded in the deployment report. LAN TLS and remote-client
disconnect propagation through a deployed TLS edge remain unvalidated.

The whole-site build already fails on an EngramHalo `.dockerignore` link outside
the publication allowlist; this work does not broaden that security boundary.

The [September 23 consolidation](../../docs/en/halo-control-operations.md) covers
ComfyUI GPU generation, Cockpit Linux, engine details/editing, Studio/LlamaBoard,
`ON graceful` controls, metrics, maintenance and post-reboot web recovery. It does
not replace private profiles or the September 17 baseline.

The [September 17 deployment record](../../docs/en/halogen-128k-deployment.md)
covers actual GPU work, 128K, network exceptions and service startup. Standard
`generate`, `start.sh` and `unload` retain public defaults and are not the
private LAN service launcher. Do not start a second gateway. Use the existing
user unit for that deployment; cold boot, soak and remote client compaction
are still explicitly pending.
