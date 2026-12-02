import {test,expect} from '@playwright/test';
import type {Page} from '@playwright/test';

async function start(page:Page){
  await page.route('https://fonts.googleapis.com/**',r=>r.abort());
  await page.route('https://fonts.gstatic.com/**',r=>r.abort());
  await page.route('**/api/fabrics/photo?*',r=>r.fulfill({json:{image_is_placeholder:true}}));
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
  const logo=page.locator('header.atelier-rail .rail-brand img');
  await expect(logo).toHaveAttribute('src','/assets/Logo/Caliper%20Logo.svg');
  await expect.poll(()=>logo.evaluate((img:HTMLImageElement)=>img.complete&&img.naturalWidth>0)).toBe(true);
  for(const id of ['HA-11','HA-12','HA-13']){
    const wheel=page.locator(`svg[data-artwork="${id}"]`);
    await expect(wheel).toBeVisible();
    await expect(wheel.locator('image')).toHaveCount(2);
    for(const suffix of ['Faceplate','Rotating_Knob']){
      const r=await page.request.get(`/assets/${id}_${suffix}.png`);
      expect(r.ok()).toBeTruthy();
      expect(r.headers()['content-type']).toContain('image/png');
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
  await expect(page.getByRole('heading',{name:'Twill',exact:true,level:2})).toBeVisible();
  await expect(page.getByText('Universal or Jeans',{exact:true})).toBeVisible();
  await expect(page.getByText('Suggested needle family',{exact:true})).toBeVisible();await expect(page.getByText('Best uses',{exact:true})).toBeVisible();
  await visit(page,'Pattern Drafter','#A9C6DC');
  await expect(page.getByRole('heading',{name:'Pattern Drafter',exact:true})).toBeVisible();
  await visit(page,'Yardage','#DCEB69');
  await expect(page.getByRole('heading',{name:'Yardage',exact:true})).toBeVisible();
  await visit(page,'Saved Projects','#17634D');
  await expect(page.getByText('No saved projects yet.',{exact:false})).toBeVisible();
  await expect(page.getByText('collect what you create',{exact:true})).toBeVisible();
  await expect(page.getByText('Projects that you create will automatically show up here for you to revisit.',{exact:true})).toBeVisible();
  await expect.poll(()=>page.locator('.projects-bg-pattern-layer.layer-base').evaluate(el=>{const s=getComputedStyle(el);return `${s.opacity}:${s.backgroundImage}`;})).toContain('1:url(');
  await expect.poll(()=>page.locator('.projects-bg-pattern-layer.layer-base').evaluate(el=>getComputedStyle(el).backgroundImage)).toContain('Caliper_Embroidered_Figures_Pattern_8_Columns.png');
  await visit(page,'Home','#E86A51');
  await expect(page.getByTestId('dial-tension')).toHaveText('4.1');
  await expect(page.locator('.worktable .artifact')).toHaveCount(0);
  await expect(page.getByRole('heading',{name:'Want to chat about a specific project?',exact:true})).toBeVisible();
  await expect(page.getByLabel('Select a project',{exact:true})).toHaveValue('');
});

test('live yardage, measured cutting layout, local project archive and restored artifacts',async({page})=>{
  await start(page);
  await visit(page,'Pattern Drafter','#A9C6DC');
  await page.getByLabel('Garment',{exact:true}).selectOption('half_circle_skirt');
  await expect(page.getByLabel('Bust / chest',{exact:true})).toHaveCount(0);
  await page.getByRole('button',{name:'Draft pattern pieces'}).click();
  await expect(page.getByRole('heading',{name:'Half-circle skirt',exact:true})).toBeVisible();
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
  await expect(page.getByRole('heading',{name:'Editorial test project',exact:true,level:2})).toBeVisible();
  await page.reload();
  await expect(page.getByLabel('Current sewing machine')).toHaveValue('brother_sm3701');
  await visit(page,'Saved Projects','#17634D');
  await expect(page.getByRole('heading',{name:'Editorial test project',exact:true,level:2})).toBeVisible();
  await expect(page.locator('.project-tab-name',{hasText:'Editorial test project'})).toBeVisible();
  await expect(page.locator('.project-tab-date').first()).toContainText('Created ');
  await page.locator('.featured-folio').getByRole('button',{name:/Open in Assistant/}).click();
  await expect(page.getByRole('heading',{name:'Editorial test project',exact:true,level:2})).toBeVisible();
  await expect(page.getByLabel('Select a project',{exact:true})).not.toHaveValue('');
  await expect(page.locator('.worktable .artifact')).toHaveCount(0);
  await expect(page.locator('.project-brief')).toContainText('Half-circle skirt');
  await expect(page.locator('.project-brief')).toContainText('1.4 m');
  await visit(page,'Pattern Drafter','#A9C6DC');
  await expect(page.getByRole('heading',{name:'Half-circle skirt',exact:true})).toBeVisible();
  await expect(page.getByRole('button',{name:'Download full-size SVG'})).toBeDisabled();
  await visit(page,'Yardage','#DCEB69');
  await expect(page.getByText('1.4 meters',{exact:true})).toBeVisible();
});

test('all five pages fit a narrow viewport with usable navigation',async({page})=>{
  await start(page);
  await page.setViewportSize({width:390,height:844});
  for(const [name,hex] of [['Swatchbook','#354CB0'],['Pattern Drafter','#A9C6DC'],['Yardage','#DCEB69'],['Saved Projects','#17634D'],['Home','#E86A51']]){
    await visit(page,name,hex);
    await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(392);
  }
});

test('fabric search retains the selected guide, supports category filtering and custom fabrics without a status bar',async({page})=>{
  await start(page);
  await visit(page,'Swatchbook','#354CB0');
  await expect(page.locator('.sample-book p[role="status"]')).toHaveCount(0);
  await expect.poll(()=>page.locator('.fabric-dossier').evaluate(el=>getComputedStyle(el).position)).toBe('sticky');
  await page.getByRole('button',{name:'Knits & Stretch',exact:true}).click();
  await expect(page.getByRole('button',{name:'Look up scuba knit'})).toBeVisible();
  await page.getByRole('button',{name:'All',exact:true}).click();
  await page.getByRole('button',{name:'Look up twill',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Twill',exact:true,level:2})).toBeVisible();
  await page.route('**/api/fabrics/search?*',r=>r.fulfill({json:{items:[{kind:'fabric',id:'web-scuba-knit',name:'Scuba Knit',notes:'Test on scrap.',needle_family:'Ballpoint',sewing_tips:['Use a stretch stitch.'],what_to_avoid:['Avoid pulling.'],best_uses:['Dresses'],source:'web',image_is_placeholder:true,sources:[{text:'Scuba knit sewing guide.',url:'https://example.org/guide'}]}]}}));
  await page.getByLabel('Search fabrics').fill('scuba knit');await page.getByRole('button',{name:'Search',exact:true}).click();
  await expect(page.getByRole('button',{name:'Look up scuba knit'})).toBeVisible();
  await expect(page.getByRole('heading',{name:'Twill',exact:true,level:2})).toBeVisible();
  await page.getByRole('button',{name:'Look up scuba knit'}).click();
  await expect(page.getByRole('heading',{name:'Scuba Knit',exact:true,level:2})).toBeVisible();
  for(const text of ['Ballpoint','Use a stretch stitch.','Avoid pulling.','Dresses'])await expect(page.getByText(text,{exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Clear fabric search'}).click();
  await expect(page.getByLabel('Search fabrics')).toHaveValue('');
  await page.getByRole('button',{name:'Define any fabric'}).click();
  await page.getByLabel('Fabric name or blend').fill('70/30 bamboo silk jersey');
  await page.getByRole('button',{name:'Create fabric guide'}).click();
  await expect(page.getByRole('heading',{name:'70/30 Bamboo Silk Jersey',exact:true,level:2})).toBeVisible();
  await expect(page.getByText('Stretch or Ballpoint',{exact:false})).toBeVisible();
});

test('garment choices, dynamic fields and preset changes produce an exportable pattern',async({page})=>{
  await start(page);await visit(page,'Pattern Drafter','#A9C6DC');
  const garment=page.getByLabel('Garment',{exact:true});expect(await garment.locator('option').count()).toBeGreaterThanOrEqual(40);
  await garment.selectOption('high_cut_brief');await expect(page.getByLabel('Bust / chest',{exact:true})).toHaveCount(0);
  await expect(page.getByLabel('Waist',{exact:true})).toHaveValue('75');await page.getByRole('button',{name:'XL',exact:true}).click();await expect(page.getByLabel('Waist',{exact:true})).toHaveValue('90');
  await page.getByLabel('Waist',{exact:true}).fill('92');await expect(page.getByRole('button',{name:'Custom',exact:true})).toHaveAttribute('aria-pressed','true');
  await page.getByRole('button',{name:'Draft pattern pieces'}).click();await expect(page.getByTestId('garment-svg')).toBeVisible();
  await expect(page.getByText('Gusset — Cut 2 (outer and lining)',{exact:true})).toBeVisible();
  await expect(page.getByRole('button',{name:'Download full-size SVG'})).toBeDisabled();await page.getByLabel('I checked measurements and allowances.').check();
  const pending=page.waitForEvent('download');await page.getByRole('button',{name:'Download full-size SVG'}).click();expect((await pending).suggestedFilename()).toBe('caliper-high_cut_brief.svg');
});

test('swatchbook save with a project highlights the project board and attaches fabric on selection',async({page})=>{
  await start(page);
  await visit(page,'Saved Projects','#17634D');
  await page.locator('#archive-project-name').fill('Summer Coat');
  await page.getByRole('button',{name:'Save project',exact:true}).click();
  await expect(page.locator('.project-tab-name',{hasText:'Summer Coat'})).toBeVisible();
  await page.getByRole('button',{name:'+ New Project'}).click();
  await page.locator('#archive-project-name').fill('Everyday Shirt');
  await page.getByRole('button',{name:'Save project',exact:true}).click();
  await expect(page.locator('.project-tab-name',{hasText:'Everyday Shirt'})).toBeVisible();
  await visit(page,'Swatchbook','#354CB0');
  await page.getByRole('button',{name:'Look up twill',exact:true}).click();
  await expect(page.getByRole('heading',{name:'Twill',exact:true,level:2})).toBeVisible();
  await page.getByRole('button',{name:'Save with a project'}).click();
  await palette(page,'#17634D');
  await expect(page.locator('.project-picker-backdrop')).toBeVisible();
  await expect(page.locator('.projects-board.is-picking')).toBeVisible();
  await expect(page.locator('.projects-pick-banner')).toContainText('Twill');
  await page.locator('.project-tab-select',{hasText:'Summer Coat'}).click();
  await expect(page.locator('.project-picker-backdrop')).toHaveCount(0);
  await expect(page.locator('.projects-board.is-picking')).toHaveCount(0);
  await expect(page.locator('.project-message')).toContainText('Saved Twill to “Summer Coat”.');
  await expect(page.locator('.featured-folio')).toContainText('Twill');
  await visit(page,'Home','#E86A51');
  await expect(page.locator('.worktable .artifact')).toHaveCount(0);
  const projectSelect=page.getByLabel('Select a project',{exact:true});
  await expect(projectSelect).toHaveValue('');
  await projectSelect.selectOption({label:'Summer Coat'});
  await expect(page.getByRole('heading',{name:'Summer Coat',exact:true,level:2})).toBeVisible();
  await expect(page.locator('.project-brief')).toContainText('Twill');
  await projectSelect.selectOption('');
  await expect(page.getByRole('heading',{name:'Your sewing notebook',exact:true})).toBeVisible();
});
