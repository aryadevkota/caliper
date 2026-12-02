import {useEffect,useMemo,useRef,useState} from 'react';
import type {FormEvent} from 'react';
import {analyzeFabric,fabricCatalog,searchFabrics} from './api';
import type {FabricArtifact} from './types';
import {Art,PageHeading,Trim} from './Editorial';

const FALLBACK='/static/atelier_assets/swatches/5.svg';
const SHEER_IDS=new Set(['chiffon','silk-chiffon','organza','organdy','voile','batiste','cheesecloth','double-gauze','georgette','cotton-lawn','habotai']);
const TECHNICAL_IDS=new Set(['cordura','ballistic-nylon','ripstop','ripstop-nylon','taffeta-lining','horsehair-canvas','buckram','sailcloth']);

type Category='all'|'wovens'|'knits'|'sheers'|'pile'|'coated'|'technical';
const CATEGORIES:readonly [Category,string][]=[
 ['all','All'],
 ['wovens','Wovens'],
 ['knits','Knits & Stretch'],
 ['sheers','Sheers & Lace'],
 ['pile','Pile & Fleece'],
 ['coated','Leather & Coated'],
 ['technical','Technical & Nonwoven'],
];

function fabricCategory(f:FabricArtifact):Exclude<Category,'all'>{
 const id=(f.id||'').toLowerCase();
 const weave=(f.weave||'woven').toLowerCase();
 if(weave==='lace'||weave==='net'||SHEER_IDS.has(id))return 'sheers';
 if(weave==='knit')return 'knits';
 if(weave==='pile')return 'pile';
 if(weave==='coated'||weave==='foam-backed')return 'coated';
 if(weave==='nonwoven'||weave==='textured'||weave==='varies'||TECHNICAL_IDS.has(id))return 'technical';
 return 'wovens';
}

function validPhoto(url?:string|null){
 if(!url)return FALLBACK;
 if(/^\/static\/fabric_photos\/[a-z0-9-]+\.webp$/.test(url))return url;
 if(/^\/api\/fabrics\/swatch\?/.test(url))return url;
 try{
  const parsed=new URL(url);
  return parsed.protocol==='https:'&&['upload.wikimedia.org','thumb.wikimedia.org'].includes(parsed.hostname)?url:FALLBACK;
 }catch{return FALLBACK;}
}

function safeLink(url?:string|null){if(!url)return undefined;try{return new URL(url).protocol==='https:'?url:undefined;}catch{return undefined;}}
type Photo=Pick<FabricArtifact,'image_url'|'image_is_placeholder'|'image_source'|'image_license'|'image_license_url'|'image_credit'>;

function usePhoto(fabric:FabricArtifact){
 const legacyId=fabric.source==='local'&&validPhoto(fabric.image_url)===FALLBACK?fabric.id:null;
 const [extra,setExtra]=useState<{id:string;photo:Photo}>();
 useEffect(()=>{
  if(!legacyId)return;
  const controller=new AbortController();
  void fetch('/api/fabrics/photo?q='+encodeURIComponent(legacyId),{signal:controller.signal})
   .then(async response=>{
    if(response.ok&&!controller.signal.aborted){
     const photo:Photo=await response.json();
     if(!controller.signal.aborted)setExtra({id:legacyId,photo});
    }
   }).catch(()=>{/* Keep fallback if saved guide photo is unavailable. */});
  return ()=>controller.abort();
 },[legacyId]);
 return extra&&extra.id===legacyId?{...fabric,...extra.photo}:fabric;
}

export function FabricThumbnail({fabric:source,className=''}:{fabric:FabricArtifact;className?:string}){
 const fabric=usePhoto(source);
 const photo=validPhoto(fabric.image_url);
 const [failedPhoto,setFailedPhoto]=useState<string>();
 const placeholder=failedPhoto===photo||photo===FALLBACK||!!fabric.image_is_placeholder;
 const fallbackSwatch=fabric.image_is_placeholder&&photo===FALLBACK?`/api/fabrics/swatch?name=${encodeURIComponent(fabric.name)}&weave=${encodeURIComponent(fabric.weave||'woven')}`:null;
 const src=fallbackSwatch??(placeholder?FALLBACK:photo);
 const showUnavailable=placeholder&&!fallbackSwatch;
 return <span className={`fabric-photo ${className}`}>
  <img src={src} alt={showUnavailable?'':`Reference photo for ${fabric.name}`}
   loading="lazy" decoding="async" referrerPolicy="no-referrer" onError={()=>setFailedPhoto(photo)}/>
  {showUnavailable&&<span className="photo-label">Photo unavailable</span>}
 </span>;
}

export function FabricGuidance({fabric:sourceFabric}:{fabric:FabricArtifact}){
 const fabric=usePhoto(sourceFabric);
 const photoSource=safeLink(fabric.image_source);
 const photoLicense=safeLink(fabric.image_license_url);
 const fields:[string,string[]][]=[
  ['Suggested needle family',[fabric.needle_family||'Check the needle guide for your fabric.']],
  ['Sewing tips',fabric.sewing_tips?.length?fabric.sewing_tips:[fabric.notes]],
  ['What to avoid',fabric.what_to_avoid?.length?fabric.what_to_avoid:[fabric.caution||'Try a scrap before sewing your garment.']],
  ['Best uses',fabric.best_uses?.length?fabric.best_uses:['Choose a project that matches your fabric’s weight, drape and stretch.']],
 ];
 return <><dl className="fabric-guidance">{fields.map(([label,values])=><div key={label}><dt>{label}</dt><dd>{values.length===1?<p>{values[0]}</p>:<ul>{values.map((v,i)=><li key={i}>{v}</li>)}</ul>}</dd></div>)}</dl>
  {fabric.source==='web'&&<p className="small">These are excerpts from online sewing references. Check their advice against your actual fabric.</p>}
  {fabric.sources?.length?<details className="fabric-sources"><summary>Read the sewing references</summary><ul>{fabric.sources.map((s,i)=>{const url=safeLink(s.url);return url?<li key={i}><a href={url} target="_blank" rel="noopener noreferrer">{new URL(url).hostname}</a><p className="small">{s.text}</p></li>:null;})}</ul></details>:null}
  {photoSource&&<p className="small">
   <a href={photoSource} target="_blank" rel="noopener noreferrer">Photo credit</a>
   {fabric.image_credit&&<> · {fabric.image_credit}</>}
   {fabric.image_license&&<> · {photoLicense?<a href={photoLicense} target="_blank" rel="noopener noreferrer">{fabric.image_license}</a>:fabric.image_license}</>}
   {fabric.source==='local'&&<> · Resized for display</>}
  </p>}
 </>;
}

function normalize(text:string){return text.toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();}

export function FabricSearch({selected,onSelect,onAsk,busy,onProjects}:{selected?:FabricArtifact;onSelect:(a:FabricArtifact)=>void;onAsk:(s:string)=>void;busy:boolean;onProjects:(fabric?:FabricArtifact)=>void}){
 const [catalogItems,setCatalogItems]=useState<FabricArtifact[]>([]);
 const [remoteItems,setRemoteItems]=useState<FabricArtifact[]|null>(null);
 const [customCreated,setCustomCreated]=useState<FabricArtifact[]>([]);
 const [query,setQuery]=useState('');
 const [category,setCategory]=useState<Category>('all');
 const [searching,setSearching]=useState(false);
 const [error,setError]=useState('');
 const [customOpen,setCustomOpen]=useState(false);
 const [customName,setCustomName]=useState('');
 const [customConstruction,setCustomConstruction]=useState('auto');
 const [customWeight,setCustomWeight]=useState('auto');
 const [customStretch,setCustomStretch]=useState('auto');
 const request=useRef<AbortController|null>(null);
 const searchSeq=useRef(0);
 const selectedRef=useRef(selected);
 const selectRef=useRef(onSelect);
 selectedRef.current=selected;
 selectRef.current=onSelect;

 useEffect(()=>{
  const c=new AbortController();
  fabricCatalog(c.signal).then(data=>{
   if(c.signal.aborted)return;
   setCatalogItems(data.items);
   if(!selectedRef.current&&data.items.length)selectRef.current(data.items[0]);
  }).catch(()=>{if(!c.signal.aborted)setError('Could not open the fabric library. Try searching or reloading.');});
  return ()=>{c.abort();request.current?.abort();};
 },[]);

 const trimmedQuery=query.trim();
 const filteredCatalog=useMemo(()=>{
  const q=normalize(trimmedQuery);
  const byCategory=category==='all'?catalogItems:catalogItems.filter(f=>fabricCategory(f)===category);
  if(!q)return byCategory;
  const tokens=q.split(' ').filter(Boolean);
  const scored:[number,FabricArtifact][]=[];
  for(const item of byCategory){
   const n=normalize(item.name);
   const hay=normalize(`${item.name} ${item.weave??''} ${item.needle_family??''} ${(item.best_uses??[]).join(' ')} ${item.notes}`);
   if(n===q)scored.push([4,item]);
   else if(n.startsWith(q))scored.push([3,item]);
   else if(n.includes(q))scored.push([2,item]);
   else if(tokens.every(t=>hay.includes(t)))scored.push([1,item]);
  }
  scored.sort((a,b)=>b[0]-a[0]||a[1].name.localeCompare(b[1].name));
  return scored.map(([,item])=>item);
 },[catalogItems,category,trimmedQuery]);

 // Instant custom synthesis whenever the user types an unlisted fabric name
 useEffect(()=>{
  const q=trimmedQuery;
  if(!q){
   request.current?.abort();
   setRemoteItems(null);
   setSearching(false);
   return;
  }
  const normQ=normalize(q);
  const hasExact=catalogItems.some(f=>normalize(f.name)===normQ||(f.id&&normalize(f.id)===normQ));
  if(hasExact){
   setRemoteItems(null);
   return;
  }
  const timer=window.setTimeout(()=>{
   const seq=++searchSeq.current;
   request.current?.abort();
   const c=new AbortController();
   request.current=c;
   searchFabrics(q,c.signal,false).then(data=>{
    if(!c.signal.aborted&&searchSeq.current===seq)setRemoteItems(data.items);
   }).catch(()=>{/* Keep instant local filtering if offline */});
  },140);
  return ()=>window.clearTimeout(timer);
 },[trimmedQuery,catalogItems]);

 async function search(e:FormEvent){
  e.preventDefault();
  const q=trimmedQuery;
  setError('');
  if(!q){
   request.current?.abort();
   setRemoteItems(null);
   setSearching(false);
   return;
  }
  const seq=++searchSeq.current;
  request.current?.abort();
  const c=new AbortController();
  request.current=c;
  setSearching(true);
  try{
   const data=await searchFabrics(q,c.signal,true);
   if(!c.signal.aborted&&searchSeq.current===seq)setRemoteItems(data.items);
  }catch{
   if(!c.signal.aborted&&searchSeq.current===seq)setError('Could not search right now. Your local matches and selected guide are still available.');
  }finally{
   if(!c.signal.aborted&&searchSeq.current===seq)setSearching(false);
  }
 }

 async function createCustom(e:FormEvent){
  e.preventDefault();
  const name=(customName.trim()||trimmedQuery).trim();
  if(!name)return;
  setError('');
  const seq=++searchSeq.current;
  request.current?.abort();
  const c=new AbortController();
  request.current=c;
  setSearching(true);
  try{
   const created=await analyzeFabric({
    name,
    construction:customConstruction==='auto'?undefined:customConstruction,
    weight:customWeight==='auto'?undefined:customWeight,
    stretch:customStretch==='auto'?undefined:customStretch,
   },c.signal);
   if(c.signal.aborted||searchSeq.current!==seq)return;
   setCustomCreated(prev=>[created,...prev.filter(x=>normalize(x.name)!==normalize(created.name))]);
   setQuery(created.name);
   setCategory('all');
   setCustomOpen(false);
   onSelect(created);
  }catch(err){
   if(!c.signal.aborted)setError(err instanceof Error?err.message:'Could not analyze this fabric.');
  }finally{
   if(!c.signal.aborted&&searchSeq.current===seq)setSearching(false);
  }
 }

 function clearSearch(){
  request.current?.abort();
  searchSeq.current++;
  setQuery('');
  setRemoteItems(null);
  setSearching(false);
  setError('');
 }

 const items=useMemo(()=>{
  const matchingCustom=trimmedQuery?customCreated.filter(c=>normalize(c.name).includes(normalize(trimmedQuery))):customCreated;
  const base=!trimmedQuery?filteredCatalog:remoteItems?[...remoteItems,...filteredCatalog]:filteredCatalog;
  const seen=new Set<string>();
  const merged:FabricArtifact[]=[];
  for(const item of [...matchingCustom,...base]){
   const key=normalize(item.name);
   if(seen.has(key))continue;
   seen.add(key);
   merged.push(item);
  }
  return merged;
 },[trimmedQuery,customCreated,remoteItems,filteredCatalog]);

 return <section className="department swatchbook-page" aria-label="Swatchbook workspace">
  <PageHeading kicker="Fabric reference library" title="Swatchbook"><span className="handwritten department-note">find the right fabric</span></PageHeading>
  <div className="swatchbook-layout">
   <section className="sample-book">
    <div className="sample-intro"><Art id="EA-05"/><div><h2>Fabric search</h2><p className="small">Browse {catalogItems.length||'180'} fabrics or enter any fabric name, fiber blend, or weight.</p></div></div>
    <form className="fabric-search-form" onSubmit={search}>
     <label className="sr-only" htmlFor="fabric-query">Search fabrics</label>
     <div className="fabric-input-wrap">
      <input id="fabric-query" placeholder="Try silk organza, 70/30 bamboo knit, or 14oz waxed canvas" value={query} maxLength={80} onChange={e=>setQuery(e.target.value)}/>
      {query&&<button type="button" className="fabric-clear-btn" aria-label="Clear fabric search" onClick={clearSearch}>×</button>}
     </div>
     <button type="submit" disabled={searching||busy}>{searching?'Searching…':'Search'}</button>
     <button type="button" className="secondary" aria-expanded={customOpen} onClick={()=>{setCustomOpen(o=>!o);if(!customName&&trimmedQuery)setCustomName(trimmedQuery);}}>Define any fabric</button>
    </form>
    {customOpen&&<form className="custom-fabric-panel" onSubmit={createCustom} aria-label="Custom fabric builder">
     <div className="custom-fabric-fields">
      <label>Fabric name or blend<input required maxLength={80} placeholder="e.g. 70/30 bamboo silk jersey" value={customName} onChange={e=>setCustomName(e.target.value)}/></label>
      <label>Construction<select value={customConstruction} onChange={e=>setCustomConstruction(e.target.value)}><option value="auto">Auto-detect</option><option value="woven">Woven</option><option value="knit">Knit / Stretch</option><option value="sheer">Sheer</option><option value="lace">Lace</option><option value="net">Mesh / Net</option><option value="pile">Pile / Fleece</option><option value="coated">Leather / Coated</option><option value="nonwoven">Nonwoven / Interfacing</option></select></label>
      <label>Weight<select value={customWeight} onChange={e=>setCustomWeight(e.target.value)}><option value="auto">Auto-detect</option><option value="ultralight">Ultralight (&lt;85 GSM)</option><option value="light">Light (85–150 GSM)</option><option value="medium">Medium (150–280 GSM)</option><option value="heavy">Heavy (280–400 GSM)</option><option value="extra_heavy">Extra Heavy (400+ GSM)</option></select></label>
      <label>Stretch<select value={customStretch} onChange={e=>setCustomStretch(e.target.value)}><option value="auto">Auto-detect</option><option value="none">No stretch</option><option value="moderate">Moderate (10–30%)</option><option value="high">High (30%+)</option></select></label>
     </div>
     <div className="actions"><button type="submit" disabled={searching||busy}>Create fabric guide</button><button type="button" className="secondary" onClick={()=>setCustomOpen(false)}>Close</button></div>
    </form>}
    <div className="fabric-filter-bar" role="group" aria-label="Fabric construction categories">
     {CATEGORIES.map(([key,label])=><button key={key} type="button" className="fabric-filter-pill" aria-pressed={category===key} onClick={()=>setCategory(key)}>{label}</button>)}
    </div>
    {error&&<p className="status error" role="alert">{error}</p>}
    <div className="polaroid-grid" aria-busy={searching}>
     {items.map(item=><button type="button" key={item.id||item.name} className="fabric-polaroid" aria-pressed={selected?.id?selected.id===item.id:selected?.name.toLowerCase()===item.name.toLowerCase()} aria-label={`Look up ${item.name.toLowerCase()}`} disabled={busy} onClick={()=>onSelect(item)}>
      <strong>{item.name}</strong>
      <FabricThumbnail fabric={item}/>
      <span className="small">{item.source==='web'?'Online guide':item.id?.startsWith('custom-')?'Custom guide':'Fabric guide'}</span>
     </button>)}
    </div>
    <div className="swatch-accents" aria-hidden="true"><Art id="TS-03"/><Art id="HA-09b"/><Art id="HA-08c"/><Art id="TS-08"/></div>
   </section>
   <section className="fabric-dossier">
    <header className="dossier-heading"><span className="eyebrow">Fabric guide</span><h2>{selected?.name||'Choose a fabric'}</h2><Art id="PE-04"/></header>
    <div className="dossier-body">
     {selected?<><FabricGuidance fabric={selected}/><div className="actions"><button disabled={busy} onClick={()=>onAsk(`Help me choose sewing settings for ${selected.name}. Ask about my fabric weight and stretch if needed.`)}>Ask Caliper</button><button disabled={busy} className="secondary" onClick={()=>onProjects(selected)}>Save with a project</button></div></>:<p>Pick a fabric to see needle choices and sewing tips.</p>}
     <Trim id="BE-01"/>
    </div>
   </section>
  </div>
 </section>;
}
