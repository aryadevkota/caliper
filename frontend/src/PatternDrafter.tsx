import {useEffect,useMemo,useState} from 'react';
import type {FormEvent} from 'react';
import type {GarmentDraft,PatternCatalog} from './types';
import {draftGarment,patternCatalog} from './api';
import {PageHeading,Trim} from './Editorial';

const LABELS:Record<string,string>={bust:'Bust',waist:'Waist',hip:'Hip',shoulder:'Shoulder width',torso_len:'Shoulder to waist',inseam:'Inseam',arm_len:'Arm length'};

export function PatternDrafter(){
 const [catalog,setCatalog]=useState<PatternCatalog|null>(null),[garmentId,setGarmentId]=useState(''),[size,setSize]=useState('M'),[measurements,setMeasurements]=useState<Record<string,number>>({}),[draft,setDraft]=useState<GarmentDraft|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('');
 useEffect(()=>{const c=new AbortController();patternCatalog(c.signal).then(data=>{setCatalog(data);const first=data.garments[0];if(first){setGarmentId(first.id);setMeasurements({...data.sizes.M});}}).catch(()=>setError('The garment catalog could not be loaded.'));return()=>c.abort();},[]);
 const garment=useMemo(()=>catalog?.garments.find(g=>g.id===garmentId),[catalog,garmentId]);
 const grouped=useMemo(()=>{const groups=new Map<string,NonNullable<typeof catalog>['garments']>();for(const g of catalog?.garments??[])groups.set(g.category,[...(groups.get(g.category)??[]),g]);return [...groups];},[catalog]);
 function chooseSize(next:string){if(!catalog)return;setSize(next);if(next!=='Custom')setMeasurements({...catalog.sizes[next]});}
 function chooseGarment(id:string){setGarmentId(id);setDraft(null);setError('');}
 function edit(field:string,value:string){setSize('Custom');setMeasurements(m=>({...m,[field]:Number(value)}));}
 async function submit(e:FormEvent){e.preventDefault();if(!garment)return;setBusy(true);setError('');try{setDraft(await draftGarment({garment_id:garment.id,size_preset:size,custom_measurements_cm:Object.fromEntries(garment.required_fields.map(k=>[k,measurements[k]]))}));}catch(err){setError(err instanceof Error?err.message:'Pattern drafting failed.');}finally{setBusy(false);}}
 function download(){if(!draft)return;const blob=new Blob([draft.svg],{type:'image/svg+xml'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=`${draft.garment_id}-caliper-pattern.svg`;a.click();URL.revokeObjectURL(url);}
 return <section className="department pattern-page" aria-label="Pattern Drafter workspace"><section className="drafting-sheet"><Trim id="BE-09"/><PageHeading kicker="Parametric garment patterns" title="Pattern Drafter"><span className="technical-tag">45 garments · cm · 1.5 cm seam allowance</span></PageHeading>
  <div className="pattern-workspace"><form className="garment-form" onSubmit={submit}><label>Garment<select value={garmentId} onChange={e=>chooseGarment(e.target.value)}>{grouped.map(([category,items])=><optgroup key={category} label={category}>{items.map(g=><option key={g.id} value={g.id}>{g.label}</option>)}</optgroup>)}</select></label>
   <fieldset><legend>Size preset</legend><div className="size-pills">{[...Object.keys(catalog?.sizes??{}),'Custom'].map(s=><button className={size===s?'selected secondary':'secondary'} type="button" key={s} onClick={()=>chooseSize(s)}>{s}</button>)}</div></fieldset>
   <div className="measurement-grid">{garment?.required_fields.map(field=><label key={field}>{LABELS[field]??field}<span><input type="number" required min="20" max="250" step="0.1" value={measurements[field]??''} onChange={e=>edit(field,e.target.value)}/> cm</span></label>)}</div>
   <p className="small">Measure over the undergarments you plan to wear. Make a toile and check the 1-inch square before cutting project fabric.</p><button type="submit" disabled={busy||!garment}>{busy?'Drafting…':'Draft pattern pieces'}</button>{error&&<p className="status error" role="alert">{error}</p>}
  </form><div className="garment-canvas">{draft?<><div className="svg-scroll" dangerouslySetInnerHTML={{__html:draft.svg}}/><div className="cut-list"><div><h2>Cut list</h2><ul>{draft.cut_list.map((item,i)=><li key={`${item.piece}-${i}`}><strong>{item.piece}</strong> — {item.instruction}</li>)}</ul></div><button type="button" onClick={download}>Download .SVG</button></div></>:<div className="draft-empty"><h2>Choose a garment and size</h2><p>Caliper will draw smooth pattern pieces with seam allowances, grainlines, notches, fold markings, and cut counts.</p></div>}</div></div>
 </section></section>;
}
