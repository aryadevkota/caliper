import type {ReactNode} from 'react';
import type {Artifact,Dials,Machine,Palette,Proposal,Task,YardageRequest} from './types';
import type {Project} from './projects';
import {TaskForm} from './TaskForm';
import {ArtifactView} from './Artifacts';
import {FabricSwatchbook} from './FabricSwatchbook';
import {PatternDrafter} from './PatternDrafter';

export type Page = 'assistant' | NonNullable<Task> | 'projects';
export const pagePalettes:Record<Page,Palette> = {
  assistant:'butterick', fabric:'patchwork', pattern:'cornflower', yardage:'notions', projects:'emerald',
};
export type RunTool = (description:string,work:(signal:AbortSignal)=>Promise<Artifact>,yardageInput?:YardageRequest)=>void;
export const artwork = (id:string) => `/static/redesign-art/${id}.webp`;
export function Art({id,className='',alt='',eager=false}:{id:string;className?:string;alt?:string;eager?:boolean}) {
  return <img className={`atelier-art ${className}`} src={artwork(id)} alt={alt} loading={eager?'eager':'lazy'} decoding="async" draggable={false}/>;
}
const NAV:readonly [Page,string,string,string][]=[
  ['projects','01','Saved Projects','FD-06'],['pattern','02','Pattern Drafter','FD-12'],
  ['yardage','03','Yardage','SN-05'],['fabric','04','Swatchbook','EA-06'],
];
export function Rail({page,navigate,busy,children}:{page:Page;navigate:(p:Page)=>void;busy:boolean;children:ReactNode}) {
  return <header className="atelier-rail">
    <button className="rail-brand" aria-label="Sewing Assistant" aria-current={page==='assistant'?'page':undefined} onClick={()=>navigate('assistant')} disabled={busy&&page!=='assistant'}>
      <img src="/assets/caliper_logo.svg" alt="Caliper" width="160" height="76"/>
      <span className="rail-home"><Art id="EA-01"/><span><span className="rail-kicker">Digital atelier</span><span className="rail-home-label">Home</span></span></span>
    </button>
    <nav aria-label="Atelier departments" className="rail-nav">
      {NAV.map(([key,n,label,id])=><button key={key} className={`rail-item ${page===key?'is-current':''}`} type="button" aria-current={page===key?'page':undefined} aria-label={label} disabled={busy&&page!==key} onClick={()=>navigate(key)}><Art id={id} eager/><span className="rail-label"><span className="rail-number" aria-hidden="true">{n}</span>{label}</span></button>)}
    </nav>
    <div className="rail-bottom">{children}<p className="handwritten rail-signoff">stitched with care</p></div>
  </header>;
}
export function Trim({id='BE-02',className=''}:{id?:string;className?:string}) {
  return <div className={`ornamental-trim ${className}`} aria-hidden="true" style={{backgroundImage:`url("${artwork(id)}")`}}/>;
}
export function PageHeading({kicker,title,children}:{kicker:string;title:string;children?:ReactNode}) {
  return <header className="department-heading"><div><span className="eyebrow">{kicker}</span><h1>{title}</h1></div>{children}</header>;
}
export function ProjectFolio({name,machine,proposal,artifacts,dials}:{name:string;machine?:Machine;proposal:Proposal|null;artifacts:Artifact[];dials:Dials}) {
  const fabric=artifacts.find(a=>a.kind==='fabric');
  const pattern=artifacts.find(a=>a.kind==='pattern');
  const estimate=artifacts.find(a=>a.kind==='yardage');
  return <section className="project-collage" aria-label="Current sewing context">
    <div className="project-brief"><Art id="HA-08f" className="folio-clip"/><div className="brief-title"><span className="eyebrow">On the cutting table</span><h3>{name.trim()||'Your next make'}</h3></div>
      <dl className="folio-facts"><dt>Machine</dt><dd>{machine?`${machine.brand} ${machine.model_name}`:'Choose your machine'}</dd>
      {fabric&&<><dt>Fabric reference</dt><dd>{fabric.name}</dd></>}
      {pattern&&<><dt>Draft</dt><dd>{pattern.name}</dd></>}
      {estimate?.meters!=null&&<><dt>Fabric estimate</dt><dd>{estimate.meters} m / {estimate.yards} yd</dd></>}
      <dt>Needle guidance</dt><dd>{proposal?.needle||'Ask for a recommendation'}<Art id="SN-06"/></dd>
      <dt>Stitch guidance</dt><dd>{proposal?`${proposal.stitch_type} · ${proposal.stitch_length.toFixed(1)} mm (recommended)`:`User-recorded length · ${dials.stitch_length.toFixed(1)} mm`}</dd></dl>
      <p className="small">Adjust the physical machine yourself. Review the setup and test on matching scrap.</p>
    </div>
    <div className="fashion-strip" aria-hidden="true"><Art id="TS-08" className="fashion-textile"/><Art id="FD-01" className="fashion-figure"/></div>
    <div className="scrap-note"><Art id="SN-11"/><span className="handwritten">test on scrap first</span><Art id="HA-02" className="scrap-thread"/></div>
  </section>;
}
type ToolPageProps={page:NonNullable<Task>;busy:boolean;canRun:boolean;status:string;error:string;artifacts:Artifact[];onRun:RunTool;onAsk:(s:string)=>void;onClose:()=>void;onStop:()=>void;yardageInput:YardageRequest|null;onProjects:()=>void;apiKey:string;};
function ToolStatus({busy,status,error,onStop}:{busy:boolean;status:string;error:string;onStop:()=>void}){
  return <div className="tool-status"><p className="small" role="status" data-testid="agent-status">{busy&&<span className="thread-spinner" aria-hidden="true"/>}{status}</p>{busy&&<button type="button" onClick={onStop}>Stop request</button>}{error&&<p role="alert" className="status error">{error}</p>}</div>;
}
function RectangularLayout({request,result}:{request:YardageRequest|null;result:Artifact|undefined}) {
  if(result?.kind==='yardage'&&result.meters==null)return <p className="status warning">{result.notes} No cutting layout has been calculated.</p>;
  if(result?.kind==='yardage'&&!request)return <p className="small">This estimate was restored or provided by the assistant. Recalculate from the measurements above to draw its rectangular layout.</p>;
  if(!request||result?.kind!=='yardage'){return <div className="bolt-placeholder"><Art id="FD-12"/><div><h3>Plan before you cut</h3><p>Enter your piece dimensions and usable fabric width to see a conservative rectangular cutting layout.</p></div><Art id="SN-01"/></div>;}
  const factor=request.unit==='in'?2.54:1;
  const w=request.pattern_width*factor,h=request.pattern_height*factor,fw=request.fabric_width*factor;
  const across=Math.floor(fw/w);if(across<1)return <p>The piece does not fit the usable fabric width.</p>;
  const rows=Math.ceil(request.pieces/across),length=rows*h;
  const scale=Math.min(850/length,176/fw),bw=length*scale,bh=fw*scale,x=55+(850-bw)/2,y=15+(176-bh)/2;
  return <><svg className="bolt-diagram" role="img" aria-label={`Schematic: ${request.pieces} identical pieces, ${rows} rows, ${Math.min(across,request.pieces)} pieces per row at most`} viewBox="0 0 960 235" data-testid="yardage-layout">
    <rect x={x} y={y} width={bw} height={bh} fill="var(--paper)" stroke="var(--ink)" strokeWidth="1.5"/>
    {Array.from({length:request.pieces},(_,i)=><rect key={i} x={x+Math.floor(i/across)*h*scale} y={y+(i%across)*w*scale} width={h*scale} height={w*scale} fill="var(--surface-secondary)" stroke="var(--ink)" strokeWidth=".9"/>)}
    <path d={`M${x} ${y-4}h${bw} M${x-5} ${y}v${bh}`} stroke="var(--marker)" fill="none" strokeDasharray="4 3"/>
    <g fontSize="13" fill="var(--ink)" textAnchor="middle"><text x="480" y="216">{Number(length.toFixed(2))} cm estimated length · {request.pieces} pieces · no rotation</text><text x="480" y="232">Usable width: {Number(fw.toFixed(2))} cm · schematic, not a printable pattern</text></g>
  </svg><p className="small">Based on the last submitted measurements. Excludes shrinkage, matching, additional pieces and cutting allowances not already included.</p></>;
}
export function ToolPage(props:ToolPageProps){
  const {page,busy,canRun,artifacts,onRun,onAsk,onClose,onProjects,yardageInput}=props;
  if(page==='fabric')return <FabricSwatchbook apiKey={props.apiKey}/>;
  if(page==='pattern')return <PatternDrafter/>;
  const selected=artifacts.filter(a=>a.kind===page).at(-1);
  const form=<TaskForm key={page} task={page} busy={busy||!canRun} onRun={onRun} onClose={onClose}/>;
  const result=selected?<ArtifactView key={JSON.stringify(selected)} a={selected} onAsk={onAsk} disabled={busy}/>:null;
  return <section className="department yardage-page" aria-label="Yardage workspace"><div className="ruler-strip" aria-hidden="true"/><PageHeading kicker="Tailor’s cutting & bolt calculator" title="Yardage"><Art id="HA-04" className="heading-art"/></PageHeading>
    <div className="yardage-upper"><section className="yardage-inputs"><div className="yardage-band"><span className="eyebrow">Piece & bolt measurements</span><Art id="HA-09b"/></div>{form}<ToolStatus {...props}/></section>
      <section className="yardage-result"><div className="yardage-band"><span className="eyebrow">Recommended fabric length</span></div><div className="yardage-result-inner"><Art id="HA-01" className="yardage-thread"/>{result||<div className="estimate-empty"><span className="numeric">— <small>yd</small></span><p>Calculate an estimate using the measurements on the left.</p></div>}<p className="small">The estimate is conservative and does not include additional fabric for shrinkage or matching. Verify before buying or cutting.</p><button type="button" className="secondary" disabled={busy||!selected} onClick={onProjects}>Save with a project</button></div></section></div>
    <section className="cutting-sheet"><header><span className="eyebrow">Visual cutting layout</span><span className="handwritten">check the grain</span></header><RectangularLayout request={yardageInput} result={selected}/><Trim id="BE-08"/></section><div className="ruler-strip bottom" aria-hidden="true"/>
  </section>;
}

function ProjectDetails({project,machines}:{project:Project;machines:Machine[]}){
  const machine=machines.find(m=>m.machine_id===project.machineId);
  const last=project.turns.filter(t=>t.role==='user').at(-1);
  const pat=project.artifacts.find(a=>a.kind==='pattern');const fab=project.artifacts.find(a=>a.kind==='fabric');const yd=project.artifacts.find(a=>a.kind==='yardage');
  const steps=[['Machine',true],['Fabric',!!fab],['Pattern',!!pat],['Yardage',yd?.meters!=null]] as const;
  return <><span className="eyebrow">Saved · {new Date(project.updated).toLocaleDateString(undefined,{year:'numeric',month:'short',day:'numeric'})}</span><h2>{project.name}</h2><p className="project-metadata">{machine?`${machine.brand} ${machine.model_name}`:project.machineId}{fab?` · ${fab.name}`:''}</p><div className="project-progress" aria-label="Project completion">{steps.map(([label,done])=><span className={done?'done':''} key={label}>{done?'✓':'○'} {label}</span>)}</div>{last&&<p className="project-excerpt">{last.content.length>180?`${last.content.slice(0,177)}…`:last.content}</p>}</>;
}
export function ProjectArchive({projects,machines,activeProject,projectName,setProjectName,message,busy,canSave,onSave,onNew,onOpen,onDelete}:{projects:Project[];machines:Machine[];activeProject:string|null;projectName:string;setProjectName:(v:string)=>void;message:string;busy:boolean;canSave:boolean;onSave:()=>void;onNew:()=>void;onOpen:(p:Project,destination?:Page)=>void;onDelete:(id:string)=>void}){
  const featured=projects[0],others=projects.slice(1);
  const actions=(p:Project)=><div className="actions project-actions"><button type="button" disabled={busy} onClick={()=>onOpen(p)}>Load full project →</button>{p.artifacts.some(a=>a.kind==='pattern')&&<button type="button" className="secondary" disabled={busy} onClick={()=>onOpen(p,'pattern')}>Pattern drafter</button>}{p.artifacts.some(a=>a.kind==='fabric')&&<button type="button" className="secondary" disabled={busy} onClick={()=>onOpen(p,'fabric')}>Swatchbook</button>}<button type="button" className="secondary delete-project" aria-label={`Delete local project ${p.name}`} disabled={busy} onClick={()=>onDelete(p.id)}>Delete</button></div>;
  return <section className="department projects-page" aria-label="Saved Projects workspace">
    <PageHeading kicker="Personal sewing archive" title="Saved Projects"><button type="button" className="new-project" disabled={busy} onClick={onNew}>+ New Project</button></PageHeading>
    <form className="project-save-strip" onSubmit={e=>{e.preventDefault();onSave();}}><div><span className="eyebrow">{activeProject?'Update garment folder':'Save the current workbench'}</span><label>Project name<input id="archive-project-name" maxLength={80} value={projectName} disabled={busy} required onChange={e=>setProjectName(e.target.value)}/></label></div><button type="submit" disabled={busy||!canSave}>Save garment folder</button><p className="small">Saving gathers the selected machine, dial notes, conversation, fabric guide, pattern, and yardage into one folder. You can also save from Quick Projects on Home.</p>{message&&<p className="small project-message" role="status">{message}</p>}</form>
    <div className="project-archive-layout"><article className="featured-folio"><Art id="HA-08b" className="feature-clip"/><div className="envelope-composition"><Art id="PE-01" className="pattern-envelope"/><div><Art id="PE-05" className="hanging-tag"/><Art id="HA-09a" className="fabric-strip"/><span className="handwritten">made by you</span></div></div>{featured?<><ProjectDetails project={featured} machines={machines}/>{actions(featured)}</>:<div className="archive-empty"><span className="eyebrow">Your personal collection</span><h2>Every make begins somewhere.</h2><p>No saved projects yet. Give your current workspace a name above, then save it to keep your conversation, settings and tool results together.</p></div>}</article>
      <div className="secondary-projects">{others.map((p,i)=><article key={p.id} className={`archive-project archive-tone-${i%3}`}><div className="archive-illustration"><Art id={['FD-03','FD-02','FD-04'][i%3]}/><Art id={['HA-07c','HA-07b','SN-07'][i%3]} className="archive-fastener"/></div><div className="archive-project-copy"><ProjectDetails project={p} machines={machines}/>{actions(p)}</div></article>)}{others.length===0&&<aside className="archive-note"><Art id="PE-06"/><h2>A little room for your next idea</h2><p className="handwritten">collect what you create</p><Art id="EA-02" className="archive-embroidery"/></aside>}</div></div>
  </section>;
}
