import type {Palette} from './types';
// Exact Caliper palette tokens. Department defaults are defined in Editorial.tsx.
export const paletteNames:Record<Palette,string>={emerald:'Embroidered Emerald',butterick:'October Butterick',cornflower:'Cornflower Embroidery',notions:'Chromatic Notions',patchwork:'Technicolor Patchwork'};
export const palettes:Record<Palette,readonly string[]>={
 emerald:['#17634D','#F3C2CE','#A9C59A','#F4C6D2','#192D29','#4E494D','#192D29','#F4C6D2','#192D29','#C6473D','#D8B65C','#94B7D0'],
 butterick:['#E86A51','#F6D5D8','#A8B8C9','#172B43','#172B43','#59434D','#172B43','#FFFFFF','#172B43','#E8BF55','#789481','#A83D4D'],
 cornflower:['#A9C6DC','#E9EFF5','#B1BB99','#243450','#243450','#46566D','#344C85','#FFFFFF','#344C85','#D89BAF','#C7AB66','#B94F45'],
 notions:['#DCEB69','#F8BCD8','#C3D9F2','#273A29','#273A29','#514554','#2356B8','#FFFFFF','#273A29','#E6443B','#F5AB36','#AC83D0','#268A64'],
 patchwork:['#354CB0','#F4D4E6','#F5D76D','#F5D76D','#24213F','#58465F','#24213F','#F5D76D','#24213F','#E43B60','#168B71','#FF7945','#B6D75C','#AD82D8','#66BFD2']
};
export function applyPalette(p:Palette){document.documentElement.dataset.palette=p;const keys=['background','surface','surface-secondary','text-on-background','ink','muted','action','action-text','border','accent-1','accent-2','accent-3','accent-4','accent-5','accent-6'];keys.forEach((key,i)=>{const val=palettes[p][i];if(val)document.documentElement.style.setProperty(`--${key}`,val);else document.documentElement.style.removeProperty(`--${key}`);});document.querySelector('meta[name="theme-color"]')?.setAttribute('content',palettes[p][0]);}
