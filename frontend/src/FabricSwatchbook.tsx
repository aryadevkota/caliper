import {useEffect,useRef,useState} from 'react';
import type {FormEvent} from 'react';
import type {FabricProfile} from './types';
import {fabrics,searchFabrics} from './api';
import {Art,PageHeading,Trim} from './Editorial';

const FALLBACK='/static/redesign-art/TS-03.webp';

export function FabricSwatchbook({apiKey}:{apiKey:string}){
 const [items,setItems]=useState<FabricProfile[]>([]),[selected,setSelected]=useState<FabricProfile|null>(null),[query,setQuery]=useState(''),[busy,setBusy]=useState(true),[error,setError]=useState('');
 const request=useRef<AbortController|null>(null);
 useEffect(()=>{const c=new AbortController();request.current=c;fabrics(c.signal).then(found=>{setItems(found);setSelected(found[0]??null);}).catch(()=>setError('The fabric catalog could not be loaded.')).finally(()=>setBusy(false));return()=>c.abort();},[]);
 async function search(e:FormEvent){e.preventDefault();const term=query.trim();if(!term)return;request.current?.abort();const c=new AbortController();request.current=c;setBusy(true);setError('');try{const found=await searchFabrics(term,apiKey.trim(),c.signal);setItems(found);}catch(err){if(!c.signal.aborted)setError(err instanceof Error?err.message:'Search failed.');}finally{if(!c.signal.aborted)setBusy(false);}}
 return <section className="department swatchbook-page" aria-label="Swatchbook workspace">
  <PageHeading kicker="Textile guide & search" title="Swatchbook"><span className="handwritten department-note">find the right fabric</span></PageHeading>
  <div className="swatchbook-layout"><section className="sample-book"><div className="sample-intro"><Art id="EA-05"/><div><h2>Fabric search</h2><p className="small">Search and select a fabric to get guidance &amp; tips!</p></div></div>
   <form className="fabric-search" onSubmit={search} role="search"><label className="sr-only" htmlFor="fabric-search">Search fabric</label><input id="fabric-search" value={query} onChange={e=>setQuery(e.target.value)} placeholder="Try silk organza or scuba knit" maxLength={80}/><button type="submit" disabled={busy||!query.trim()}>{busy?'Searching…':'Search'}</button></form>
   {error&&<p className="status error" role="alert">{error}</p>}
   <div className="swatch-spread" aria-live="polite">{items.map(item=><button className={`sample-swatch polaroid ${selected?.id===item.id?'selected':''}`} key={item.id} type="button" aria-pressed={selected?.id===item.id} onClick={()=>setSelected(item)}><strong>{item.name}</strong><span className="sample-image"><img src={item.image_url} alt={`${item.name} fabric swatch`} onError={e=>{e.currentTarget.src=FALLBACK;}}/></span></button>)}</div>
  </section><section className="fabric-dossier"><header className="dossier-heading"><span className="eyebrow">Fabric guide</span><h2>{selected?.name??'Choose a fabric'}</h2><Art id="PE-04"/></header><div className="dossier-body">{selected?<div className="fabric-guide"><section><h3>Suggested needle family</h3><p>{selected.needle_family}</p></section><section><h3>Sewing tips</h3><ul>{selected.sewing_tips.map(x=><li key={x}>{x}</li>)}</ul></section><section><h3>What to avoid</h3><ul>{selected.what_to_avoid.map(x=><li key={x}>{x}</li>)}</ul></section><section><h3>Best uses</h3><ul>{selected.best_uses.map(x=><li key={x}>{x}</li>)}</ul></section></div>:<p>Select a swatch to open its fabric guide.</p>}<Trim id="BE-01"/></div></section></div>
 </section>;
}
