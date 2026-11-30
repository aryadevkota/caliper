export type Provider = 'auto' | 'gemini' | 'deterministic' | 'ollama' | 'llama3.1' | 'qwen2.5';
export type Turn = {role:'user'|'assistant'; content:string};
export type Dials = { tension:number; stitch_length:number; stitch_width:number };
export type Proposal = Dials & {needle:string; foot:string; stitch_type:string};
export type Safety = {severity:'UNVERIFIED'|'WARNING'|'CRITICAL';message:string};
export interface Machine {
  machine_id:string; brand:string; model_name:string; category:string; control_type:string;
  tension_min:number; tension_max:number; tension_default:number;
  stitch_length_min_mm:number; stitch_length_max_mm:number; stitch_width_min_mm:number; stitch_width_max_mm:number;
  needle_system:string; min_needle_size_eu:number; max_needle_size_eu:number; bobbin_system:string;
  bobbin_class:string; presser_foot_system:string; max_speed_spm:number;
}
export interface PatternArtifact {kind:'pattern'; name:string; unit:'cm'; waist:number; length:number; ease:number; radius:number; outer_radius:number; cut_inner:number; cut_outer:number; seam_allowance:number; hem_allowance:number; panel_angle:number; panels:2; notes:string}
export interface FabricArtifact {kind:'fabric'; name:string; weave?:string|null; needle_family?:string|null; notes:string; caution?:string|null}
export interface FabricProfile {id:string;name:string;image_url:string;needle_family:string;sewing_tips:string[];what_to_avoid:string[];best_uses:string[];source:string}
export interface GarmentMeta {id:string;label:string;category:string;required_fields:string[]}
export interface PatternCatalog {sizes:Record<string,Record<string,number>>;garments:GarmentMeta[]}
export interface GarmentDraft {svg:string;cut_list:{piece:string;instruction:string}[];measurements_used_cm:Record<string,number>;garment_id:string;label:string}
export interface YardageArtifact {kind:'yardage'; meters?:number|null; yards?:number|null; notes:string}
export type Artifact = PatternArtifact|FabricArtifact|YardageArtifact;
export type PatternRequest = {waist:number; length:number; ease:number; seam_allowance:number; hem_allowance:number; unit:'cm'|'in'; fullness:'quarter'|'half'|'full'};
export type YardageRequest = {pattern_width:number;pattern_height:number;fabric_width:number;pieces:number;unit:'cm'|'in'};
export type ToolState = 'running'|'completed'|'rejected'|'failed';
export type Activity = {step:number;tool_name:string;status:ToolState};
export interface AgentResult {final_answer:string; trace:Activity[]; dials:Proposal|null; safety:Safety; stopped_reason:string; machine_specs:Machine; provider:string; artifacts:Artifact[]}
export interface AgentRequest {message:string;machine_id:string;provider:Provider;api_key:string;history:Turn[];current_dials:Dials}
export type AgentEvent = {type:'status';message:string}|{type:'tool';tool:string;state:ToolState}|{type:'result';data:AgentResult}|{type:'error';message:string};
export type Palette = 'emerald'|'butterick'|'cornflower'|'notions'|'patchwork';
export type Task = 'pattern'|'yardage'|'fabric'|null;
