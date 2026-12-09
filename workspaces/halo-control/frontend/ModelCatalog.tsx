import {Button} from '@patternfly/react-core';
import type {State} from './api';
import {bytes} from './api';
import {EngineIdentity} from './EngineIdentity';

const controls: Record<string, {load: string; unload: string; label: string}> = {
  halogen: {load: 'catalog-halogen', unload: 'halogen-unload', label: 'Halogen'},
  'gufo-qwen4': {load: 'catalog-gufo-qwen4', unload: 'catalog-gufo-qwen4-unload', label: 'Qwen4'},
  'gufo-inkling': {load: 'catalog-gufo-inkling', unload: 'catalog-gufo-inkling-unload', label: 'Inkling'},
  'code-fim': {load: 'catalog-code-fim', unload: 'catalog-code-fim-unload', label: 'code-fim'},
};

const modelStates: Record<string, string> = {
  ready: 'Cargado', unloaded: 'Descargado', starting: 'Cargando', loading: 'Cargando',
  stopping: 'Descargando', failed: 'Fallido',
};

export function ModelCatalog({state, busy, perform, detail, logs}: {
  state?: State; busy: boolean; perform: (action: string) => void;
  detail: () => void; logs: () => void;
}) {
  const catalog = state?.catalog;
  const sharedGPU = catalog?.gufo_shared_gpu === true;
  const blockedStack = state?.services.comfyui === 'active' || state?.comfyui_health ||
    ['running','paused','legacy-active'].includes(state?.unsloth?.state ?? '') ||
    ['running','paused','legacy-active'].includes(state?.llamafactory?.state ?? '');
  const disabled = busy || !catalog?.available || state?.services.gateway !== 'active';
  const models = catalog?.models.filter(model => Object.hasOwn(controls, model.id)) ?? [];
  const format = (value: number|null|undefined) => value == null ? 'No verificado' : value.toLocaleString('es-ES');
  return <section aria-label="Catálogo de modelos" className="model-catalog">
    <div className="section-heading"><h2>Catálogo de modelos · llama-swap</h2><span className="muted">{sharedGPU ? 'Qwen4 e Inkling comparten GPU' : 'Un modelo GPU a la vez'}</span></div>
    <div className="panel">
      <p>{sharedGPU ? 'Cargar Halogen descarga Qwen4 e Inkling. Cargar cualquiera de los dos descarga Halogen.' : 'Cargar otro modelo GPU libera el anterior.'} Los modelos NPU necesitan Halogen cargado. code-fim puede seguir disponible en CPU.</p>
      {catalog?.halogen_manual && <p>Halogen se carga desde este panel. Las peticiones al gateway lo usan cuando está cargado.</p>}
      {state?.services.gateway !== 'active' && <p className="warning">Arranca primero el gateway compartido.</p>}
      {blockedStack && <p className="warning">Otro stack ocupa recursos GPU. Deténlo explícitamente antes de cargar un modelo GPU.</p>}
      {!catalog?.available && <p className="warning">{catalog?.reason || 'Catálogo activo no disponible; controles bloqueados.'}</p>}
      <p>Límite global configurado: {format(catalog?.global_slots)} peticiones.</p>
      <p className="muted">El tamaño de los pesos en disco figura por separado. No es una estimación de RAM/GPU libre. Descargar conserva el modelo en el catálogo. {catalog?.halogen_manual ? 'Los otros modelos se cargan bajo demanda.' : 'Una vez descargado, otra petición puede cargarlo.'}</p>
      <Button variant="link" onClick={logs}>Logs de llama-swap</Button>
    </div>
    <div className="service-grid model-grid">{models.map(model => {
      const {id} = model;
      const {load, unload, label} = controls[id];
      return <article className="panel model" key={id} aria-label={`Modelo ${id}`}>
        {id === 'halogen' && <EngineIdentity engine={id} state={state}/>}
        <h4>{model.name}</h4>
        <p><code>{model.alias}</code></p>
        <p><strong>Estado</strong> · {modelStates[model.state ?? 'unknown'] ?? 'Sin verificar'}</p>
        <dl><dt>Recurso / motor</dt><dd>{model.device} / {model.engine}</dd>
          <dt>Máximo tokens por sesión</dt><dd>{format(model?.context)} (entrada + salida)</dd>
          <dt>Máximo slots configurados</dt><dd>{format(model?.slots)}</dd>
          {model.output != null && <><dt>Salida configurada</dt><dd>{format(model.output)}</dd></>}
          {model.weights_bytes != null && <><dt>Pesos en disco</dt><dd>{bytes(model.weights_bytes)}</dd></>}
          <dt>Formato</dt><dd>{model?.quantization ?? 'No verificado'}</dd>
          {model?.kv_pool != null && <><dt>Pool KV compartido</dt><dd>{format(model.kv_pool)} posiciones</dd></>}
        </dl><p className="muted">{model?.note}</p>
        <div className="actions">
          <Button variant="primary" isDisabled={Boolean(disabled || ['ready', 'starting', 'loading', 'stopping'].includes(model.state ?? '') || (blockedStack && model.device === 'GPU'))}
            onClick={() => perform(load)}>Cargar {label}</Button>
          <Button variant="secondary" isDisabled={disabled || model.state === 'unloaded' || model.state === 'stopping'} onClick={() => perform(unload)}>Descargar {label}</Button>
        </div>
        {id === 'halogen' && <Button variant="link" onClick={detail}>Ficha y logs de Halogen</Button>}
      </article>;
    })}
      {!models.some(model => model.id === 'halogen') &&
        <article className="panel model" aria-label="Modelo halogen">
          <EngineIdentity engine="halogen" state={state}/>
          <Button variant="link" onClick={detail}>Ficha y logs de Halogen</Button>
        </article>}
    </div>
  </section>;
}
