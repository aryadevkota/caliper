import {test,expect} from '@playwright/test';
import type {Page} from '@playwright/test';

async function start(page:Page){
  await page.route('https://fonts.googleapis.com/**',r=>r.abort());
  await page.route('https://fonts.gstatic.com/**',r=>r.abort());
  await page.goto('/');
  await expect(page.getByLabel('Current sewing machine')).toHaveValue('brother_sm3701');
}
async function palette(page:Page,hex:string){
  await expect.poll(()=>page.locator('html').evaluate(e=>getComputedStyle(e).getPropertyValue('--background').trim().toUpperCase())).toBe(hex);
}
async function visit(page:Page,name:string,hex:string){
  await page.getByRole('button',{name,exact:true}).click();
  await palette(page,hex);
  await expect(page.getByRole('button',{name,exact:true})).toHaveAttribute('aria-current','page');
}

test('five illustrated departments, real fabric reference and original dial layers',async({page})=>{
  await start(page);
  await palette(page,'#E86A51');
  for(const id of ['HA-11','HA-12','HA-13']){
    const wheel=page.locator(`svg[data-artwork="${id}"]`);
    await expect(wheel).toBeVisible();
    await expect(wheel.locator('image')).toHaveCount(2);
    for(const suffix of ['faceplate','knob']){
      const r=await page.request.get(`/static/redesign-art/${id}-${suffix}.webp`);
      expect(r.ok()).toBeTruthy();
      expect(r.headers()['content-type']).toContain('image/webp');
    }
  }
  const initial=await page.locator('svg[data-artwork="HA-12"] .dial-rotor').getAttribute('style');
  await page.getByRole('slider',{name:'Tension',exact:true}).focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.getByTestId('dial-tension')).toHaveText('4.1');
  expect(await page.locator('svg[data-artwork="HA-12"] .dial-rotor').getAttribute('style')).toBe(initial);
  await visit(page,'Swatchbook','#354CB0');
  await expect(page.getByRole('heading',{name:'Swatchbook',exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Look up twill',exact:true}).click();
  await expect(page.getByRole('heading',{name:'twill',exact:true,level:2})).toBeVisible();
  await expect(page.getByText('Universal or Jeans',{exact:true})).toBeVisible();
  await expect(page.getByText('Artwork is illustrative', {exact:false})).toBeVisible();
  await visit(page,'Pattern Drafter','#A9C6DC');
  await expect(page.getByRole('heading',{name:'Pattern Drafter',exact:true})).toBeVisible();
  await visit(page,'Yardage','#DCEB69');
  await expect(page.getByRole('heading',{name:'Yardage',exact:true})).toBeVisible();
  await visit(page,'Saved Projects','#17634D');
  await expect(page.getByText('No saved projects yet.',{exact:false})).toBeVisible();
  await visit(page,'Sewing Assistant','#E86A51');
  await expect(page.getByTestId('dial-tension')).toHaveText('4.1');
  await expect(page.getByRole('heading',{name:'twill',exact:true})).toBeVisible();
});

test('live yardage, measured cutting layout, local project archive and restored artifacts',async({page})=>{
  await start(page);
  await visit(page,'Pattern Drafter','#A9C6DC');
  for(const [label,value] of [['Body waist','72'],['Finished skirt length','60'],['Waist ease','2'],['Seam allowance','1.5'],['Hem allowance','2']]){
    await page.getByLabel(label,{exact:true}).fill(value);
  }
  await page.getByRole('button',{name:'Preview draft'}).click();
  await expect(page.getByRole('heading',{name:'Half circle skirt',exact:true})).toBeVisible();
  await expect(page.getByRole('button',{name:'Download full-size SVG'})).toBeDisabled();
  await visit(page,'Yardage','#DCEB69');
  for(const [label,value] of [['Pattern piece width','40'],['Pattern piece length','70'],['Usable fabric width','140'],['Identical pieces','4']]){
    await page.getByLabel(label,{exact:true}).fill(value);
  }
  await page.getByLabel('Dimensions include allowances; estimate without rotation.').check();
  await page.getByRole('button',{name:'Calculate estimate'}).click();
  await expect(page.getByText('1.4 meters',{exact:true})).toBeVisible();
  await expect(page.getByTestId('yardage-layout').locator('rect')).toHaveCount(5);
  await page.getByRole('button',{name:'Save with a project'}).click();
  await page.locator('#archive-project-name').fill('Editorial test project');
  await page.getByRole('button',{name:'Save project',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Editorial test project',exact:true})).toBeVisible();
  await page.reload();
  await expect(page.getByLabel('Current sewing machine')).toHaveValue('brother_sm3701');
  await visit(page,'Saved Projects','#17634D');
  await expect(page.getByRole('heading',{name:'Editorial test project',exact:true})).toBeVisible();
  await page.getByRole('button',{name:/Open in Assistant/}).click();
  await expect(page.getByRole('heading',{name:'Half circle skirt',exact:true})).toBeVisible();
  await expect(page.getByRole('button',{name:'Download full-size SVG'})).toBeDisabled();
  await expect(page.getByText('1.4 meters',{exact:true})).toBeVisible();
});

test('all five pages fit a narrow viewport with usable navigation',async({page})=>{
  await start(page);
  await page.setViewportSize({width:390,height:844});
  for(const [name,hex] of [['Swatchbook','#354CB0'],['Pattern Drafter','#A9C6DC'],['Yardage','#DCEB69'],['Saved Projects','#17634D'],['Sewing Assistant','#E86A51']]){
    await visit(page,name,hex);
    await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(392);
  }
});
