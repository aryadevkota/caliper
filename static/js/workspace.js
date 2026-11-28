/* Functional components only. Visual design belongs in the existing stylesheet. */
const CaliperWorkspace = (() => {
  let generation=0;
  const root = () => document.getElementById('taskWorkspace');
  const el = (tag, text, parent) => { const n=document.createElement(tag); if(text!=null)n.textContent=text; if(parent)parent.append(n); return n; };
  const clear = () => {generation++;root()?.replaceChildren();};
  function button(parent, text, action) {const b=el('button',text,parent);b.type='button';b.addEventListener('click',action);return b;}
  function card(title, kind) {const c=el('section',null,root());c.className='workspace-component';c.dataset.kind=kind;el('h3',title,c);return c;}
  function artifact(a) {
    const c=card(a.name || 'Fabric estimate',a.kind);
    if(a.kind==='pattern') {
      const ns='http://www.w3.org/2000/svg';
      const svg=document.createElementNS(ns,'svg');
      const margin=8, side=2*a.cut_outer+2*margin, center=side/2;
      svg.setAttribute('xmlns',ns);svg.setAttribute('viewBox',`0 0 ${side} ${side}`);svg.setAttribute('width',`${side}cm`);svg.setAttribute('height',`${side}cm`);svg.setAttribute('role','img');svg.setAttribute('aria-label','Circle skirt panel with seam lines and cut lines');
      const start=-Math.PI/2-a.panel_angle/2, end=start+a.panel_angle;
      const point=(r,t)=>`${center+r*Math.cos(t)},${center+r*Math.sin(t)}`;
      const path=(ri,ro,s)=>{const i=Math.asin(s/ri),o=Math.asin(s/ro);return `M${point(ro,start-o)} A${ro},${ro} 0 ${a.panel_angle+2*o>Math.PI?1:0} 1 ${point(ro,end+o)} L${point(ri,end+i)} A${ri},${ri} 0 ${a.panel_angle+2*i>Math.PI?1:0} 0 ${point(ri,start-i)} Z`;};
      for(const [ri,ro,allowance,dash] of [[a.cut_inner,a.cut_outer,a.seam_allowance,'none'],[a.radius,a.outer_radius,0,'0.5 0.3']]){const p=document.createElementNS(ns,'path');p.setAttribute('d',path(ri,ro,allowance));p.setAttribute('fill','none');p.setAttribute('stroke','#000');p.setAttribute('stroke-width','0.04');p.setAttribute('stroke-dasharray',dash);svg.append(p);}
      const square=document.createElementNS(ns,'rect');for(const [k,v] of Object.entries({x:2,y:side-7,width:5,height:5,fill:'none',stroke:'#000','stroke-width':0.04}))square.setAttribute(k,v);svg.append(square);
      function label(x,y,text){const t=document.createElementNS(ns,'text');t.setAttribute('x',x);t.setAttribute('y',y);t.setAttribute('font-size','0.4');t.textContent=text;svg.append(t);}
      label(2,side-7.5,'5 cm scale check');label(2,side-1,'Cut 2 panels · solid cut line · dashed seam line');
      const grain=document.createElementNS(ns,'path');grain.setAttribute('d',`M${center} ${center-a.outer_radius+1} V${center-a.radius-1}`);grain.setAttribute('stroke','#000');grain.setAttribute('stroke-width','0.05');svg.append(grain);label(center+0.3,center-(a.radius+a.outer_radius)/2,'Grainline');
      const preview=svg.cloneNode(true);preview.removeAttribute('height');preview.setAttribute('width','100%');c.append(preview);
      el('p',`Waist radius ${a.radius.toFixed(2)} cm · hem radius ${a.outer_radius.toFixed(2)} cm · cut 2 panels.`,c);
      el('p','Solid cut line; dashed seam line. Print at actual size and measure the 5 cm square. Large-format SVG, not tiled PDF.',c);
      const review=el('label',null,c);const check=el('input',null,review);check.type='checkbox';review.append(document.createTextNode(' I checked my measurements and allowances.'));
      function download(name,content,type){const url=URL.createObjectURL(new Blob([content],{type}));const link=el('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
      const save=button(c,'Download drafting measurements',()=>download('caliper-pattern.json',JSON.stringify(a,null,2),'application/json'));
      const print=button(c,'Download full-size SVG',()=>download('caliper-pattern.svg',new XMLSerializer().serializeToString(svg),'image/svg+xml'));
      save.disabled=print.disabled=true;check.addEventListener('change',()=>{save.disabled=print.disabled=!check.checked;});
    } else if(a.kind==='fabric') {el('p',[a.weave,a.needle_family].filter(Boolean).join(' · '),c);} else if(a.kind==='yardage' && a.meters!=null) {el('p',`${a.meters} m / ${a.yards} yd`,c);}
    el('p',a.notes,c);if(a.caution)el('p',a.caution,c);
  }
  function render(data, apply, machine) {
    clear();for(const a of data.artifacts || [])artifact(a);
    if(!data.dials || data.machine_specs?.machine_id!==machine) return;
    const c=card('Review your proposed setup','setup');
    const d=data.dials;el('p',`Tension ${d.tension} · Length ${d.stitch_length} mm · Width ${d.stitch_width} mm`,c);el('p',[d.needle,d.foot,d.stitch_type].filter(Boolean).join(' · '),c);
    el('p','Confirm your machine, needle and foot. Switch off before changing the needle. Test on matching scrap before using your project fabric.',c);
    const status=el('p','Awaiting your review.',c);status.setAttribute('role','status');
    const confirm=button(c,'I reviewed and set these controls',()=>{apply(d);confirm.disabled=true;status.textContent='Settings recorded as user-reported. Test a scrap now.';for(const b of [good,bad])b.disabled=false;});
    const feedback=(text)=>{const input=document.getElementById('userInput');input.value=text;input.focus();};
    const good=button(c,'My test stitch looks good',()=>{status.textContent='Swatch test confirmed by you, not independently verified.';feedback('My sewing scrap test looks good with these settings.');});
    const bad=button(c,'Something still looks wrong',()=>feedback('My sewing scrap test still has a stitch defect. '));good.disabled=bad.disabled=true;
  }
  function form(){if(document.getElementById("btnSubmit").disabled)return;clear();const c=card('Pattern Drafter','measurements');const f=el('form',null,c);const fields={};for(const [key,label,value] of [['waist','Body waist',''],['length','Finished skirt length',''],['ease','Waist ease',''],['seam_allowance','Seam allowance',''],['hem_allowance','Hem allowance','']]){const l=el('label',label,f);const i=el('input',null,l);i.type='number';i.step='any';i.min='0';i.required=true;i.value=value;fields[key]=i;}
    for(const [key,opts] of [['unit',['cm','in']],['fullness',['quarter','half','full']]]){const l=el('label',key,f);const s=el('select',null,l);for(const v of opts){const o=el('option',v,s);o.value=v;}fields[key]=s;}
    const b=el('button','Preview draft',f);b.type='submit';const message=el('p','',f);message.setAttribute('role','status');f.addEventListener('submit',async e=>{e.preventDefault();b.disabled=true;const ticket=generation;try{const payload=Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,v.type==='number'?Number(v.value):v.value]));const r=await fetch('/api/pattern',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});const a=await r.json();if(!r.ok)throw Error('Check your measurements and allowances.');if(ticket!==generation)return;artifact(a);button(c,'Ask Caliper about this pattern',()=>{const input=document.getElementById('userInput');input.value=`Help me sew this ${a.name} pattern: waist ${a.waist} cm, finished length ${a.length} cm, ease ${a.ease} cm, seam allowance ${a.seam_allowance} cm, hem allowance ${a.hem_allowance} cm.`;input.focus();});}catch(err){message.textContent=err.message;}finally{b.disabled=false;}});
  }
  document.addEventListener('DOMContentLoaded',()=>{document.querySelectorAll('[data-prompt]').forEach(b=>b.addEventListener('click',()=>{const input=document.getElementById('userInput');input.value=b.dataset.prompt;input.focus();}));document.getElementById('openPatternForm').addEventListener('click',form);});
  return {clear,render};
})();
