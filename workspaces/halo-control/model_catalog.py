import shlex
from pathlib import Path
import subprocess
from urllib.parse import quote

import engine_details
import runtime


SELECTIONS = {
    'catalog-halogen': ('halogen',),
    'catalog-gufo-qwen4': ('gufo-qwen4',),
    'catalog-gufo-inkling': ('gufo-inkling',),
    'catalog-code-fim': ('code-fim',),
    'catalog-gufo-qwen4-unload': ('gufo-qwen4',),
    'catalog-gufo-inkling-unload': ('gufo-inkling',),
    'catalog-code-fim-unload': ('code-fim',),
}


LOCAL_MODELS = {
    'gufo-qwen4': ('Qwen4-35B-A3B', 'Gufo', 'GPU', 'UD-Q4_K_XL', 'DFlash2.'),
    'gufo-inkling': ('Inkling 2 Mini', 'Gufo', 'GPU', 'UD-Q4_K_XL', 'DFlash2.'),
    'code-fim': ('Qwen2.5-Coder-0.5B Base', 'llama.cpp', 'CPU', 'Q8_0', 'Autocompletado por /infill.'),
}


def running_states(control):
    if control.unit_state('gateway') != 'active':
        return None
    try:
        models = control.http('/running', timeout=3)['running']
        return {entry['model']: entry['state'] for entry in models}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def routing_groups(gateway):
    router = gateway.get('routing', {}).get('router', {})
    return router.get('settings', {}).get('groups', {}) if router.get('use') == 'group' else {}


def manual_halogen(gateway, alias):
    return shlex.split(gateway['models'].get(alias, {}).get('cmd', ''))[-1:] == ['--manual']


def separate_halogen(gateway, alias):
    halogen = routing_groups(gateway).get('gpu-halogen', {})
    exclusive = not manual_halogen(gateway, alias)
    return (
        not halogen.get('persistent') and halogen.get('members') == [alias]
        and halogen.get('exclusive') is exclusive
    )


def gufo_shared_gpu(gateway, halogen_alias):
    groups = routing_groups(gateway)
    gpu = groups.get('gpu', {})
    return (
        gpu.get('swap') is False and gpu.get('exclusive') is True and not gpu.get('persistent')
        and set(gpu.get('members', [])) == {'gufo-qwen4', 'gufo-inkling'}
        and separate_halogen(gateway, halogen_alias)
    )


def local_models(gateway, halogen_alias):
    groups = routing_groups(gateway)
    gpu = groups.get('gpu', {})
    cpu = groups.get('code-fim', {})
    shared = gufo_shared_gpu(gateway, halogen_alias)
    for alias, (name, engine, device, quantization, note) in LOCAL_MODELS.items():
        profile = gateway['models'].get(alias)
        if not profile:
            continue
        if device == 'GPU' and not shared and not (
            gpu.get('swap') is True and gpu.get('exclusive') is True
            and alias in gpu.get('members', [])
            and (halogen_alias in gpu['members'] or separate_halogen(gateway, halogen_alias))
        ):
            continue
        if device == 'CPU' and not (
            cpu.get('persistent') is True and cpu.get('exclusive') is False
            and cpu.get('swap') is False and cpu.get('members') == [alias]
        ):
            continue
        args = shlex.split(profile.get('cmd', ''))
        context_option = '--context' if device == 'GPU' else '--ctx-size'
        context = int(args[args.index(context_option) + 1]) if context_option in args else None
        yield {
            'id': alias, 'alias': alias, 'name': name, 'engine': engine, 'device': device,
            'context': context, 'slots': profile.get('concurrencyLimit'), 'output': None,
            'weights_bytes': None, 'parameters_b': None, 'quantization': quantization,
            'kv_pool': None, 'note': note,
        }


def artifact_bytes(profile, fields):
    root = Path(profile['model_dir']).resolve()
    paths = {(root / profile[field]).resolve() for field in fields if field in profile}
    if any(not path.is_relative_to(root) or not path.is_file() for path in paths):
        raise ValueError('Model artifacts unavailable')
    return sum(path.stat().st_size for path in paths)


def snapshot(control):
    result = {'available': False, 'models': [], 'reason': 'No se pudo verificar el catálogo activo', 'global_slots': None}
    try:
        gateway, _, _, halogen = engine_details.gateway_source(control)
        halogen_alias = control.config()['model']
        manual = manual_halogen(gateway, halogen_alias)
        if manual and not separate_halogen(gateway, halogen_alias):
            raise ValueError('Grupo de Halogen manual sin verificar')
        runtime.validate_profile(halogen_alias, halogen)
        result['models'] = [
            {'id': 'halogen', 'alias': control.config()['model'], 'name': 'Qwen3.8-Flash-Next', 'engine': 'Halogen',
             'device': 'GPU', 'context': halogen['context'], 'slots': halogen.get('slots', 1), 'output': halogen['output'],
             'weights_bytes': artifact_bytes(halogen, ('halogen_checkpoint', 'halogen_overlay')), 'parameters_b': None,
             'quantization': 'HGN', 'note': 'Pool KV compartido.', 'kv_pool': halogen.get('kv_pool', halogen['context'])},
        ]
        result['models'].extend(local_models(gateway, control.config()['model']))
        states = running_states(control)
        for model in result['models']:
            model['state'] = states.get(model['alias'], 'unloaded') if states is not None else 'unknown'
        for peer_id, peer in gateway.get('peers', {}).items():
            for model_id in peer.get('models', []):
                result['models'].append({'id': model_id, 'alias': peer_id + '/' + model_id, 'name': model_id,
                    'engine': 'Halogen NPU', 'device': 'NPU', 'context': None, 'slots': None, 'output': None,
                    'weights_bytes': None, 'parameters_b': None, 'quantization': None,
                    'note': 'Peer de llama-swap hacia el backend de Halogen; depende de que Halogen esté cargado.', 'kv_pool': None})
        result.update(available=True, reason='', global_slots=gateway.get('globalConcurrencyLimit'),
                      gufo_shared_gpu=gufo_shared_gpu(gateway, halogen_alias), halogen_manual=manual)
    except (ValueError, OSError, KeyError, RuntimeError, subprocess.SubprocessError):
        pass
    return result


def preflight(control, selected, catalog, *, unload=False):
    if len(selected) != 1 or selected[0] not in {'halogen', *LOCAL_MODELS}:
        raise ValueError('Selección de modelos inválida')
    if not catalog['available']:
        raise ValueError('Catálogo no verificado; revisa perfiles y routing')
    if selected[0] != 'halogen' and not any(
        model['id'] == selected[0] for model in catalog['models']
    ):
        raise ValueError('Modelo ausente del catálogo activo')
    if control.unit_state('gateway') != 'active':
        raise ValueError('Arranca primero el servicio llama-swap')
    if control.inflight():
        raise ValueError('Gateway ocupado; espera a que terminen las peticiones')
    if unload or selected[0] == 'code-fim':
        return
    control.unsloth.require_stopped()
    control.llamafactory.require_stopped()
    names = control.containers()
    allowed = {'halostrix-' + control.config()['model'], 'halostrix-gufo-qwen4', 'halostrix-gufo-inkling'}
    if names is None or set(names) - allowed:
        raise ValueError('Otro servicio ocupa la GPU o su estado es desconocido; deténlo explícitamente')
    if any(control.unit_state(kind) not in ('inactive', 'failed') for kind in ('comfyui', 'unsloth', 'llamafactory')):
        raise ValueError('Otro stack IA está activo o en transición')


def launch(control, action):
    if action not in SELECTIONS:
        raise ValueError('Combinación no permitida')
    selected = SELECTIONS[action]
    catalog = snapshot(control)
    unload = action.endswith('-unload')
    preflight(control, selected, catalog, unload=unload)
    alias = selected[0]
    try:
        if unload:
            control.http('/api/models/unload/' + quote(alias, safe=''), {}, timeout=120)
            states = running_states(control)
            if states is None or alias in states:
                raise RuntimeError('El gateway no confirmó la descarga')
        elif alias == 'code-fim':
            response = control.http('/infill', {
                'model': alias, 'input_prefix': 'def add(a, b):\n    return ',
                'input_suffix': '\n\nassert add(2, 3) == 5\n',
                'n_predict': 16, 'temperature': 0,
            }, timeout=120)
            if not isinstance(response, dict) or not response.get('content', '').strip():
                raise RuntimeError('El backend no confirmó autocompletado')
        else:
            model = control.config()['model'] if alias == 'halogen' else alias
            payload = {
                'model': model, 'messages': [{'role': 'user', 'content': 'Reply OK.'}],
                'max_tokens': 512 if alias == 'gufo-inkling' else 16,
            }
            if alias == 'halogen' and catalog.get('halogen_manual'):
                response = load_manual_halogen(control, payload)
            else:
                response = control.http('/v1/chat/completions', payload, timeout=1200)
            if not isinstance(response, dict) or not response.get('choices'):
                raise RuntimeError('El backend no confirmó inferencia')
    except Exception as error:
        if unload:
            raise RuntimeError('Descarga sin confirmar. Revisa el estado y los logs antes de reintentar.') from error
        raise RuntimeError('Carga incompleta; puede quedar un modelo cargado. Revisa estado y logs antes de reintentar.') from error


def load_manual_halogen(control, payload):
    states = running_states(control)
    if states is None:
        raise RuntimeError('No se pudo verificar la residencia GPU')
    if payload['model'] not in states:
        for alias in ('gufo-qwen4', 'gufo-inkling'):
            if alias in states:
                control.http('/api/models/unload/' + alias, {}, timeout=120)
        if control.inflight():
            raise RuntimeError('El gateway volvió a recibir peticiones')
        with runtime.permit_halogen_start():
            return control.http('/v1/chat/completions', payload, timeout=1200)
    if states[payload['model']] != 'ready':
        raise RuntimeError('Halogen está en transición')
    return control.http('/v1/chat/completions', payload, timeout=1200)
