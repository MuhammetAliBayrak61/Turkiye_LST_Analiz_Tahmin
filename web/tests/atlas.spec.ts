import {test,expect,type Page} from '@playwright/test';
type CsvCaptureWindow=Window & {__lstCsvCapture?:{href:string,filename:string}};
async function captureCsvPayload(page:Page){
 // Managed Playwright Chromium cancels native Blob downloads even for a 5-byte probe; inspect the exact browser-generated payload instead.
 await page.evaluate(()=>{
  const nativeClick=HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click=function(){
   if(this.download==='LST-il-raporu.csv'){
    (window as CsvCaptureWindow).__lstCsvCapture={href:this.href,filename:this.download};
    return;
   }
   return nativeClick.call(this);
  };
 });
 await page.getByRole('button',{name:'CSV indir'}).click();
 return page.evaluate(async()=>{
  const capture=(window as CsvCaptureWindow).__lstCsvCapture;
  if(!capture)return null;
  return {filename:capture.filename,contents:await(await fetch(capture.href)).text()};
 });
}
test('API mode loads only one province and presents release, scope and legend',async({page})=>{
 const start=Date.now();await page.goto('/');
 await expect(page.getByLabel('İl seçimi')).toBeVisible();
 await expect(page.getByRole('heading',{name:'Antalya · İl ortalaması',exact:true})).toBeVisible();
 await expect(page.getByLabel('Sıcaklık renk ölçeği').first()).toBeVisible();
 await expect(page.locator('header')).toContainText('LST, meteorolojik hava sıcaklığından farklıdır.');
 await expect(page.getByRole('button',{name:/İstanbul/}).first()).toBeVisible();
 await page.getByRole('button',{name:/İstanbul/}).first().focus();await page.keyboard.press('Enter');
 await expect(page.getByRole('heading',{name:'İstanbul · İl ortalaması',exact:true})).toBeVisible();
 console.log(JSON.stringify({scenario:'first_load_and_keyboard_switch',elapsed_ms:Date.now()-start}));
});
test('new province year remains distinct from the point series year',async({page})=>{
 await page.route('**/api/iller/Antalya?*',async route=>{
  const r=await route.fetch();const data=await r.json();
  // Explicit synthetic future-year fixture; no research data is changed.
  const observation={lst:21,valid_fraction:1,valid_pixels:10,total_pixels:10,complete_tiles:true};
  data.provinceHistory=[{...observation,date:'2026-01-01'},{...observation,date:'2027-01-01'}];
  data.history=[{date:'2025-01-01',lst:20}];
  await route.fulfill({json:data});
 });
 await page.goto('/');await expect(page.getByLabel('İl serisi yılı')).toHaveValue('2027');
 await expect(page.getByLabel('Tek piksel serisi yılı')).toHaveValue('2025');
});
test('API failure shows an actionable error, without stale province results',async({page})=>{
 await page.route('**/api/iller/*',route=>route.fulfill({status:503,json:{title:'unavailable'}}));
 await page.goto('/');await expect(page.getByRole('alert')).toContainText('İl verisi yüklenemedi');
 await expect(page.getByRole('button',{name:'Yeniden dene'})).toBeVisible();
 await expect(page.getByRole('heading',{name:'Antalya · İl ortalaması',exact:true})).toHaveCount(0);
});
test('mobile retains province selection and the temperature legend',async({page})=>{
 await page.setViewportSize({width:390,height:844});await page.goto('/');
 await expect(page.getByLabel('İl seçimi')).toBeVisible();await expect(page.getByLabel('Sıcaklık renk ölçeği').first()).toBeVisible();
 await page.getByLabel('İl seçimi').selectOption('Erzurum');
 await expect(page.getByRole('heading',{name:'Erzurum · İl ortalaması',exact:true})).toBeVisible();
});

test('archive toggle keeps historical forecasts separate',async({page})=>{
  const response=await page.request.get('/api/iller/Antalya');
  expect(response.ok()).toBeTruthy();
  const data=await response.json();
  const current=(data.runs||data.future||[]).filter((x:Record<string,unknown>)=>x.h===1&&x.mode==='uni');
  const archived=(data.archiveFuture||[]).filter((x:Record<string,unknown>)=>x.h===1&&x.mode==='uni');
  await page.goto('/');await expect(page.getByRole('heading',{name:'Antalya · İl ortalaması',exact:true})).toBeVisible();
  await page.getByLabel('Tahmin ufku',{exact:true}).selectOption('1');
  const cards=page.locator('.cards article > small:first-child');
  await expect(cards).toHaveText(current.map((x:Record<string,unknown>)=>String(x.model)));
 await page.getByLabel('İlk eğitim arşivi').check();
  await expect(cards).toHaveText(archived.map((x:Record<string,unknown>)=>String(x.model)));
 if(process.env.LST_VISUAL_DIR)await page.screenshot({path:process.env.LST_VISUAL_DIR+'/atlas-desktop.png',fullPage:true});
});

test('forecast is labelled separately from an observed and verified MODIS value',async({page})=>{
 await page.route('**/api/iller/Antalya?*',async route=>{
  const response=await route.fetch();const data=await response.json();
  data.runs=data.runs.map((r:Record<string,unknown>)=>({...r,publishable:true,verification_status:'unverified_forecast'}));
  await route.fulfill({json:data});
 });
 await page.goto('/');
 await expect(page.getByText('Model tahmini; hedef dönem gerçek uydu gözlemiyle henüz doğrulanmadı.',{exact:false})).toBeVisible();
 await expect(page.getByText('Bu katmandaki tüm değerler model tahminidir; henüz hedef dönem MODIS gözlemiyle doğrulanmış sayılmaz.',{exact:false})).toBeVisible();
});

test('evaluation cohorts and winter errors are explicit',async({page})=>{
 await page.goto('/');
 const recent=page.getByRole('region',{name:'Güncel bağımsız değerlendirme'});
 // Audit integration uses a real candidate; baseline CI keeps the archived release.
 if(process.env.LST_RECENT_EVALUATION==='1'){
  await expect(recent).toBeVisible();
  await expect(recent).toContainText('Üç model ortak');
  await expect(recent).toContainText('LSTM/XGBoost ortak');
   await expect(recent).toContainText(process.env.LST_RECENT_EVALUATION_LAST_TARGET||'2026-06-26');
  await expect(recent).toContainText('Kış: RMSE');
 }else{
  await expect(page.getByText('Bu yayında güncel 2026 değerlendirmesi bulunmuyor.',{exact:false})).toBeVisible();
 }
});

test('missing quality-approved prediction is not shown as reliable',async({page})=>{
 await page.route('**/api/iller/Antalya?*',async route=>{
  const response=await route.fetch();const data=await response.json();
  data.runs=data.runs.map((r:Record<string,unknown>)=>({...r,publishable:false,recent_n:0}));
  await route.fulfill({json:data});
 });
 await page.goto('/');
 await expect(page.getByText('Bu model ve ufuk için kalite eşiğini geçen tahmin yok.',{exact:false})).toBeVisible();
});

test('CSV export payload contains the selected province real observation records',async({page})=>{
 await page.goto('/');
 await page.getByLabel('İl seçimi').selectOption('Adana');
 const button=page.getByRole('button',{name:'CSV indir'});
 await expect(button).toBeEnabled();
  const payload=await captureCsvPayload(page);
  expect(payload?.filename).toBe('LST-il-raporu.csv');
  const contents=payload?.contents||'';
 expect(contents).toContain('record_type');
 expect(contents).toContain('province_observation');
 expect(contents).toContain('Adana');
 expect(contents).toContain('valid_pixels');
});

test('spatial status does not invent results for missing C/D groups',async({page})=>{
 await page.route('**/api/iller/Antalya?*',async route=>{
  const response=await route.fetch();const data=await response.json();
  // Contract-only fixture: deliberately supplies A/B and omits C/D; never used as research data.
  data.summerScores=['A','B'].map(group=>({group,model:'XGBoost',n:10,mae:1,rmse:2,r2:0.5,bias:0.1,pred_min:20,pred_max:30,outside_review_range:0}));
  data.spatial=[];
  data.spatialExperiments=[];
  await route.fulfill({json:data});
 });
 await page.goto('/');
 const status=page.getByRole('table',{name:'A/B/C/D deney durumu'});
 await expect(status).toContainText('A');await expect(status).toContainText('B');
 await expect(status).toContainText('C');await expect(status).toContainText('D');
 await expect(status).toContainText('eski çok yıllı yayın sonucu var');
 await expect(status).toContainText('gerçek verili test sonucu kaydedilmedi');
});

test('real 49-scene A/B/C/D scores show shared sample and selection-bias provenance',async({page})=>{
 if(process.env.LST_SPATIAL_ABCD!=='1')test.skip();
 await page.goto('/');
 const section=page.getByRole('region',{name:'Gerçek 49 sahne A/B/C/D değerlendirmesi'});
 await expect(section).toBeVisible();
 await expect(section).toContainText('gee49-abcd-20261205-v1');
 await expect(section).toContainText('19.600 hücre');
 await expect(section).toContainText('9.690');
 await expect(section).toContainText('0df131de47f1');
 const table=section.getByRole('table',{name:'Gerçek 49 sahne A/B/C/D metrikleri'});
 await expect(table.getByRole('row')).toHaveCount(5);
 await expect(table).toContainText('4,26');
 await expect(table).toContainText('4,87');
 await page.getByLabel('İl seçimi').selectOption('İstanbul');
 await expect(section).toContainText('İstanbul');
 await expect(section).toContainText('17,32');
  const payload=await captureCsvPayload(page);
  expect(payload?.filename).toBe('LST-il-raporu.csv');
  const contents=payload?.contents||'';
 expect(contents).toContain('spatial_experiment_metric');
 expect(contents).toContain('gee49-abcd-20261205-v1');
 expect(contents).toContain('model_version');
});

test('live platform status separates the active release from a prepared candidate',async({page,request})=>{
 if(process.env.LST_PLATFORM_STATUS!=='1')test.skip();
 const response=await request.get('/api/platform-status');
 expect(response.ok()).toBeTruthy();
 const status=await response.json();
 expect(status.active_release_id).toBeTruthy();
 expect(['candidate_ready','no_new_data']).toContain(status.update_pipeline.state);
 const candidate=status.update_pipeline.last_successful_candidate;
 if(candidate){
 expect(status.update_pipeline.last_successful_candidate.candidate_only).toBe(true);
 expect(status.update_pipeline.last_successful_candidate.source_sha256).toMatch(/^[a-f0-9]{64}$/);
 expect(status.update_pipeline.last_successful_candidate.last_observation_date).toMatch(/^\d{4}-\d{2}-\d{2}$/);
 }else{expect(status.update_pipeline.state).toBe("no_new_data")}
 await page.goto('/');
 const section=page.getByRole('region',{name:'Uydu veri güncelleme durumu'});
 await expect(section).toBeVisible();
 await expect(section).toContainText(status.update_pipeline.state==='candidate_ready'?'Aday hazır':'Yeni dönem yok');
 await expect(section).toContainText(status.active_release_id);
 if(candidate)await expect(section).toContainText(candidate.last_observation_date);
 if(candidate)await expect(section).toContainText('aday kaydı');
});
