import {useEffect,useRef,useState} from 'react';
import type {FormEvent} from 'react';
import {fabricCatalog,searchFabrics} from './api';
import type {FabricArtifact} from './types';
import {Art,PageHeading,Trim} from './Editorial';
const FALLBACK='/static/atelier_assets/swatches/5.svg';
function validPhoto(url?: string | null) {
 if (!url) return FALLBACK;
 if (/^\/static\/fabric_photos\/[a-z0-9-]+\.webp$/.test(url)) return url;
 try {
  const parsed = new URL(url);
  return parsed.protocol === 'https:' && ['upload.wikimedia.org', 'thumb.wikimedia.org'].includes(parsed.hostname) ? url : FALLBACK;
 } catch { return FALLBACK; }
}
function safeLink(url?:string|null){if(!url)return undefined;try{return new URL(url).protocol==='https:'?url:undefined;}catch{return undefined;}}
type Photo = Pick<FabricArtifact, 'image_url' | 'image_is_placeholder' | 'image_source' | 'image_license' | 'image_license_url' | 'image_credit'>;

function usePhoto(fabric: FabricArtifact) {
 const legacyId = fabric.source === 'local' && validPhoto(fabric.image_url) === FALLBACK ? fabric.id : null;
 const [extra, setExtra] = useState<{id: string; photo: Photo}>();
 useEffect(() => {
  if (!legacyId) return;
  const controller = new AbortController();
  void fetch('/api/fabrics/photo?q=' + encodeURIComponent(legacyId), {signal: controller.signal})
   .then(async response => {
    if (response.ok && !controller.signal.aborted) {
     const photo: Photo = await response.json();
     if (!controller.signal.aborted) setExtra({id: legacyId, photo});
    }
   }).catch(() => { /* Keep the placeholder if the saved guide no longer has a photo. */ });
  return () => controller.abort();
 }, [legacyId]);
 return extra && extra.id === legacyId ? {...fabric, ...extra.photo} : fabric;
}

export function FabricThumbnail({fabric: source, className = ''}: {fabric: FabricArtifact; className?: string}) {
 const fabric = usePhoto(source);
 const photo = validPhoto(fabric.image_url);
 const [failedPhoto, setFailedPhoto] = useState<string>();
 const placeholder = failedPhoto === photo || photo === FALLBACK || fabric.image_is_placeholder;
 return <span className={`fabric-photo ${className}`}>
  <img src={placeholder ? FALLBACK : photo} alt={placeholder ? '' : `Reference photo for ${fabric.name}`}
   loading="lazy" decoding="async" referrerPolicy="no-referrer" onError={() => setFailedPhoto(photo)} />
  {placeholder && <span className="photo-label">Photo unavailable</span>}
 </span>;
}
export function FabricGuidance({fabric:sourceFabric}:{fabric:FabricArtifact}){
 const fabric=usePhoto(sourceFabric);
 const photoSource = safeLink(fabric.image_source);
 const photoLicense = safeLink(fabric.image_license_url);
 const fields:[string,string[]][]=[['Suggested needle family',[fabric.needle_family||'Check the needle guide for your fabric.']],['Sewing tips',fabric.sewing_tips?.length?fabric.sewing_tips:[fabric.notes]],['What to avoid',fabric.what_to_avoid?.length?fabric.what_to_avoid:[fabric.caution||'Try a scrap before sewing your garment.']],['Best uses',fabric.best_uses?.length?fabric.best_uses:['Choose a project that matches your fabric’s weight, drape and stretch.']]];
 return <><dl className="fabric-guidance">{fields.map(([label,values])=><div key={label}><dt>{label}</dt><dd>{values.length===1?<p>{values[0]}</p>:<ul>{values.map((v,i)=><li key={i}>{v}</li>)}</ul>}</dd></div>)}</dl>{fabric.source==='web'&&<p className="small">These are excerpts from online sewing references. Check their advice against your actual fabric.</p>}{fabric.sources?.length?<details className="fabric-sources"><summary>Read the sewing references</summary><ul>{fabric.sources.map((s,i)=>{const url=safeLink(s.url);return url?<li key={i}><a href={url} target="_blank" rel="noopener noreferrer">{new URL(url).hostname}</a><p className="small">{s.text}</p></li>:null;})}</ul></details>:null}{photoSource && <p className="small">
  <a href={photoSource} target="_blank" rel="noopener noreferrer">Photo credit</a>
  {fabric.image_credit && <> · {fabric.image_credit}</>}
  {fabric.image_license && <> · {photoLicense
   ? <a href={photoLicense} target="_blank" rel="noopener noreferrer">{fabric.image_license}</a>
   : fabric.image_license}</>}
  {fabric.source === 'local' && <> · Resized for display</>}
 </p>}</>;
}
export function FabricSearch({selected,onSelect,onAsk,busy,onProjects}:{selected?:FabricArtifact;onSelect:(a:FabricArtifact)=>void;onAsk:(s:string)=>void;busy:boolean;onProjects:()=>void}){
 const [items,setItems]=useState<FabricArtifact[]>([]),[query,setQuery]=useState(''),[loading,setLoading]=useState(true),[notice,setNotice]=useState('');
 const request=useRef<AbortController|null>(null);const selectedRef=useRef(selected);const selectRef=useRef(onSelect);selectedRef.current=selected;selectRef.current=onSelect;
 useEffect(()=>{const c=new AbortController();request.current=c;fabricCatalog(c.signal).then(data=>{if(c.signal.aborted)return;setItems(data.items);if(!selectedRef.current&&data.items.length)selectRef.current(data.items[0]);}).catch(()=>{if(!c.signal.aborted)setNotice('Could not open the fabric library. Try searching or reloading.');}).finally(()=>{if(!c.signal.aborted)setLoading(false);});return()=>request.current?.abort();},[]);
 async function search(e:FormEvent){e.preventDefault();request.current?.abort();const c=new AbortController();request.current=c;setLoading(true);setNotice('');try{const data=query.trim()?await searchFabrics(query.trim(),c.signal):await fabricCatalog(c.signal);if(!c.signal.aborted){setItems(data.items);setNotice(data.message??'');}}catch{if(!c.signal.aborted)setNotice('Could not search right now. Your selected guide is still available.');}finally{if(!c.signal.aborted)setLoading(false);}}
 return <section className="department swatchbook-page" aria-label="Swatchbook workspace"><PageHeading kicker="Fabric reference library" title="Swatchbook"><span className="handwritten department-note">find the right fabric</span></PageHeading><div className="swatchbook-layout"><section className="sample-book"><div className="sample-intro"><Art id="EA-05"/><div><h2>Fabric search</h2><p className="small">Search and select a fabric to get guidance &amp; tips!</p></div></div><form className="fabric-search-form" onSubmit={search}><label className="sr-only" htmlFor="fabric-query">Search fabrics</label><input id="fabric-query" placeholder="Try silk organza or scuba knit" value={query} maxLength={80} onChange={e=>setQuery(e.target.value)}/><button type="submit" disabled={loading||busy}>Search</button></form><p className="small" role="status">{loading?'Finding fabric guides…':notice||`${items.length} fabric guides`}</p><div className="polaroid-grid" aria-busy={loading}>{items.map(item=><button type="button" key={item.id||item.name} className="fabric-polaroid" aria-pressed={selected?.id?selected.id===item.id:selected?.name.toLowerCase()===item.name.toLowerCase()} aria-label={`Look up ${item.name.toLowerCase()}`} disabled={busy} onClick={()=>onSelect(item)}><strong>{item.name}</strong><FabricThumbnail fabric={item}/><span className="small">{item.source==='web'?'Online guide':'Fabric guide'}</span></button>)}</div><div className="swatch-accents" aria-hidden="true"><Art id="TS-03"/><Art id="HA-09b"/><Art id="HA-08c"/><Art id="TS-08"/></div></section><section className="fabric-dossier"><header className="dossier-heading"><span className="eyebrow">Fabric guide</span><h2>{selected?.name||'Choose a fabric'}</h2><Art id="PE-04"/></header><div className="dossier-body">{selected?<><FabricGuidance fabric={selected}/><div className="actions"><button disabled={busy} onClick={()=>onAsk(`Help me choose sewing settings for ${selected.name}. Ask about my fabric weight and stretch if needed.`)}>Ask Caliper</button><button disabled={busy} className="secondary" onClick={onProjects}>Save with a project</button></div></>:<p>Pick a fabric to see needle choices and sewing tips.</p>}<Trim id="BE-01"/></div></section></div></section>;
}
