import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {chromium} from '@playwright/test';

const snapshot=process.env.LST_TEST_FILE;
if(!snapshot)throw new Error('Set LST_TEST_FILE to an offline candidate index.html');
const browser=await chromium.launch({channel:'chrome',headless:true});
try{
 const page=await browser.newPage();
 await page.goto(pathToFileURL(resolve(snapshot)).href,{waitUntil:'load'});
 const header=await page.locator('header').innerText();
 assert(header.includes('Çevrimdışı rapor'),'the candidate must stay offline and unpublished');
 assert(header.includes('2026-12-05T22-40-00.128293+00-00-92435952'),'the tested release must match the Airflow candidate');
 const province=page.getByRole('heading',{name:'Antalya · İl ortalaması'}).locator('xpath=../..');
 await province.getByLabel('İl serisi yılı').selectOption('2026');
 assert((await province.innerText()).includes('2026 için 40 kayıt'),'updated MODIS history must include the 2026 observations');
 const evaluation=page.getByRole('region',{name:'Güncel bağımsız değerlendirme'});
 await evaluation.waitFor({state:'visible'});
 const evaluationText=await evaluation.innerText();
 assert(evaluationText.includes('Son gözlem: 2026-11-09'),'evaluation must identify the last actual target');
 assert((await evaluation.getByRole('row').count())>2,'2026 independent evaluation must show model/cohort metric rows');
 const mapSection=page.getByRole('group',{name:'İl ortalaması tahmin katmanı'}).locator('xpath=..');
 await page.getByLabel('Harita modeli').selectOption('LSTM');
 await page.getByLabel('Harita ufku').selectOption('4');
 await page.getByLabel('Harita hedef dönemi').selectOption('2026-12-11');
 const mapText=await mapSection.innerText();
 assert(mapText.includes('Model: LSTM'),'map must show the selected forecast model');
 assert(mapText.includes('Hedef: 2026-12-11'),'32-day forecast date must be visible');
 assert(new Date('2026-12-11')>new Date(),'selected 32-day target must be in the future at report time');
 assert(!mapText.includes('Arşiv tahmini: hedef tarih geçmişte'),'future target must not be mislabeled as archive');
 console.log(JSON.stringify({status:'passed',release:'2026-12-05T22-40-00.128293+00-00-92435952',mode:'offline unpublished candidate',modis2026Rows:40,lastObserved:'2026-11-09',evaluationRows:await evaluation.getByRole('row').count(),forecastModel:'LSTM',forecastHorizonDays:32,targetDate:'2026-12-11',targetIsFuture:true}));
}finally{
 await browser.close();
}
