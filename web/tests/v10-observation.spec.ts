import {test,expect} from '@playwright/test';
test('MODIS map and the API agree for the active observation period', async ({page,request})=>{
 const response=await request.get('/api/atlas');
 const atlas=await response.json();
 const points=atlas.features.filter((f:{properties:{observation:{date:string,lst:number|null}}})=>f.properties.observation?.date===atlas.release.platform.last_observation_date && typeof f.properties.observation.lst==='number');
 expect(points.length).toBe(atlas.release.platform.latest_period.valid_cities);
 await page.goto('/');
 await page.getByRole('combobox',{name:'Harita katmanı',exact:true}).selectOption('obs');
 const layer=page.getByRole('group',{name:'İl ortalaması gözlem katmanı'});
 await expect(layer.getByRole('button')).toHaveCount(81);
 await expect(page.getByText(points.length+'/81 ilde geçerli uydu gözlemi.',{exact:false})).toBeVisible();
 await expect(page.getByRole('region',{name:'2026 sahne testi'})).toContainText('30 Nisan 2026');
});
