import {useId, useRef} from 'react';
import type {PointerEvent} from 'react';
let sound:AudioContext|undefined;
function clickTone(){try{sound??=new AudioContext();if(sound.state==='suspended')void sound.resume();const o=sound.createOscillator(),g=sound.createGain(),t=sound.currentTime;o.type='sine';o.frequency.setValueAtTime(920,t);o.frequency.exponentialRampToValueAtTime(640,t+.022);g.gain.setValueAtTime(.014,t);g.gain.exponentialRampToValueAtTime(.0001,t+.032);o.connect(g).connect(sound.destination);o.start(t);o.stop(t+.036);}catch{/* Audio is optional. */}}
export function Dial({label,value,min,max,unit='',onChange,disabled}:{label:string;value:number;min:number;max:number;unit?:string;onChange:(n:number)=>void;disabled:boolean}){
 const id=useId();const active=useRef(false);const art=label==='Tension'?'HA-11':label==='Stitch length'?'HA-12':'HA-13';const ratio=max>min?(value-min)/(max-min):0;
 function set(n:number){const next=Math.max(min,Math.min(max,Math.round(n*10)/10));if(next!==value){clickTone();onChange(next);}}
 function pointer(e:PointerEvent<SVGSVGElement>){const box=e.currentTarget.getBoundingClientRect();const x=e.clientX-(box.left+box.width/2),y=e.clientY-(box.top+box.height/2);const angle=Math.atan2(x,-y)*180/Math.PI;set(min+(Math.max(-135,Math.min(135,angle))+135)/270*(max-min));}
 return <div className="dial"><label htmlFor={id}>{label}</label><svg aria-hidden="true" className="dial-wheel" data-artwork={art} viewBox="0 0 110 110" onPointerDown={e=>{if(disabled||e.button!==0)return;active.current=true;e.currentTarget.setPointerCapture(e.pointerId);pointer(e);}} onPointerMove={e=>{if(active.current&&!disabled)pointer(e);}} onPointerUp={()=>{active.current=false;}} onPointerCancel={()=>{active.current=false;}} onLostPointerCapture={()=>{active.current=false;}}>
  <image href={`/static/redesign-art/${art}-faceplate.webp`} x="0" y="0" width="110" height="110"/>
  <g className="dial-rotor" style={{transform:`rotate(${-135+ratio*270}deg)`}}><image href={`/static/redesign-art/${art}-knob.webp`} x="0" y="0" width="110" height="110"/></g>
 </svg><output htmlFor={id} data-testid={`dial-${label.toLowerCase().replaceAll(' ','-')}`}>{value.toFixed(1)}{unit}</output><input id={id} type="range" min={min} max={max} step="0.1" value={value} disabled={disabled||max<=min} onChange={e=>set(Number(e.target.value))}/><small>{min}–{max}{unit}</small></div>;
}
