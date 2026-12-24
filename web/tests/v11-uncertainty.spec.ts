import {test,expect} from '@playwright/test';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';

test('a quality-approved province forecast displays its version-matched calibrated interval',async({browser,request})=>{
 const data=await (await request.get('/api/iller/Antalya')).json();
 const run=data.runs.find((r:{mode:string,publishable:boolean})=>r.mode==='province'&&r.publishable);
 expect(run).toBeTruthy();
 for(const offline of [false,true]){
  const ctx=await browser.newContext({offline});
  const page=await ctx.newPage();
  await page.goto(offline?pathToFileURL(resolve(process.env.LST_OFFLINE_HTML!)).href:process.env.LST_TEST_URL!);
  await page.getByLabel('İl tahmin modeli').selectOption(run.model);
  await page.getByLabel('İl tahmin ufku').selectOption(String(run.h));
  await expect(page.getByLabel('Tahmin belirsizliği')).toContainText('%90 hedefli tahmin aralığı');
  await expect(page.getByLabel('Tahmin belirsizliği')).toContainText('2026 kapsamı');
  await ctx.close();
 }
});
