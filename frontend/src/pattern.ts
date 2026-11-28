import type {PatternArtifact} from './types';
export function patternGeometry(a:PatternArtifact){
 const margin=8,side=2*a.cut_outer+2*margin,center=side/2,start=-Math.PI/2-a.panel_angle/2,end=start+a.panel_angle;
 function point(r:number,t:number){return `${center+r*Math.cos(t)},${center+r*Math.sin(t)}`;}
 function path(ri:number,ro:number,s:number){const i=Math.asin(s/ri),o=Math.asin(s/ro);return `M${point(ro,start-o)} A${ro},${ro} 0 ${a.panel_angle+2*o>Math.PI?1:0} 1 ${point(ro,end+o)} L${point(ri,end+i)} A${ri},${ri} 0 ${a.panel_angle+2*i>Math.PI?1:0} 0 ${point(ri,start-i)} Z`;}
 return {side,center,cut:path(a.cut_inner,a.cut_outer,a.seam_allowance),seam:path(a.radius,a.outer_radius,0),grain:`M${center} ${center-a.outer_radius+1} V${center-a.radius-1}`};
}
export function patternSVG(a:PatternArtifact){const g=patternGeometry(a);return `<svg xmlns="http://www.w3.org/2000/svg" width="${g.side}cm" height="${g.side}cm" viewBox="0 0 ${g.side} ${g.side}"><g stroke="#000" fill="none" stroke-width="0.04"><path d="${g.cut}"/><path d="${g.seam}" stroke-dasharray="0.5 0.3"/><path d="${g.grain}" stroke-width="0.05"/><rect x="2" y="${g.side-7}" width="5" height="5"/></g><g font-family="sans-serif" font-size="0.4" fill="#000"><text x="2" y="${g.side-7.5}">5 cm scale check</text><text x="2" y="${g.side-1}">Cut 2 panels · solid cut line · dashed seam line</text><text x="${g.center+.3}" y="${g.center-(a.radius+a.outer_radius)/2}">Grainline</text></g></svg>`;}
export function download(name:string,data:string,mime:string){const url=URL.createObjectURL(new Blob([data],{type:mime}));const link=document.createElement('a');link.href=url;link.download=name;link.click();window.setTimeout(()=>URL.revokeObjectURL(url),1000);}
