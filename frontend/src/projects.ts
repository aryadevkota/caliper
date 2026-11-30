import type {Artifact,Dials,Palette,Turn,YardageRequest} from './types';
import {validArtifact} from './api';
export type Project={id:string;name:string;updated:string;machineId:string;dials:Dials;turns:Turn[];artifacts:Artifact[];palette?:Palette;yardageInput?:YardageRequest|null;settingsRecorded?:boolean};
const DB='caliper-local-v1',STORE='projects';
function openDB():Promise<IDBDatabase>{return new Promise((resolve,reject)=>{const r=indexedDB.open(DB,1);r.onupgradeneeded=()=>{if(!r.result.objectStoreNames.contains(STORE))r.result.createObjectStore(STORE,{keyPath:'id'});};r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(Error('Local project storage is unavailable.'));r.onblocked=()=>reject(Error('Close other Caliper tabs and try again.'));});}
async function transaction<T>(mode:IDBTransactionMode,fn:(s:IDBObjectStore)=>IDBRequest<T>):Promise<T>{const db=await openDB();try{return await new Promise((resolve,reject)=>{const tx=db.transaction(STORE,mode),req=fn(tx.objectStore(STORE));tx.oncomplete=()=>resolve(req.result);tx.onabort=tx.onerror=()=>reject(Error('Local project storage failed.'));});}finally{db.close();}}
function valid(p:Project){return !!p&&typeof p.id==='string'&&typeof p.name==='string'&&typeof p.machineId==='string'&&Array.isArray(p.turns)&&p.turns.every(t=>['user','assistant'].includes(t.role)&&typeof t.content==='string')&&Array.isArray(p.artifacts)&&p.artifacts.every(validArtifact)&&!!p.dials&&Object.values(p.dials).every(Number.isFinite)&&(p.palette===undefined||['emerald','butterick','cornflower','notions','patchwork'].includes(p.palette));}
export async function listProjects(){return (await transaction<Project[]>('readonly',s=>s.getAll())).filter(valid).sort((a,b)=>b.updated.localeCompare(a.updated));}
export async function saveProject(p:Project){await transaction('readwrite',s=>s.put(p));}
export async function deleteProject(id:string){await transaction('readwrite',s=>s.delete(id));}
