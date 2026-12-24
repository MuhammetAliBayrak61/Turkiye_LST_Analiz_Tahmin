import React from 'react';

export type HeldoutCell={date:string,row:number,col:number,observed_lst_c:number|null,predicted_lst_c:number|null,prediction_minus_observation_c:number|null};
export type Importance={feature:string,native_value:number};
const thermal=['#2c527e','#5799a4','#a4c9ae','#eac57c','#c16b47','#903e39'];
const residual=['#305483','#749bbb','#c3d6db','#efece2','#e5b5a2','#bd685c','#873e42'];

export function SpatialDiagnostics({cells=[],importance=[]}:{cells?:HeldoutCell[],importance?:Importance[]}){
 if(!cells.length&&!importance.length)return null;
 const fields=['observed_lst_c','predicted_lst_c','prediction_minus_observation_c'] as const;
 const temperatures=cells.flatMap(cell=>[cell.observed_lst_c,cell.predicted_lst_c]).filter((n):n is number=>n!=null);
 const low=Math.floor(Math.min(...temperatures)),high=Math.ceil(Math.max(...temperatures));
 const extent=Math.max(1,...cells.map(c=>Math.abs(c.prediction_minus_observation_c??0)));
 return <section aria-label="Bağımsız test hücreleri ve değişken önemi"><h3>D grubu · XGBoost</h3>
 {cells.length>0&&<><p>{cells[0].date} · Seçilen şehirde en çok test hücresi içeren sahne. Boş hücrelerde eşleşmiş test kaydı yok.</p>
 <div className="diagnostic-grids">{fields.map((field,i)=>{
 const label=['Landsat gözlemi','Model tahmini','Tahmin − gözlem'][i];
 const min=i===2?-extent:low,max=i===2?extent:high,palette=i===2?residual:thermal;
 return <figure key={field}><figcaption>{label}</figcaption><svg viewBox="0 0 20 20" role="img" aria-label={label+' hücre haritası'}><rect width="20" height="20" fill="#e3e8e6"/>{cells.map(c=>{
 const n=c[field];if(n==null)return null;
 const index=Math.max(0,Math.min(palette.length-1,Math.floor((n-min)*palette.length/(max-min||1))));
 return <rect key={c.row+'-'+c.col} x={c.col} y={c.row} width="1" height="1" fill={palette[index]}><title>{c.row}, {c.col} · {n.toFixed(2)} °C</title></rect>;
 })}</svg><small>{min.toFixed(1)} – {max.toFixed(1)} °C</small></figure>})}</div></>}
 {importance.length>0&&<details><summary>Modelin değişken önemi</summary><p>Bu şehir eğitim dışında tutuldu. Çubuklar D grubunun XGBoost modelindeki göreli bölünme kazancını gösterir.</p><ul className="importance">{[...importance].sort((a,b)=>b.native_value-a.native_value).map(row=><li key={row.feature}><span>{row.feature}</span><meter aria-label={row.feature} value={row.native_value} min={0} max={Math.max(...importance.map(r=>r.native_value),0.001)}/><span>{row.native_value.toFixed(3)}</span></li>)}</ul></details>}
 </section>;
}
