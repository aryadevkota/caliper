import {useEffect,useState} from 'react';
import type {FormEvent} from 'react';
import {draftGarment,garmentCatalog} from './api';
import type {Artifact,GarmentArtifact,GarmentCatalog,GarmentRequest} from './types';
import type {RunTool} from './Editorial';
import {download} from './pattern';
import fallback from './garment-catalog.json';

const SIZES=['XS','S','M','L','XL','2XL','3XL','Custom'];
const catalogFallback=fallback as unknown as GarmentCatalog;
export function GarmentForm({busy,onRun,selected}:{busy:boolean;onRun:RunTool;selected?:Artifact}){
 const [catalog,setCatalog]=useState<GarmentCatalog>(catalogFallback);
 const [notice,setNotice]=useState('');
 const old=selected?.kind==='garment'?selected:undefined;
 const [id,setId]=useState(old?.garment_id??'classic_crew_tshirt');
 const [size,setSize]=useState(old?.size_preset??'M');
 const [values,setValues]=useState<Record<string,string>>(()=>Object.fromEntries(Object.entries(old?.measurements_used_cm??catalogFallback.garments.find(g=>g.id==='classic_crew_tshirt')!.presets.M).map(([k,v])=>[k,String(v)])));
 const g=catalog.garments.find(g=>g.id===id)??catalog.garments[0];
 const [unit,setUnit]=useState<'cm'|'in'>('cm');
 const [submitted,setSubmitted]=useState(false);
 useEffect(()=>{const c=new AbortController();garmentCatalog(c.signal).then(data=>{if(data.garments.length)setCatalog(data);}).catch(()=>{if(!c.signal.aborted)setNotice('The garment list is available, but a connection is needed to draft.');});return()=>c.abort();},[]);
 useEffect(()=>{if(selected?.kind==='garment'){setId(selected.garment_id);setSize(selected.size_preset);setValues(Object.fromEntries(Object.entries(selected.measurements_used_cm).map(([k,v])=>[k,String(v)])));setUnit('cm');setSubmitted(false);}},[selected]);
 function preset(next:string,garment=g,units=unit){setSize(next);setSubmitted(false);if(next==='Custom')return;setValues(Object.fromEntries(Object.entries(garment.presets[next]).map(([k,v])=>[k,String(units==='cm'?v:Number((v/2.54).toFixed(3)))])));}
 function choose(next:string){const chosen=catalog.garments.find(g=>g.id===next);if(!chosen)return;setId(next);preset(size==='Custom'?'M':size,chosen);}
 function changeUnits(next:'cm'|'in'){if(next===unit)return;setUnit(next);setSubmitted(false);setValues(v=>Object.fromEntries(Object.entries(v).map(([k,x])=>[k,x.trim()===''?'':String(Number((Number(x)*(next==='in'?1/2.54:2.54)).toFixed(3)))])));}
 function submit(e:FormEvent){e.preventDefault();const factor=unit==='in'?2.54:1;const m=Object.fromEntries(g.required_fields.map(k=>[k,Number(values[k])*factor]));if(g.required_fields.some(k=>!values[k]?.trim()||!Number.isFinite(m[k])||m[k]<=0))return;const payload:GarmentRequest={garment_id:g.id,size_preset:size,custom_measurements_cm:m};setSubmitted(true);onRun(`Draft a ${g.label.toLowerCase()} from my measurements (${Object.entries(m).map(([k,v])=>`${catalog.measurement_labels[k]??k}: ${Number(v.toFixed(2))} cm`).join(', ')}).`,signal=>draftGarment(payload,signal));}
 return <section className="task-form garment-form" aria-label="Pattern measurements"><h3>Choose a garment and size</h3><form onSubmit={submit}>
 <label>Garment<select aria-label="Garment" value={g.id} disabled={busy} onChange={e=>choose(e.target.value)}>{[...new Set(catalog.garments.map(g=>g.category))].map(c=><optgroup key={c} label={c}>{catalog.garments.filter(g=>g.category===c).map(g=><option key={g.id} value={g.id}>{g.label}</option>)}</optgroup>)}</select></label>
 <div className="garment-sizes"><span className="eyebrow">Size starting point</span><div className="actions">{SIZES.map(s=><button key={s} type="button" className="secondary" aria-pressed={s===size} disabled={busy} onClick={()=>preset(s)}>{s}</button>)}</div><p className="small">Sizes are a starting point. Check each measurement against your body.</p></div>
 <label>Units<select aria-label="Units" value={unit} disabled={busy} onChange={e=>changeUnits(e.target.value as 'cm'|'in')}><option value="cm">Centimeters</option><option value="in">Inches</option></select></label>
 <div className="garment-fields">{g.required_fields.map(k=><label key={k}>{catalog.measurement_labels[k]??k}<input required type="number" step="any" min={unit==='cm'?2:0.78} max={unit==='cm'?250:98.43} value={values[k]??''} disabled={busy} onChange={e=>{setSize('Custom');setSubmitted(false);setValues(v=>({...v,[k]:e.target.value}));}}/></label>)}</div>
 <p className="small">Includes a 1.5 cm seam allowance where applicable. Check the finished pattern and make a practice garment first.</p>{notice&&<p className="small" role="status">{notice}</p>}{!submitted&&selected&&<p className="small">Select “Draft pattern pieces” to update the preview.</p>}
 <button type="submit" disabled={busy}>Draft pattern pieces</button></form></section>;
}

// Browser image mode does not execute SVG scripts. The downloaded SVG is
// additionally restricted to the tags and attributes emitted by our engine.
export function safePatternSVG(svg:string):string{
 const doc=new DOMParser().parseFromString(svg,'image/svg+xml');
 const tags=new Set(['svg','defs','marker','path','g','text','rect']);
 const attrs=new Set(['xmlns','width','height','viewBox','id','refX','refY','markerWidth','markerHeight','orient','d','fill','stroke','stroke-width','stroke-dasharray','transform','marker-start','marker-end','font-family','font-size','x','y']);
 if(doc.querySelector('parsererror')||doc.documentElement.localName!=='svg')throw Error('Invalid pattern image.');
 for(const el of Array.from(doc.querySelectorAll('*'))){if(!tags.has(el.localName)||el.namespaceURI!=='http://www.w3.org/2000/svg')throw Error('Invalid pattern image.');for(const a of Array.from(el.attributes)){if(!attrs.has(a.name)||(/url\s*\(/i.test(a.value)&&a.value!=='url(#arrow)'))throw Error('Invalid pattern image.');}}
 return new XMLSerializer().serializeToString(doc.documentElement);
}
export function GarmentPreview({a}:{a:GarmentArtifact}){
 const [review,setReview]=useState(false),[zoom,setZoom]=useState(1);
 let svg='';try{svg=safePatternSVG(a.svg);}catch{return <p role="alert">This pattern could not be displayed. Draft it again.</p>;}
 return <div className="garment-preview"><div className="pattern-controls"><label>Preview zoom<input type="range" min="1" max="3" step=".1" value={zoom} onChange={e=>setZoom(Number(e.target.value))}/></label><button className="secondary" onClick={()=>setZoom(1)}>Fit</button></div><div className="garment-canvas" tabIndex={0} aria-label="Scrollable pattern preview"><img style={{width:`${zoom*100}%`,maxWidth:'none'}} src={`data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`} alt={`Pattern pieces for ${a.name}, with grainlines and seam allowances`} data-testid="garment-svg"/></div><h4>Cut list</h4><ul className="cut-list">{a.cut_list.map((p,i)=><li key={i}><strong>{p.name} — {p.cut}</strong><small>{p.width_cm} × {p.height_cm} cm · {p.notes}</small></li>)}</ul><p className="small">Print at actual size (100%). Check the 1-inch square and make a practice garment to check the fit.</p><label className="check"><input type="checkbox" checked={review} onChange={e=>setReview(e.target.checked)}/> I checked measurements and allowances.</label><div className="actions"><button disabled={!review} onClick={()=>download(`caliper-${a.garment_id}.svg`,svg,'image/svg+xml')}>Download full-size SVG</button><button className="secondary" disabled={!review} onClick={()=>download(`caliper-${a.garment_id}.json`,JSON.stringify({garment:a.name,measurements:a.measurements_used_cm,cut_list:a.cut_list},null,2),'application/json')}>Download measurements</button></div></div>;
}
