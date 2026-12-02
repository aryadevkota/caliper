import { useEffect, useRef, useState } from 'react';
import type { CSSProperties, ReactNode } from 'react';
import type { Artifact, Dials, Machine, Palette, Proposal, Task, YardageRequest } from './types';
import type { Project } from './projects';
import { TaskForm } from './TaskForm';
import { ArtifactView } from './Artifacts';
import { FabricSearch, FabricThumbnail } from './FabricSearch';
import { GarmentForm } from './GarmentPanel';
import type { FabricArtifact } from './types';

export type Page = 'assistant' | NonNullable<Task> | 'projects';
export const pagePalettes: Record<Page, Palette> = {
  assistant: 'butterick', fabric: 'patchwork', pattern: 'cornflower', yardage: 'notions', projects: 'emerald',
};
export type RunTool = (description: string, work: (signal: AbortSignal) => Promise<Artifact>, yardageInput?: YardageRequest) => void;
const ASSET_FILES: Record<string, string> = {
  'BE-01': 'BE-01_Modular_Cross-Stitch_Border.png',
  'BE-02': 'BE-02_Ornamental_Blue_Trim.png',
  'BE-03': 'BE-03_Delicate_Lace_Strip.png',
  'BE-04': 'BE-04_Scalloped_Lace.png',
  'BE-05': 'BE-05_Looped_Seam_Stitching.png',
  'BE-06': 'BE-06_Pinking-Shear_Edge.png',
  'BE-07': 'BE-07_Frayed_Fabric_Edge.png',
  'BE-08': 'BE-08_Blanket-Stitch_Border.png',
  'BE-09': 'BE-09_Fine_Ornamental_Printed_Border.png',
  'BE-10': 'BE-10_Embroidered_Corner_Ornament.png',
  'EA-01': 'EA-01_Miniature_Embroidered_Fashion_Figures.png',
  'EA-02': 'EA-02_Botanical_Motifs.png',
  'EA-03': 'EA-03_Abstract_Organic_Embroidered_Shapes.png',
  'EA-04': 'EA-04_Geometric_Cross-Stitch_Emblems.png',
  'EA-05': 'EA-05_Ornamental_Embroidered_Flourishes.png',
  'EA-06': 'EA-06_Multicolored_Textile_Applique.png',
  'FD-01': 'FD-01_Editorial_stride.png',
  'FD-02': 'FD-02_Masculine_workwear.png',
  'FD-03': 'FD-03_Blue_blouse_burgundy_skirt.png',
  'FD-04': 'FD-04_Editorial_duo.png',
  'FD-05': 'FD-05_Full_length_dress_form.png',
  'FD-06': 'FD-06_Torso_dress_form.png',
  'FD-07': 'FD-07_Blouse.png',
  'FD-08': 'FD-08_Skirt.png',
  'FD-09': 'FD-09_Tailored_trousers.png',
  'FD-10': 'FD-10_Jacket.png',
  'FD-11': 'FD-11_Dress.png',
  'FD-12': 'FD-12_Paper_pattern_pieces.png',
  'FD-13': 'FD-13_Draped_fabric.png',
  'FD-14': 'FD-14_Vintage_sewing_machine.png',
  'FD-15': 'FD-15_Contemporary_sewing_machine.png',
  'HA-01': 'HA-01_Loose_Cobalt_Thread_Flourish.png',
  'HA-02': 'HA-02_Looping_Golden_Thread.png',
  'HA-03': 'HA-03_Coral_Thread_Flourish.png',
  'HA-04': 'HA-04_Measuring_Tape_Bow.png',
  'HA-05': 'HA-05_Zipper_and_Zipper_Pull.png',
  'HA-06': 'HA-06_Fabric_Ribbon.png',
  'HA-07': 'HA-07_Decorative_Garment_Buttons.png',
  'HA-07a': 'HA-07a_Button_Coral_Enamel_4Hole.png',
  'HA-07b': 'HA-07b_Button_Brushed_Brass_Shank.png',
  'HA-07c': 'HA-07c_Button_Tortoiseshell_Resin.png',
  'HA-07d': 'HA-07d_Button_Butter_Yellow_Fabric.png',
  'HA-07e': 'HA-07e_Button_Emerald_Geometric_2Hole.png',
  'HA-07f': 'HA-07f_Button_Cornflower_Pearlized.png',
  'HA-08': 'HA-08_Colorful_Fastening_Clips.png',
  'HA-08a': 'HA-08a_Clip_Sage_Green_Clamp.png',
  'HA-08b': 'HA-08b_Clip_Coral_Binder.png',
  'HA-08c': 'HA-08c_Clip_Butter_Yellow_PolkaDot.png',
  'HA-08d': 'HA-08d_Clip_Cobalt_Wide_Clamp.png',
  'HA-08e': 'HA-08e_Clip_Soft_Pink_Scalloped.png',
  'HA-08f': 'HA-08f_Clip_Brushed_Brass_Bulldog.png',
  'HA-09': 'HA-09_Patterned_Fabric_Strips.png',
  'HA-09a': 'HA-09a_Strip_Emerald_Tartan_Plaid.png',
  'HA-09b': 'HA-09b_Strip_Coral_Gingham_Check.png',
  'HA-09c': 'HA-09c_Strip_Cornflower_Ticking_Stripe.png',
  'HA-09d': 'HA-09d_Strip_Butter_Yellow_Windowpane.png',
  'HA-09e': 'HA-09e_Strip_Burgundy_Polka_Dot.png',
  'HA-09f': 'HA-09f_Strip_Geometric_Chevron_Weave.png',
  'HA-10': 'HA-10_Garment_Snap_Fasteners.png',
  'HA-11-faceplate': 'HA-11_Faceplate.png',
  'HA-11': 'HA-11_Mechanical_Thread_Tension_Dial.png',
  'HA-11-knob': 'HA-11_Rotating_Knob.png',
  'HA-12-faceplate': 'HA-12_Faceplate.png',
  'HA-12': 'HA-12_Mechanical_Stitch_Length_Dial.png',
  'HA-12-knob': 'HA-12_Rotating_Knob.png',
  'HA-13-faceplate': 'HA-13_Faceplate.png',
  'HA-13': 'HA-13_Mechanical_Stitch_Width_Dial.png',
  'HA-13-knob': 'HA-13_Rotating_Knob.png',
  'PE-01': 'PE-01_Fashion_Sewing_Pattern_Envelope.png',
  'PE-02': 'PE-02_Needle_Packaging.png',
  'PE-03': 'PE-03_Haberdashery_Packaging.png',
  'PE-04': 'PE-04_Decorative_Fabric_Label.png',
  'PE-05': 'PE-05_Dressmakers_Hanging_Tag.png',
  'PE-06': 'PE-06_Ornamental_Printed_Frame.png',
  'PE-07': 'PE-07_Sewing_Instruction_Slip.png',
  'PE-08': 'PE-08_Editorial_Fashion_Magazine_Composition.png',
  'PE-01-cropped': 'PE-01_Fashion_Sewing_Pattern_Envelope_transparent_cropped.png',
  'PE-02-cropped': 'PE-02_Needle_Packaging_transparent_cropped.png',
  'PE-03-cropped': 'PE-03_Haberdashery_Packaging_transparent_cropped.png',
  'PE-04-cropped': 'PE-04_Decorative_Fabric_Label_transparent_cropped.png',
  'PE-05-cropped': 'PE-05_Dressmakers_Hanging_Tag_transparent_cropped.png',
  'PE-06-cropped': 'PE-06_Ornamental_Printed_Frame_transparent_cropped.png',
  'PE-07-cropped': 'PE-07_Sewing_Instruction_Slip_transparent_cropped.png',
  'PE-08-cropped': 'PE-08_Editorial_Fashion_Magazine_Composition_transparent_cropped.png',
  'EA-figures-grid': 'Embroidered Fashion Figures Grid.png',
  'EA-collage': 'Embroidered Textile Collection Collage.png',
  'SN-01': 'SN-01_Dressmaking_Scissors.png',
  'SN-02': 'SN-02_Ornamental_Embroidery_Scissors.png',
  'SN-03': 'SN-03_Thread_Spool.png',
  'SN-04': 'SN-04_Pincushion.png',
  'SN-05': 'SN-05_Measuring_Tape.png',
  'SN-06': 'SN-06_Needle_and_Thread.png',
  'SN-07': 'SN-07_Thimble.png',
  'SN-08': 'SN-08_Seam_Ripper.png',
  'SN-09': 'SN-09_Button_Card.png',
  'SN-10': 'SN-10_Sewing_Machine_Bobbin.png',
  'SN-11': 'SN-11_Gold_Safety_Pin.png',
  'SN-12': 'SN-12_Binder_Clip.png',
  'SN-13': 'SN-13_Needle_Book.png',
  'TS-01': 'TS-01_Fine_Ribbed_Weave.png',
  'TS-02': 'TS-02_Cross_Stitch_Grid.png',
  'TS-03': 'TS-03_Multicolored_Plaid.png',
  'TS-04': 'TS-04_Fine_Ticking_Stripes.png',
  'TS-05': 'TS-05_Small_Scale_Gingham.png',
  'TS-06': 'TS-06_Stitched_Stripes_With_Dots.png',
  'TS-07': 'TS-07_Multicolor_Vertical_Stripes.png',
  'TS-08': 'TS-08_Undulating_Colorful_Bands.png',
  'TS-09': 'TS-09_Striped_Geometric_Composition.png',
  'TS-10': 'TS-10_Interlocking_Geometric_Repeat.png',
  'TS-11': 'TS-11_Repeating_Stitched_Arches.png',
  'TS-12': 'TS-12_Organic_Embroidered_Textile_Fields.png',
  'TS-13': 'TS-13_Polka_Dots.png',
  'TS-14': 'TS-14_Woven_Crosshatch.png',
  'TS-15': 'TS-15_Eclectic_Patchwork.png',
  'AssetsSVGs': 'AssetsSVGs.svg',
  'homeicon': 'homeicon.svg',
  'sewingmachinepic': 'sewingmachinepic.svg',
};
export const asset = (id: string) => `/assets/${ASSET_FILES[id] ?? `${id}.png`}`;
export const artwork = asset;
export function Art({ id, className = '', alt = '', eager = false }: { id: string; className?: string; alt?: string; eager?: boolean }) {
  return <img className={`atelier-art ${className}`} src={asset(id)} alt={alt} loading={eager ? 'eager' : 'lazy'} decoding="async" draggable={false} />;
}
const NAV: readonly [Page, string, string][] = [
  ['assistant', 'Home', 'homeicon'], ['projects', 'Saved Projects', 'PE-02-cropped'], ['pattern', 'Pattern Drafter', 'FD-12'],
  ['yardage', 'Yardage', 'SN-05'], ['fabric', 'Swatchbook', 'EA-06'],
];
export function Rail({ page, navigate, busy, children }: { page: Page; navigate: (p: Page) => void; busy: boolean; children: ReactNode }) {
  return <header className="atelier-rail">
    <button className="rail-brand" aria-label="Caliper logo — Home" onClick={() => navigate('assistant')} disabled={busy && page !== 'assistant'}>
      <img src="/assets/Logo/Caliper%20Logo.svg" alt="Caliper" width="160" height="76" />
      <span className="rail-kicker">Your sewing companion</span>
    </button>
    <nav aria-label="Atelier departments" className="rail-nav">
      {NAV.map(([key, label, id]) => <button key={key} className={`rail-item ${page === key ? 'is-current' : ''}`} type="button" aria-current={page === key ? 'page' : undefined} aria-label={label} disabled={busy && page !== key} onClick={() => navigate(key)}><span className={`rail-art-frame${id === 'homeicon' ? ' is-home' : ''}`}><Art id={id} eager /></span><span className="rail-label">{label}</span></button>)}
    </nav>
    <div className="rail-bottom">{children}<p className="handwritten rail-signoff">stitched with care</p></div>
  </header>;
}
export function Trim({ id = 'BE-02', className = '' }: { id?: string; className?: string }) {
  return <div className={`ornamental-trim ${className}`} aria-hidden="true" style={{ backgroundImage: `url("${artwork(id)}")` }} />;
}
export function PageHeading({ kicker, title, children }: { kicker: string; title: string; children?: ReactNode }) {
  return <header className="department-heading"><div><span className="eyebrow">{kicker}</span><h1>{title}</h1></div>{children}</header>;
}
export function ProjectFolio({ name, machine, proposal, artifacts, dials }: { name: string; machine?: Machine; proposal: Proposal | null; artifacts: Artifact[]; dials: Dials }) {
  const fabric = artifacts.find(a => a.kind === 'fabric');
  const pattern = artifacts.find(a => a.kind === 'pattern' || a.kind === 'garment');
  const estimate = artifacts.find(a => a.kind === 'yardage');
  return <section className="project-collage" aria-label="Current sewing context">
    <Art id="HA-02" className="collage-bg-thread" />
    <div className="project-brief"><Art id="HA-08f" className="folio-clip" /><div className="brief-title"><span className="eyebrow">On the cutting table</span><h3>{name.trim() || 'Plan your next statement piece'}</h3></div>
      <dl className="folio-facts"><dt>Machine</dt><dd>{machine ? `${machine.brand} ${machine.model_name}` : 'Choose your machine'}</dd>
        {fabric && <><dt>Fabric reference</dt><dd>{fabric.name}</dd></>}
        {pattern && <><dt>Draft</dt><dd>{pattern.name}</dd></>}
        {estimate?.meters != null && <><dt>Fabric estimate</dt><dd>{estimate.meters} m / {estimate.yards} yd</dd></>}
        <dt>Needle guidance</dt><dd>{proposal?.needle || 'Ask for a recommendation'}<Art id="SN-06" /></dd>
        <dt>Stitch guidance</dt><dd>{proposal ? `${proposal.stitch_type} · ${proposal.stitch_length.toFixed(1)} mm (recommended)` : `Your stitch length · ${dials.stitch_length.toFixed(1)} mm`}</dd></dl>
      <p className="small">Try these settings on a scrap of your fabric first.</p>
    </div>
    <div className="fashion-strip" aria-hidden="true"><Art id="TS-08" className="fashion-textile" /><Art id="FD-01" className="fashion-figure" /></div>
    <div className="scrap-note"><span className="handwritten">test on scrap first</span></div>
  </section>;
}
type ToolPageProps = { page: NonNullable<Task>; busy: boolean; canRun: boolean; status: string; error: string; artifacts: Artifact[]; onRun: RunTool; onAsk: (s: string) => void; onClose: () => void; onStop: () => void; yardageInput: YardageRequest | null; onProjects: (fabric?: FabricArtifact) => void; onFabricSelect: (a: FabricArtifact) => void; };
function ToolStatus({ busy, status, error, onStop }: { busy: boolean; status: string; error: string; onStop: () => void }) {
  return <div className="tool-status"><p className="small" role="status" data-testid="agent-status">{busy && <span className="thread-spinner" aria-hidden="true" />}{status}</p>{busy && <button type="button" onClick={onStop}>Stop request</button>}{error && <p role="alert" className="status error">{error}</p>}</div>;
}
function RectangularLayout({ request, result }: { request: YardageRequest | null; result: Artifact | undefined }) {
  if (result?.kind === 'yardage' && result.meters == null) return <p className="status warning">{result.notes} No cutting layout has been calculated.</p>;
  if (result?.kind === 'yardage' && !request) return <p className="small">Enter the piece measurements to see how they fit on the fabric.</p>;
  if (!request || result?.kind !== 'yardage') { return <div className="bolt-placeholder"><Art id="FD-12" /><div><h3>Plan before you cut</h3><p>Enter your piece measurements and fabric width to see how much fabric you may need.</p></div><Art id="SN-01" /></div>; }
  const factor = request.unit === 'in' ? 2.54 : 1;
  const w = request.pattern_width * factor, h = request.pattern_height * factor, fw = request.fabric_width * factor;
  const across = Math.floor(fw / w); if (across < 1) return <p>The piece does not fit the usable fabric width.</p>;
  const rows = Math.ceil(request.pieces / across), length = rows * h;
  const scale = Math.min(850 / length, 176 / fw), bw = length * scale, bh = fw * scale, x = 55 + (850 - bw) / 2, y = 15 + (176 - bh) / 2;
  return <><svg className="bolt-diagram" role="img" aria-label={`Schematic: ${request.pieces} identical pieces, ${rows} rows, ${Math.min(across, request.pieces)} pieces per row at most`} viewBox="0 0 960 235" data-testid="yardage-layout">
    <rect x={x} y={y} width={bw} height={bh} fill="var(--paper)" stroke="var(--ink)" strokeWidth="1.5" />
    {Array.from({ length: request.pieces }, (_, i) => <rect key={i} x={x + Math.floor(i / across) * h * scale} y={y + (i % across) * w * scale} width={h * scale} height={w * scale} fill="var(--surface-secondary)" stroke="var(--ink)" strokeWidth=".9" />)}
    <path d={`M${x} ${y - 4}h${bw} M${x - 5} ${y}v${bh}`} stroke="var(--marker)" fill="none" strokeDasharray="4 3" />
    <g fontSize="13" fill="var(--ink)" textAnchor="middle"><text x="480" y="216">{Number(length.toFixed(2))} cm estimated length · {request.pieces} pieces · no rotation</text><text x="480" y="232">Usable width: {Number(fw.toFixed(2))} cm · layout guide</text></g>
  </svg><p className="small">Based on the last submitted measurements. Excludes shrinkage, matching, additional pieces and cutting allowances not already included.</p></>;
}
export function ToolPage(props: ToolPageProps) {
  const { page, busy, canRun, artifacts, onRun, onAsk, onClose, onProjects, yardageInput } = props;
  const selected = artifacts.filter(a => a.kind === page || (page === 'pattern' && a.kind === 'garment')).at(-1);
  const form = <TaskForm key={page} task={page} busy={busy || !canRun} onRun={onRun} onClose={onClose} />;
  const result = selected ? <ArtifactView key={JSON.stringify(selected)} a={selected} onAsk={onAsk} disabled={busy} /> : null;
  if (page === 'fabric') return <FabricSearch selected={selected?.kind === 'fabric' ? selected : undefined} onSelect={props.onFabricSelect} onAsk={onAsk} busy={busy} onProjects={onProjects} />;
  if (page === 'pattern') return <section className="department pattern-page" aria-label="Pattern Drafter workspace">
    <section className="drafting-sheet"><PageHeading kicker="Make a pattern to your measurements" title="Pattern Drafter" />
      <div className="garment-workspace"><aside className="garment-sidebar"><GarmentForm busy={busy || !canRun} onRun={onRun} selected={selected} /><ToolStatus {...props} /></aside><div className="drafting-board">{result || <div className="draft-empty"><Art id="FD-12" /><h2>Make your own pattern</h2><p>Choose a garment and enter your measurements to see the pieces, cutting instructions and grainlines.</p></div>}</div></div>
      {selected && <button className="secondary" type="button" disabled={busy} onClick={() => onProjects()}>Save with a project</button>}
    </section>
  </section>;
  return <section className="department yardage-page" aria-label="Yardage workspace"><div className="ruler-strip" aria-hidden="true" /><PageHeading kicker="Tailor’s cutting & bolt calculator" title="Yardage"><Art id="HA-04" className="heading-art" /></PageHeading>
    <div className="yardage-upper"><section className="yardage-inputs"><div className="yardage-band"><span className="eyebrow">Piece & bolt measurements</span><Art id="HA-09b" /></div>{form}<ToolStatus {...props} /></section>
      <section className="yardage-result"><div className="yardage-band"><span className="eyebrow">Recommended fabric length</span></div><div className="yardage-result-inner"><Art id="HA-01" className="yardage-thread" />{result || <div className="estimate-empty"><span className="numeric">— <small>yd</small></span><p>Calculate an estimate using the measurements on the left.</p></div>}<p className="small">The estimate is conservative and does not include additional fabric for shrinkage or matching. Verify before buying or cutting.</p><button type="button" className="secondary" disabled={busy || !selected} onClick={() => onProjects()}>Save with a project</button></div></section></div>
    <section className="cutting-sheet"><header><span className="eyebrow">Visual cutting layout</span><span className="handwritten">check the grain</span></header><RectangularLayout request={yardageInput} result={selected} /><Trim id="BE-08" /></section><div className="ruler-strip bottom" aria-hidden="true" />
  </section>;
}

function ProjectDetails({ project, machines }: { project: Project; machines: Machine[] }) {
  const machine = machines.find(m => m.machine_id === project.machineId);
  const pat = project.artifacts.find(a => a.kind === 'pattern' || a.kind === 'garment'); const fab = project.artifacts.find(a => a.kind === 'fabric'); const yd = project.artifacts.find(a => a.kind === 'yardage');
  const stages: [string, boolean][] = [['Machine settings', !!project.settingsRecorded], ['Fabric guide', !!fab], ['Pattern drafted', !!pat], ['Yardage estimated', yd?.kind === 'yardage' && yd.meters != null]];
  return <><span className="eyebrow">Saved {new Date(project.updated).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' })}</span><h2>{project.name}</h2><div className="folder-context">{fab?.kind === 'fabric' ? <FabricThumbnail fabric={fab} /> : <Art id="PE-04" className="folder-placeholder" />}<div><p className="project-metadata">{machine ? `${machine.brand} ${machine.model_name}` : project.machineId}</p><p className="small">{fab?.name || 'No fabric selected'}</p>{pat && <p className="small">{pat.name}</p>}{yd?.meters != null && <p className="small">{yd.meters} m / {yd.yards} yd</p>}</div></div><ul className="folder-progress" aria-label="Project progress">{stages.map(([label, done]) => <li key={label} data-done={done}><span aria-hidden="true">{done ? '✓' : '○'}</span> {label}<span className="sr-only">{done ? ' saved' : ' not yet saved'}</span></li>)}</ul></>;
}
export function ProjectArchive({ projects, machines, activeProject, projectName, setProjectName, message, busy, canSave, pendingFabric, onSave, onNew, onOpen, onAttachFabric, onCancelPending, onDelete }: { projects: Project[]; machines: Machine[]; activeProject: string | null; projectName: string; setProjectName: (v: string) => void; message: string; busy: boolean; canSave: boolean; pendingFabric: FabricArtifact | null; onSave: () => void; onNew: () => void; onOpen: (p: Project, destination?: Page) => void; onAttachFabric: (p: Project) => void; onCancelPending: () => void; onDelete: (id: string) => void }) {
  const [selectedId, setSelectedId] = useState<string | null>(activeProject ?? projects[0]?.id ?? null);
  const boardRef = useRef<HTMLElement>(null);
  const [boardHeight, setBoardHeight] = useState(470);
  useEffect(() => {
    if (activeProject) setSelectedId(activeProject);
  }, [activeProject]);
  useEffect(() => {
    if (!pendingFabric) return;
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onCancelPending(); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [pendingFabric, onCancelPending]);
  useEffect(() => {
    const el = boardRef.current;
    if (!el) return;
    const update = () => setBoardHeight(Math.max(260, Math.round(el.getBoundingClientRect().height)));
    update();
    const ro = new ResizeObserver(update);
    ro.observe(el);
    return () => ro.disconnect();
  }, [projects.length, !!pendingFabric]);
  const featured = projects.find(p => p.id === selectedId) ?? projects.find(p => p.id === activeProject) ?? projects[0];
  const actions = (p: Project) => <div className="actions project-actions"><button type="button" disabled={busy} onClick={() => onOpen(p)}>Open in Assistant →</button>{p.artifacts.some(a => a.kind === 'pattern' || a.kind === 'garment') && <button type="button" className="secondary" disabled={busy} onClick={() => onOpen(p, 'pattern')}>View pattern</button>}<button type="button" className="secondary delete-project" aria-label={`Delete local project ${p.name}`} disabled={busy} onClick={() => onDelete(p.id)}>Delete</button></div>;
  return <section className={`department projects-page${pendingFabric ? ' is-picking' : ''}`} aria-label="Saved Projects workspace">
    <div className="projects-bg-pattern" aria-hidden="true">
      <div className="projects-bg-pattern-layer layer-base"/>
    </div>
    {pendingFabric && <div className="project-picker-backdrop" aria-hidden="true" onClick={onCancelPending} />}
    <header className="department-heading projects-department-heading">
      <div>
        <span className="eyebrow projects-kicker">Personal sewing archive</span>
        <div className="projects-title-swatch">
          <div className="projects-title-swatch-bg" aria-hidden="true">
            <img src={asset('AssetsSVGs')} alt="" decoding="async" draggable={false} />
          </div>
          <h1>Saved Projects</h1>
        </div>
      </div>
      <button type="button" className="new-project" disabled={busy} onClick={onNew}>+ New Project</button>
    </header>
    <form className="project-save-strip" onSubmit={e => { e.preventDefault(); onSave(); }}><div><span className="eyebrow">{activeProject ? 'Update active project' : 'Save your sewing work'}</span><label>Project name<input id="archive-project-name" maxLength={80} value={projectName} disabled={busy} required onChange={e => setProjectName(e.target.value)} /></label></div><button type="submit" disabled={busy || !canSave}>Save project</button><p className="small">Save your machine settings, fabric, pattern and yardage together. You can also save from Home. Your folders stay on this device.</p>{message && <p className="small project-message" role="status">{message}</p>}</form>
    <div className="project-archive-layout">
      <article className="featured-folio">
        <div className="folio-showcase">
          <Art id="PE-01-cropped" className="folio-figures" />
          <div className="folio-collage" aria-hidden="true">
            <Art id="SN-13" className="collage-item collage-needlebook" />
            <Art id="PE-07-cropped" className="collage-item collage-instruction" />
            <Art id="SN-04" className="collage-item collage-pincushion" />
            <Art id="SN-07" className="collage-item collage-thimble" />
          </div>
        </div>
        {featured ? <><ProjectDetails project={featured} machines={machines} />{actions(featured)}</> : <div className="archive-empty"><span className="eyebrow">Your personal collection</span><h2>Every collection begins somewhere.</h2><p>No saved projects yet. Give your current workspace a name above, then save it to keep your conversation, settings and tool results together.</p></div>}
      </article>
      <aside ref={boardRef} className={`projects-board${pendingFabric ? ' is-picking' : ''}`} aria-label="Your saved project tabs" style={{ '--board-h': `${boardHeight}px` } as CSSProperties}>
        <span className="board-trim board-trim-top" aria-hidden="true" />
        <span className="board-trim board-trim-right" aria-hidden="true" />
        <span className="board-trim board-trim-bottom" aria-hidden="true" />
        <span className="board-trim board-trim-left" aria-hidden="true" />
        <div className="projects-board-inner">
          {pendingFabric && <div className="projects-pick-banner" role="status"><span>Choose a project to save <strong>{pendingFabric.name}</strong></span><button type="button" className="projects-pick-cancel" onClick={onCancelPending}>Cancel</button></div>}
          {projects.length > 0 ? <ul className="project-tabs" aria-label="Saved projects">
            {projects.map(p => {
              const createdDate = new Date(p.created ?? p.updated).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
              const isSelected = p.id === featured?.id;
              return <li key={p.id} className={`project-tab${isSelected ? ' is-selected' : ''}`}>
                <button type="button" className="project-tab-select" aria-pressed={isSelected} onClick={() => { setSelectedId(p.id); if (pendingFabric) onAttachFabric(p); }}>
                  <span className="project-tab-name">{p.name}</span>
                  <span className="project-tab-date">Created {createdDate}</span>
                </button>
                <button type="button" className="project-tab-open" aria-label={`Open ${p.name} in Assistant`} disabled={busy} onClick={() => onOpen(p)}>Open →</button>
              </li>;
            })}
          </ul> : <div className="projects-board-empty">
            <p className="handwritten board-empty-title">collect what you create</p>
            <p className="board-empty-copy">Projects that you create will automatically show up here for you to revisit.</p>
            {pendingFabric && <button type="button" className="secondary projects-board-create" onClick={() => { onCancelPending(); window.setTimeout(() => document.getElementById('archive-project-name')?.focus(), 0); }}>Name a new project ↑</button>}
          </div>}
        </div>
      </aside>
    </div>
  </section>;
}
