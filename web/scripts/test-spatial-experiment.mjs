import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from '@playwright/test';

const baseURL=process.env.LST_TEST_URL||'http://127.0.0.1:5298';
const target=process.env.LST_TEST_FILE?pathToFileURL(resolve(process.env.LST_TEST_FILE)).href:baseURL;
const live=target.startsWith('http://')||target.startsWith('https://');
const browser=await chromium.launch({channel:'chrome',headless:true});
try{
 const page=await browser.newPage({acceptDownloads:true});
 await page.goto(target,{waitUntil:'load'});
 const section=page.getByRole('region',{name:'Gerçek 49 sahne A/B/C/D değerlendirmesi'});
 await section.waitFor({state:'visible'});
 let text=await section.innerText();
 const province=page.getByRole('heading',{name:'Antalya · İl ortalaması'}).locator('xpath=../..');
 if(live){
  assert((await page.locator('header').innerText()).includes('API üzerinden güncel yayın'),'live run must load a published API release');
  const history=province.locator('details').first();
  await history.locator('summary').click();
  await province.getByLabel('İl serisi yılı').selectOption('2018');
  assert((await province.innerText()).includes('2018 için 46 kayıt'),'province year filter must show the selected eight-day MODIS year');
  assert.equal(await history.locator('tbody tr').count(),46,'2018 province history must retain all 46 composite slots');
  const pixel=page.getByRole('heading',{name:'Tek piksel · Geçmiş yüzey sıcaklığı'}).locator('xpath=../..');
  await pixel.getByLabel('Tek piksel serisi yılı').selectOption('2024');
  assert(await pixel.getByRole('img',{name:'Sekiz günlük sıcaklık serisi'}).isVisible(),'single-pixel MODIS chart must load from the live API payload');
  assert((await pixel.innerText()).includes('46 dönemin'),'single-pixel chart must expose the 46-period quality count');
  const forecast=page.getByRole('heading',{name:'Dönem tahmini'}).locator('xpath=../..');
  await forecast.getByLabel('Girdi türü').selectOption('common');
  await forecast.getByLabel('Tahmin ufku').selectOption('4');
  assert.equal(await forecast.locator('table tbody tr').count(),3,'32-day common-mode model scores must include LSTM, XGBoost and Seasonal Naive');
  assert((await forecast.innerText()).includes('32 günlük ufuk'),'forecast horizon label must update');
  await forecast.getByLabel('İlk eğitim arşivi').check();
  assert((await forecast.locator('.cards').innerText()).trim().length>0,'archive forecast must remain available as a separate view');
  const mapSection=page.getByRole('group',{name:'İl ortalaması tahmin katmanı'}).locator('xpath=..');
  for(const model of ['LSTM','XGBoost'])for(const horizon of [1,2,3,4]){
   await page.getByLabel('Harita modeli').selectOption(model);
   await page.getByLabel('Harita ufku').selectOption(String(horizon));
   assert((await mapSection.innerText()).includes(`Model: ${model}`),'forecast map must reflect selected model');
   assert.equal(await page.getByLabel('Harita ufku').inputValue(),String(horizon),'forecast map must reflect selected horizon');
   assert((await page.getByLabel('Harita hedef dönemi').inputValue()).length>0,'forecast map must select an available target date');
  }
 }
 const provinceText=await province.innerText();
 for(const value of ['MAE °C','RMSE °C','R²','Yanlılık °C'])assert(provinceText.includes(value),`missing temporal metric: ${value}`);
 const temporalTable=province.locator('table').filter({hasText:'Yanlılık °C'}).first();
 assert.equal(await temporalTable.locator('tbody tr').count(),3,'expected LSTM, XGBoost and Seasonal Naive on the shared test sample');
 const antalyaMap=page.getByRole('region',{name:'49 sahne gerçek Landsat hücre ızgarası'});
 const antalyaImage=antalyaMap.getByRole('img',{name:/Antalya 2025-08-18/});
 assert((await antalyaMap.innerText()).includes('400 örnek hücre, 154 geçerli LST, 246 LST maskeli'));
 assert.equal(await antalyaImage.locator('rect').count(),400,'49-scene Antalya source grid must retain all cells');
 assert.equal(await antalyaImage.locator('rect[fill="#dbe5de"]').count(),246,'masked experiment cells must be visible as no-data');
 await antalyaMap.getByLabel('49 sahne grid tarihi').selectOption('2023-08-04');
 assert((await antalyaMap.innerText()).includes('400 örnek hücre, 400 geçerli LST, 0 LST maskeli'));
 const legacyDetails=page.locator('details').filter({has:page.getByText('Önceki tek-sahne Landsat arşivi',{exact:true})}).first();
 if(!(await page.getByRole('region',{name:'Önceki tek-sahne Landsat arşivi'}).isVisible().catch(()=>false)))await legacyDetails.locator('summary').click();
 const antalyaArchive=page.getByRole('region',{name:'Önceki tek-sahne Landsat arşivi'});
 assert((await antalyaArchive.innerText()).includes('400 örnek hücre, 255 geçerli LST, 145 LST maskeli'));
 assert.equal(await antalyaArchive.getByRole('img').locator('rect').count(),400,'previous Antalya archive remains available');
 for(const value of ['gee49-abcd-20261205-v1','19.600 hücre','9.690','0df131de47f1','4,26','4,87'])assert(text.includes(value),`missing Antalya display value: ${value}`);
 assert.equal(await section.getByRole('table',{name:'Gerçek 49 sahne A/B/C/D metrikleri'}).locator('tbody tr').count(),4);
 await page.getByLabel('İl seçimi').selectOption('Erzurum');
 const erzurumMap=page.getByRole('region',{name:'49 sahne gerçek Landsat hücre ızgarası'});
 const erzurumImage=erzurumMap.getByRole('img',{name:/Erzurum 2025-08-24/});
 assert((await erzurumMap.innerText()).includes('400 örnek hücre, 400 geçerli LST, 0 LST maskeli'));
 assert.equal(await erzurumImage.locator('rect').count(),400,'49-scene Erzurum source grid must retain all cells');
 await erzurumMap.getByLabel('49 sahne grid tarihi').selectOption('2023-08-20');
 assert((await erzurumMap.innerText()).includes('400 örnek hücre, 206 geçerli LST, 194 LST maskeli'));
 assert.equal(await erzurumMap.getByRole('img',{name:/Erzurum 2023-08-20/}).locator('rect[fill="#dbe5de"]').count(),194);
 await page.getByLabel('İl seçimi').selectOption('İstanbul');
 const istanbulMap=page.getByRole('region',{name:'49 sahne gerçek Landsat hücre ızgarası'});
 await istanbulMap.getByLabel('49 sahne grid tarihi').selectOption('2023-08-03');
 assert((await istanbulMap.innerText()).includes('400 örnek hücre, 221 geçerli LST, 179 LST maskeli'));
 const istanbulImage=istanbulMap.getByRole('img',{name:/İstanbul 2023-08-03/});
 assert.equal(await istanbulImage.locator('rect').count(),400,'İstanbul experiment map uses actual row/col source data');
 assert.equal(await istanbulImage.locator('rect[fill="#dbe5de"]').count(),179,'İstanbul masked cells stay visibly missing');
 const istanbulArchive=page.getByRole('region',{name:'Önceki tek-sahne Landsat arşivi'});
 if(!(await istanbulArchive.isVisible().catch(()=>false)))await legacyDetails.locator('summary').click();
 assert((await istanbulArchive.innerText()).includes('389 kayıt, 389 geçerli LST. Kaynak grid indeksi olmadığı için hücre alanı çizilmiyor; gerçek merkez koordinatları nokta olarak gösteriliyor.'));
 const istanbulArchiveImage=istanbulArchive.getByRole('img',{name:/İstanbul 2023-08-03 Landsat örnek hücre merkezleri/});
 assert.equal(await istanbulArchiveImage.locator('circle').count(),389,'existing İstanbul coordinates remain points, not invented cell squares');
 assert.equal(await istanbulArchiveImage.locator('rect').count(),0,'legacy İstanbul grid is not synthesized without row/col indices');
 text=await section.innerText();
 assert(text.includes('17,32'),'Istanbul hot-decile exclusion share is not visible');
 const downloadPromise=page.waitForEvent('download');
 await page.getByRole('button',{name:'CSV indir'}).click();
 const download=await downloadPromise;
 assert.equal(download.suggestedFilename(),'LST-il-raporu.csv');
 const bytes=await readFile(await download.path());
 const csv=bytes.toString('utf8');
 for(const value of ['spatial_experiment_metric','spatial_experiment_cell','gee49-abcd-20261205-v1','model_version','0df131de47f131ec4fce9fb43f334a42041ff5607d8fcc5ee99d79bd61988fc2','province_score','bias','row','col'])assert(csv.includes(value),`missing CSV provenance or temporal bias: ${value}`);
 if(live){
  const ankara=page.getByRole('button',{name:/Ankara/}).first();
  await ankara.focus();
  await ankara.press('Enter');
  await page.getByRole('heading',{name:'Ankara',exact:true}).waitFor({state:'visible'});
  await page.setViewportSize({width:390,height:844});
  const dimensions=await page.evaluate(()=>({width:window.innerWidth,documentWidth:document.documentElement.scrollWidth}));
  assert(dimensions.documentWidth<=dimensions.width+1,'mobile layout must not overflow horizontally');
  const selectNames=await page.locator('select').evaluateAll(items=>items.map(item=>item.getAttribute('aria-label')||item.labels?.[0]?.textContent?.trim()||''));
  assert(selectNames.every(Boolean),'all visible selectors must have accessible names');
 }
 console.log(JSON.stringify({status:'passed',liveApi:live,cities:['Antalya','Erzurum','İstanbul'],experimentGridCells:19600,legacyArchivePreserved:true,visibleABCDRows:4,visibleTemporalBias:true,csvProvenance:true,liveTemporalFlows:live?['province-year','single-pixel-year','common-32-day-forecast','archive-forecast','8 map model/horizon combinations']:[],keyboardMapSelection:live,mobileNoOverflow:live,accessibleSelectors:live}));
}finally{
 await browser.close();
}
