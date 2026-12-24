import {test,expect} from '@playwright/test';

test('new province observation, pilot dates and four seasons use the live candidate',async({page,request})=>{
 test.skip(process.env.LST_V8_CANDIDATE!=='1');
 const response=await request.get('/api/iller/Antalya');
 expect(response.ok()).toBe(true);
 const data=await response.json();
 expect(data.provinceHistory.at(-1).date).toBe('2026-11-25');
 expect(data.history.at(-1).date).toBe('2026-11-25');
 await page.goto('/');
 const section=page.getByRole('region',{name:'Güncel bağımsız değerlendirme'});
 for(const season of ['İlkbahar','Yaz','Sonbahar','Kış']){
   await section.getByLabel('Mevsim').selectOption(season);
   await expect(section.getByRole('note')).toContainText(season+': RMSE');
 }
 await page.getByLabel('Harita ufku').selectOption('0');
 await expect(page.getByText('Bir ilde aynı hedef için', {exact:false})).toBeVisible();
 const diagnostic=page.getByRole('region',{name:'Bağımsız test hücreleri ve değişken önemi'});
 await expect(diagnostic.getByRole('img')).toHaveCount(3);
 await diagnostic.getByText('Modelin değişken önemi',{exact:true}).click();
 await expect(diagnostic.locator('meter')).toHaveCount(15);
 await page.setViewportSize({width:390,height:844});
 await expect(page.getByLabel('İl seçimi')).toBeVisible();
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1)).toBe(true);
});
