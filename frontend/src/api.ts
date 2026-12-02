import type {AgentEvent, AgentRequest, AgentResult, Artifact, Machine, PatternArtifact, PatternRequest, YardageArtifact, YardageRequest, FabricArtifact,GarmentArtifact,GarmentCatalog,GarmentRequest} from './types';

async function errorMessage(response:Response):Promise<string> {
  if(response.status===429) return 'Caliper is busy or has reached its request limit. Try again shortly.';
  try {
    const body:unknown=await response.json();
    if(isRecord(body)){if(typeof body.error==='string')return body.error;if(typeof body.detail==='string')return body.detail;}
  }catch{/* Do not expose proxy HTML or internal exceptions. */}
  return `Request failed (${response.status}). Check your connection and inputs.`;
}
const isRecord=(v:unknown):v is Record<string,unknown>=>v!==null&&typeof v==='object'&&!Array.isArray(v);
const finite=(v:unknown):v is number=>typeof v==='number'&&Number.isFinite(v);
export function validArtifact(a:unknown):a is Artifact {
  if(!isRecord(a)||typeof a.notes!=='string')return false;
  if(a.kind==='pattern')return typeof a.name==='string'&&a.unit==='cm'&&a.panels===2&&['waist','length','ease','radius','outer_radius','cut_inner','cut_outer','seam_allowance','hem_allowance','panel_angle'].every(k=>finite(a[k]))&& Number(a.cut_inner)>Number(a.seam_allowance)&&Number(a.radius)>0&&Number(a.panel_angle)>0&&Number(a.panel_angle)<=Math.PI&&Number(a.cut_outer)>=Number(a.outer_radius)&&Number(a.outer_radius)>Number(a.radius);
  if(a.kind==='garment')return typeof a.name==='string'&&typeof a.garment_id==='string'&&typeof a.size_preset==='string'&&typeof a.svg==='string'&&a.svg.length<400001&&a.svg.startsWith('<svg ')&&isRecord(a.measurements_used_cm)&&Object.values(a.measurements_used_cm).every(finite)&&Array.isArray(a.cut_list)&&a.cut_list.every(p=>isRecord(p)&&typeof p.name==='string'&&typeof p.cut==='string'&&typeof p.notes==='string'&&finite(p.width_cm)&&finite(p.height_cm));
  if(a.kind==='fabric')return typeof a.name==='string';
  if(a.kind==='yardage')return (a.meters==null||finite(a.meters))&&(a.yards==null||finite(a.yards));
  return false;
}
function validResult(v:unknown):v is AgentResult {
  if(!isRecord(v)||typeof v.final_answer!=='string'||typeof v.provider!=='string'||typeof v.stopped_reason!=='string'||!isRecord(v.machine_specs)||typeof v.machine_specs.machine_id!=='string'||!isRecord(v.safety)||!['UNVERIFIED','WARNING','CRITICAL'].includes(String(v.safety.severity))||typeof v.safety.message!=='string'||!Array.isArray(v.artifacts)||!v.artifacts.every(validArtifact)||!Array.isArray(v.trace))return false;
  if(v.dials===null)return true;
  const d=v.dials;
  return isRecord(d)&&['tension','stitch_length','stitch_width'].every(k=>finite(d[k]))&&['needle','foot','stitch_type'].every(k=>typeof d[k]==='string');
}
async function json<T>(url:string, init?:RequestInit):Promise<T>{
  const response=await fetch(url,init);
  if(!response.ok)throw Error(await errorMessage(response));
  return await response.json() as T;
}
function post<T>(url:string,body:unknown,signal?:AbortSignal):Promise<T>{return json<T>(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal});}
export async function catalog(signal?:AbortSignal){return (await json<{machines:Machine[]}>('/api/machines',{signal})).machines;}
export const providerInfo=()=>json<{gemini_configured:boolean;local_ollama:boolean}>('/api/providers');
export async function draft(req:PatternRequest,signal?:AbortSignal){const data=await post<PatternArtifact>('/api/pattern',req,signal);if(!validArtifact(data)||data.kind!=='pattern')throw Error('Invalid pattern result');return data;}
export async function yardage(req:YardageRequest,signal?:AbortSignal){const data=await post<YardageArtifact>('/api/yardage',req,signal);if(!validArtifact(data)||data.kind!=='yardage')throw Error('Invalid yardage result');return data;}
export async function fabric(name:string,signal?:AbortSignal){const data=await post<FabricArtifact>('/api/fabric',{fabric:name},signal);if(!validArtifact(data)||data.kind!=='fabric')throw Error('Invalid fabric result');return data;}

export const garmentCatalog=(signal?:AbortSignal)=>json<GarmentCatalog>('/api/pattern/catalog',{signal});
export async function draftGarment(req:GarmentRequest,signal?:AbortSignal){const a=await post<GarmentArtifact>('/api/pattern/draft',req,signal);if(!validArtifact(a)||a.kind!=='garment')throw Error('Could not read the pattern.');return a;}
export type FabricSearchResult={items:FabricArtifact[];message?:string};
export type FabricAnalyzeRequest={name:string;construction?:string;weight?:string;stretch?:string};
export async function fabricCatalog(signal?:AbortSignal){return json<FabricSearchResult>('/api/fabrics',{signal});}
export async function searchFabrics(query:string,signal?:AbortSignal,web=true){return json<FabricSearchResult>(`/api/fabrics/search?q=${encodeURIComponent(query)}&web=${web?'1':'0'}`,{signal});}
export async function analyzeFabric(req:FabricAnalyzeRequest,signal?:AbortSignal){const a=await post<FabricArtifact>('/api/fabrics/analyze',req,signal);if(!validArtifact(a)||a.kind!=='fabric')throw Error('Could not analyze fabric.');return a;}
export async function streamAgent(payload:AgentRequest, signal:AbortSignal, onEvent:(event:AgentEvent)=>void):Promise<AgentResult>{
  const response=await fetch('/api/agent/stream',{method:'POST',headers:{'Content-Type':'application/json','Accept':'application/x-ndjson'},body:JSON.stringify(payload),signal});
  if(!response.ok)throw Error(await errorMessage(response));
  if(!response.body)throw Error('The server returned no activity stream.');
  const reader=response.body.getReader();const decoder=new TextDecoder();let buffer='';let result:AgentResult|undefined;
  function line(raw:string){
    if(!raw.trim())return;
    const event:unknown=JSON.parse(raw);
    if(!isRecord(event))throw Error('Invalid server event.');
    switch(event.type){
      case 'status': if(typeof event.message==='string')onEvent({type:'status',message:event.message});break;
      case 'tool': if(typeof event.tool==='string'&&['running','completed','rejected','failed'].includes(String(event.state)))onEvent(event as AgentEvent);break;
      case 'error': throw Error(typeof event.message==='string'?event.message:'Agent request failed.');
      case 'result': if(!validResult(event.data))throw Error('Invalid agent result.');result=event.data;onEvent({type:'result',data:result});break;
      default:break;
    }
  }
  try{
    for(;;){const {done,value}=await reader.read();if(done)break;buffer+=decoder.decode(value,{stream:true});let end:number;while((end=buffer.indexOf('\n'))!==-1){line(buffer.slice(0,end));buffer=buffer.slice(end+1);}if(buffer.length>2_000_000)throw Error('Response exceeded the supported size.');}
    buffer+=decoder.decode();if(buffer.trim())line(buffer);
    if(!result)throw Error('The connection closed before Caliper returned a result.');return result;
  }finally{await reader.cancel().catch(()=>undefined);reader.releaseLock();}
}
