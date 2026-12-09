# Halo Strix: English documentation

[Project overview](../../README.en.md) |
[Spanish reference](../configuracion-reutilizable-halo-strix.md)

These guides cover the operational instructions and conclusions of the
Spanish historical documents. They are **English runbook equivalents, not
line-by-line translations of private logs**. No unpublished records, internal
coordination files, credentials or private network topology are required.

The historical dual-model baseline is dated **2026-09-04**, consolidated and
sanitized on **2026-09-07**. A later HTTP **403** was reported on September 4;
its endpoint, cause and resolution are unknown. Nothing here is a live audit,
an assertion of current service health or permission to execute changes.

The [September 10 streaming timeout report](lemonade-sse-timeout.md) records
a later incident and its official correction separately from that baseline.

The [Qwen3.8-Flash-Next trial report](qwen38-flash-next-trials.md) records a
separate, later (2026-09-15) dated evidence line: a real 64K N1-N4 load/
inference/restore matrix for a previously blocked experimental candidate.
It does not close the 403 above or the SSE incident, and it is not a
permanent health claim.

## Reading order

1. [Configuration reference](configuration-reference.md): exact dual-model
   settings, persistence, endpoints, CORS, health checks and manual restoration.
2. [Lemonade parameter dictionary](lemonade-parameter-reference.md): meaning,
   scope, documented values, interactions, risk and evidence status for each
   Lemonade/llama.cpp parameter.
3. [Documentary project status](project-status.md): September 4/8/10
   chronology, training evidence, test contracts and unresolved work.
4. [Setup guide](setup-guide.md): preflight, backup, UMA, Vulkan/HIP,
   installation, systemd, networking, Docker/ROCm, workspaces and recovery.
5. [Model guide](model-guide.md): model identity, reasoning, cache/concurrency,
   experimental candidates and their proposed evaluation gates.
6. [Documentary JSON profile](../../config/halo-strix.reference.json):
   machine-readable parameters, **not a native Lemonade import or live dump**.
7. Workspace instructions:
   [LLaMA-Factory](../../workspaces/llama-factory/README.en.md) and
   [Unsloth Studio](../../workspaces/unsloth-studio/README.en.md).
8. [PowerShell smoke-test instructions](../../scripts/README.md): required
   `BaseUrl`/`Model` parameters, validation and side-effect boundaries.
9. [Streaming timeout correction](lemonade-sse-timeout.md): Lemonade 11.9.0,
   maintenance/rollback boundaries and the synthetic long-prefill probe.
10. [Qwen3.8-Flash-Next trials](qwen38-flash-next-trials.md): dated
    2026-09-15 evidence for a real N1-N4 64K load/inference/restore matrix,
    source-verified architecture support, and explicit non-claims.
11. [Docker runtimes, toolboxes and Halogen](docker-toolboxes-halogen.md):
    September 16 research on existing APIs, Lemonade relay limits, gateway
    alternatives and a staged migration proposal; nothing deployed.
12. [Cockpit + llama-swap workspace](../../workspaces/inference/README.en.md):
    isolated tools, Docker profiles and a restricted TLS edge for OpenCode;
    public installation defaults and synthetic API tests.
13. [Halogen 128K deployment](halogen-128k-deployment.md): September 17 actual
    Halo GPU trials, memory, client budgets, LAN exception and persistent
    service; Lemonade disabled, Halogen-only serving, cold boot still pending in that report.
14. [Halo Control, ComfyUI and Laya consolidation](halo-control-operations.md): September
    22-24 GPU generation, shared Laya/Halogen gateway, six service cards, settings,
    metrics, maintenance, reconnect countdown and explicit verification limits.
15. [Halogen 0.20.0 validation](validation-halogen-0.20.md): November 9, 2026
    state of the Halo service: version, checkpoint, vision, four NPU-hosted
    models (`qwen3.5-2b` added November 19), gateway preload, 128k context, eight slots, llama-swap v271, rollback and open items.
    Gufo and Laya were retired from the gateway and panel on that date; their
    earlier test and operation guides are no longer part of the active set.

16. [Weekly maintenance and rollback](weekly-maintenance.md): Sunday system update
    and reboot at 20:00, Btrfs snapshot first, ntfy notices and rollback.
    Docker images are not updated.
17. [Professional portraits](../../workspaces/inference/PORTRAIT.en.md): Qwen Edit
    setup, one/two/three-photo workflows, import instructions, eye-color incident,
    tested graph contracts and unverified identity-preservation limits.

18. [Multimedia models for Strix Halo](multimedia-halo-research.md): image, video,
    speech/music candidates, primary-source performance limits, licensing,
    llama-swap v255 routes and asynchronous job-lifetime safety; research only.
19. [Winnow and Ollaya](winnow-ollaya-research.md): initial research and subsequent
    [authorized CPU deployment](../../workspaces/inference/OLLAYA.en.md), with real
    typed-decision and Halogen/Laya coexistence checks in the existing llama-swap.
20. [December Gufo deployment](gufo-qwen4-inkling-deployment.md): Qwen4 and Inkling
    together, CPU autocomplete, manual Halogen, GTT and verification.

## Coverage of the historical sources

| Spanish source | English operational coverage |
| --- | --- |
| [Initial audit](../auditoria-ssh-inicial.md) | Setup: SSH trust, hardware, backup restrictions, UMA, package/runtime inventory, post-power-cycle verification |
| [Original plan](../plan-configuracion-halo-strix.md) | Setup: staged gates, thermal/memory/storage limits, isolation, deferred work and approval boundaries |
| [Vulkan validation](../validacion-llamacpp-vulkan.md) | Setup: build provenance, offload, bounded smoke, benchmark, runaway logs and short/provisional PASS |
| [HIP validation](../validacion-llamacpp-hip.md) | Setup: compiler/dependency/linkage gates and final non-promotion decision |
| [Halogen 0.20.0 validation](validation-halogen-0.20.md) | Summary: version, checkpoint, concurrency, 128k context, NPU, llama-swap gateway routes and open items |
| [Lemonade validation](../validacion-lemonade-vulkan.md) | Configuration + setup: service, LAN, CLI, UI, CORS, model options, pull/variants, path resolution, catalog collisions, recovery |
| [ROCm training validation](../validacion-entrenamiento-rocm.md) | Setup: Docker deployment boundary, exact base image, finite FP16/BF16 backward smoke and restoration |
| [Model comparison](../comparativa-qwen38-halo-strix.md) | Configuration + model guide: exact Coder/Thinking recipes, GTT, reasoning, candidate POCs and rollback |
| [Complete historical setup](../setup-completo-halo-strix.md) | All three guides: integrated operation, vLLM caveats, workspaces, authentication boundary, HTTP/TLS and incident checklist |
| [Reusable Spanish reference](../configuracion-reutilizable-halo-strix.md) | Configuration reference: complete functional equivalent, including unresolved 403 and contradictory Qwen3.8 history |

Read **observed**, **configured**, **recommendation** and **pending** as distinct
states. A successful download is not a successful load; a working UI is not
validated fine-tuning; an earlier PASS does not close a later incident.
