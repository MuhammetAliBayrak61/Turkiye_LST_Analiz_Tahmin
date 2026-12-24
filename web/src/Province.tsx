import archive from './dec21-estimates.json';
import sceneScores from './v11-spatial.json';
import uncertainty from './v11-uncertainty.json';
import React,{useState} from 'react';
import {SpatialDiagnostics,type HeldoutCell,type Importance} from './SpatialDiagnostics';
export type Run={city:string,h:number,model:string,origin:string,date:string,prediction:number,n:number,rmse:number,mode:string,version:string,trained_at:string,recent_n:number,publishable:boolean,is_archived?:boolean,data_version?:string,training_end_year?:number,data_age_days?:number,verification_status?:string,forecast_generated_at_utc?:string};
export type Observation={date:string,lst:number|null,valid_fraction:number,valid_pixels:number,total_pixels:number,complete_tiles:boolean};
type RecentScore={cohort:string,dimension:string,model:string,h:number,n:number,rmse:number,mae:number,r2:number|null,bias:number,first_target:string,last_target:string,season?:string};
export type SpatialMetric={city:string,group:string,model:string,train_n:number,test_n:number,test_years:string,n:number,mae:number,rmse:number,r2:number|null,bias:number,pred_min:number,pred_max:number,outside_review_range:number,common_sample_sha256:string,model_version:string};
export type SpatialExperiment={experiment_id:string,created_at:string,dataset_sha256:string,dataset_rows:number,cohort_sha256:string,common_sample_sha256:string,common_rows:number,train_years:number[],test_years:number[],split:string,selection:string,interpretation:string,feature_groups:Record<string,string[]>,feature_sources:Record<string,string>,code_sha256:string,package_manifest_sha256:string,scores:SpatialMetric[],selection_bias:{city:string,target_valid_n:number,ABCD_common_n:number,retained_fraction_of_target:number,common_minus_target_mean_lst_c:number,top_decile_excluded_fraction:number}};
export type V9ResearchRow={city:string,candidate:string,group:string,model:string,train_n:number,test_n:number,n:number,inner_cv_blocks:number,selected_params:string,inner_cv_mean_rmse:number,mae:number,rmse:number,r2:number|null,bias:number,reference_rmse:number,retrospective_rmse_delta_vs_frozen:number,model_version:string,retrospective_not_blind:boolean,active_model:boolean};
export type SpatialCell={date:string,sentinel_date?:string,lat:number,lon:number,row?:number|null,col?:number|null,lst:number|null,ndvi:number|null,ndbi:number|null,thermal_fraction?:number|null,optical_fraction?:number|null,landsat_scene?:string|null,sentinel_scene?:string|null,height?:number|null,slope?:number|null};
export type RegionExtra={heldoutMaps?:HeldoutCell[],featureImportance?:Importance[],provinceHistory?:Observation[],provinceScores?:{model:string,h:number,n:number,rmse:number,mae:number,r2:number|null,bias:number}[],runs?:Run[],recentEvaluation?:{last_observed:string,created_at:string,scores:RecentScore[],data_version:string},summerScores?:{group:string,model:string,n:number,rmse:number,mae:number,r2:number|null,bias?:number,pred_min:number,pred_max:number,outside_review_range:number}[],spatial?:{group?:string,model:string,n:number,rmse:number,mae:number,r2:number|null,bias?:number}[],spatialExperiments?:SpatialExperiment[],cells?:SpatialCell[],experimentCells?:SpatialCell[]};
const fmt=(n:number|null|undefined)=>n==null||!Number.isFinite(n)?'—':n.toLocaleString('tr-TR',{maximumFractionDigits:2});
const LST_COLORS=['#440154','#3b528b','#21918c','#5ec962','#fde725'];
function lstColor(value:number|null){return value===null?'#dbe5de':LST_COLORS[Math.max(0,Math.min(4,Math.floor((value+20)/20)))];}
function CellMap({city,cells,source}:{city:string,cells:SpatialCell[],source:'archive'|'experiment'}){
 const isExperiment=source==='experiment';
 const regionLabel=isExperiment?'49 sahne gerçek Landsat hücre ızgarası':'Önceki tek-sahne Landsat arşivi';
 const heading=isExperiment?'49 sahne A/B/C/D deney grid hücreleri':'Önceki tek-sahne Landsat hücre arşivi';
 const dateLabel=isExperiment?'49 sahne grid tarihi':'Landsat hücresi tarihi';
 const dates=Array.from(new Set(cells.map(cell=>cell.date))).sort().reverse();
 const [choice,D]=useState(dates[0]||'');
 const date=dates.includes(choice)?choice:dates[0];
 const grid=cells.filter(cell=>cell.date===date);
 if(!grid.length)return null;
 const valid=grid.filter(cell=>cell.lst!==null).length;
 if(grid.some(cell=>!Number.isInteger(cell.row)||!Number.isInteger(cell.col))){
  const meanLat=grid.reduce((sum,cell)=>sum+cell.lat,0)/grid.length,cosine=Math.cos(meanLat*Math.PI/180);
  const projectX=(lon:number)=>lon*cosine,projected=grid.map(cell=>projectX(cell.lon));
  const minX=Math.min(...projected),maxX=Math.max(...projected),minY=Math.min(...grid.map(cell=>cell.lat)),maxY=Math.max(...grid.map(cell=>cell.lat));
  const plotWidth=460,plotHeight=300,pad=20,extentX=maxX-minX||1,extentY=maxY-minY||1,scale=Math.min(plotWidth/extentX,plotHeight/extentY);
  const offsetX=(plotWidth-extentX*scale)/2,offsetY=(plotHeight-extentY*scale)/2;
  return <section aria-label={regionLabel}><h3>{heading} · {city}</h3><p role="note">{date} · {grid.length} kayıt, {valid} geçerli LST. Kaynak grid indeksi olmadığı için hücre alanı çizilmiyor; gerçek merkez koordinatları nokta olarak gösteriliyor.</p><div className="scroll"><svg viewBox={`0 0 ${plotWidth+2*pad} ${plotHeight+2*pad}`} role="img" aria-label={`${city} ${date} Landsat örnek hücre merkezleri`}><desc>Her nokta kaynak verideki gerçek hücre merkez koordinatını gösterir. Noktalar 300 metre hücre alanı olarak yorumlanmamalıdır.</desc>{grid.map((cell,index)=><circle key={`${cell.date}-${index}`} cx={pad+offsetX+(projectX(cell.lon)-minX)*scale} cy={pad+plotHeight-offsetY-(cell.lat-minY)*scale} r="5" fill={lstColor(cell.lst)}><title>{`${cell.date} · ${cell.lat}, ${cell.lon} · ${cell.lst===null?'LST yok':fmt(cell.lst)+' °C'} · NDVI ${fmt(cell.ndvi)} · NDBI ${fmt(cell.ndbi)}`}</title></circle>)}</svg></div></section>;
 }
 const maxRow=Math.max(...grid.map(cell=>cell.row!)),maxCol=Math.max(...grid.map(cell=>cell.col!));
 const size=24,gap=2,pad=12,width=pad*2+(maxCol+1)*(size+gap)-gap,height=pad*2+(maxRow+1)*(size+gap)-gap;
 return <section aria-label={regionLabel}><div className="row"><h3>{heading} · {city}</h3>{dates.length>1&&<select aria-label={dateLabel} value={date} onChange={event=>D(event.target.value)}>{dates.map(value=><option key={value}>{value}</option>)}</select>}</div>
  <p>{date} · Landsat {grid[0].landsat_scene||'sahne bilgisi yok'} · {grid.length} örnek hücre, {valid} geçerli LST, {grid.length-valid} LST maskeli. Gri hücreler veri yok anlamına gelir; doldurulmamıştır. {isExperiment?'Kaynak: SHA-256 ile doğrulanmış 49-sahne A/B/C/D veri paketi.':''}</p>
  <div className="scroll"><svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${city} ${date} gerçek Landsat LST örnek hücre ızgarası`}><desc>Kaynak grid satır ve sütun indeksleri kullanılır. Her kare bir örnekleme hücresidir; gri karelerde geçerli LST yoktur.</desc>
   {grid.map(cell=><rect key={`${cell.date}-${cell.row}-${cell.col}`} x={pad+cell.col!*(size+gap)} y={pad+cell.row!*(size+gap)} width={size} height={size} fill={lstColor(cell.lst)} stroke="#ffffff" strokeWidth="1"><title>{`${cell.date} · satır ${cell.row}, sütun ${cell.col} · ${cell.lst===null?'LST yok':fmt(cell.lst)+' °C'} · NDVI ${fmt(cell.ndvi)} · NDBI ${fmt(cell.ndbi)} · termal kapsam ${fmt(cell.thermal_fraction===null||cell.thermal_fraction===undefined?null:100*cell.thermal_fraction)}%`}</title></rect>)}
  </svg></div><div className="legend" aria-label="LST hücre renk ölçeği"><span>LST °C</span>{['<0','0–<20','20–<40','40–<60','≥60','Veri yok'].map((label,index)=><span key={label}><i style={{background:index===5?'#dbe5de':LST_COLORS[index]}}/>{label}</span>)}</div>
 </section>;
}
const turkeyDay = new Intl.DateTimeFormat('sv-SE', {timeZone:'Europe/Istanbul'});
const displayDay = new Intl.DateTimeFormat('tr-TR', {dateStyle:'long',timeZone:'UTC'});

export function visibleRun(run:Run){
 return run.publishable || (run.is_archived===true && run.recent_n>=4 && run.n>=12 &&
  Number.isFinite(run.prediction) && run.prediction>=-50 && run.prediction<=85);
}

export const DailyData=React.createContext(archive);
function DailyCheck({region,city}:{region:RegionExtra,city:string}){
 const [today,setToday]=useState(()=>turkeyDay.format(new Date()));
 React.useEffect(()=>{
  const refresh=()=>setToday(turkeyDay.format(new Date()));
  const timer=window.setInterval(refresh,15000);
  window.addEventListener('focus',refresh);
  return ()=>{
   window.clearInterval(timer);
   window.removeEventListener('focus',refresh);
  };
 },[]);
 const estimates=React.useContext(DailyData);
 const [showDec21,setShowDec21]=useState(false);
 const asOf=showDec21?estimates.as_of:today;
 const sample=estimates.rows.find(row=>row.city===city);
 return <section aria-label="Günlük hedef kontrolü">
  <h3>{city} · {showDec21?"Son hesaplama arşivi":"Bugünden sonraki hedefler"}</h3>
  <p>Bugün {displayDay.format(new Date(today))} · Türkiye saati</p>
  {today!==estimates.as_of&&<button type="button" onClick={()=>setShowDec21(!showDec21)}>{showDec21?"Bugüne dön":"Son hesaplamayı aç"}</button>}
  {sample&&<p className="notice">{estimates.as_of} · Deneysel il ortalamaları · Düşük güven. Son gerçek girdi {sample.last}. {sample.missing} dönem eksik. Modeller en fazla üç dönem boyunca son değeri ve eksiklik işaretini kullanır. Değerler hedef günü içeren dönemin gündüz yüzey sıcaklığıdır.</p>}
  <div className="platform-grid">{[8,16,24,32].map(days=>{
   const date=new Date(asOf);
   date.setUTCDate(date.getUTCDate()+days);
   const target=date.toISOString().slice(0,10);
   const estimate=estimates.rows.find(row=>row.city===city&&row.period<=target&&row.end>=target);
   const observed=region.provinceHistory?.find(x=>x.date===(estimate?.period??target));
   const forecasts=region.runs?.filter(x=>x.mode==='province' && x.publishable && x.date.slice(0,10)===target && x.origin.slice(0,10)===today && x.h*8===days && x.forecast_generated_at_utc && turkeyDay.format(new Date(x.forecast_generated_at_utc))===today)??[];
   return <article key={days}><small>{days} gün sonra</small>
    <strong>{displayDay.format(date)}</strong>
    {estimate?<div>
     <small>{estimate.period} – {estimate.end}</small>
     {Object.keys(estimate.values).length?Object.entries(estimate.values).map(([name,value])=><div key={name}>{name} · <b>{fmt(value)} °C</b></div>):<div>Yeterli girdi veya model ufku yok</div>}
     {estimate.seasonal!=null&&<small>Önceki yıl aynı dönem · {fmt(estimate.seasonal)} °C</small>}
    </div>:forecasts.length?forecasts.map(x=><div key={x.model}>{x.model} · {fmt(x.prediction)} °C</div>):<div>Bu dönem için tahmin yok</div>}
    <small>{observed?.lst!=null?'MODIS gözlemi '+fmt(observed.lst)+' °C':observed?'Ölçüm maskeli':'MODIS gözlemi yok'}</small>
   </article>;
  })}</div>
  <small>Takvim her gün ilerler. Aynı dönem içindeki günler aynı tahmini paylaşır. MODIS verileri sekiz günlük dönemlerin başlangıç tarihine göre kaydedilir.</small>
 </section>;
}

export function Province({city,region}:{city:string,region:RegionExtra}){
 const history=region.provinceHistory||[],years=Array.from(new Set(history.map(r=>r.date.slice(0,4)))).sort().reverse();
 const [choice,Y]=useState(years[0]||''),[model,M]=useState('LSTM'),[h,H]=useState(2);
 const year=years.includes(choice)?choice:years[0]||'';
 const selected=history.filter(r=>r.date.startsWith(year)),valid=selected.filter(r=>r.lst!==null);
 const recent=region.recentEvaluation;
 const current=recent?.scores.filter(r=>r.h===h&&r.dimension==='city|h|model')||[];
 const [season,setSeason]=useState('Kış');
 const seasonal=recent?.scores.find(r=>r.h===h&&r.model===model&&r.cohort==='paired_models'&&r.season===season);
 const run=region.runs?.find(r=>r.mode==='province'&&r.model===model&&r.h===h);
 const interval=uncertainty.find(i=>i.city===city&&i.model===model&&i.h===h&&i.version===run?.version);
 if(!history.length)return null;
 return <section><div className="row"><h2>{city} · İl ortalaması</h2><select aria-label="İl serisi yılı" value={year} onChange={e=>Y(e.target.value)}>{years.map(y=><option key={y}>{y}</option>)}</select></div>
 <p>MODIS Terra · İl sınırı içindeki geçerli gündüz pikselleri. {year} için {selected.length} kayıt, {valid.length} geçerli ölçüm var. Tam yıl 46 MODIS dönemidir; henüz gelmemiş dönemler eksik gözlem sayılmaz.</p>
 <details><summary>Dönem ölçümleri ve piksel kapsamı</summary><div className="scroll"><table><thead><tr>{['Dönem','LST °C','Geçerli piksel','Toplam piksel','Kapsam'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{selected.map(r=><tr key={r.date}><td>{r.date}</td><td>{r.lst===null?'—':fmt(r.lst)}</td><td>{r.valid_pixels}</td><td>{r.total_pixels}</td><td>%{fmt(100*r.valid_fraction)}{r.complete_tiles?'':' · eksik karo'}</td></tr>)}</tbody></table></div></details>
 <p className="notice">Bu değerler gündüz yüzey sıcaklığıdır. Kalite eşiğini geçen bir tahmin, düşük model hatası garantisi vermez.</p><DailyCheck city={city} region={region}/><h3>İl ortalaması tahmini</h3><div className="row"><select aria-label="İl tahmin modeli" value={model} onChange={e=>M(e.target.value)}>{['LSTM','XGBoost'].map(m=><option key={m}>{m}</option>)}</select><select aria-label="İl tahmin ufku" value={h} onChange={e=>H(+e.target.value)}>{[1,2,3,4].map(i=><option key={i} value={i}>{i*8} gün</option>)}</select></div>
 {region.provinceScores&&<div className="scroll"><table><thead><tr><th>Model</th><th>n</th><th>MAE °C</th><th>RMSE °C</th><th>R²</th><th>Yanlılık °C</th></tr></thead><tbody>{region.provinceScores.filter(x=>x.h===h).map(x=><tr key={x.model}><td>{x.model}</td><td>{x.n}</td><td>{fmt(x.mae)}</td><td>{fmt(x.rmse)}</td><td>{fmt(x.r2)}</td><td>{fmt(x.bias)}</td></tr>)}</tbody></table><small>2024–2025 bağımsız zaman testi; yalnızca bu il ve seçilen ufuk. Yanlılık = tahmin − gözlem.</small></div>}
 {recent?<section aria-label="Güncel bağımsız değerlendirme"><h3>2026 · Açıkça ayrılmış test örneklemleri</h3><p>Son gözlem: {recent.last_observed}. Aşağıdaki bitiş tarihleri gerçekten değerlendirilen hedeflerdir.</p><div className="scroll"><table><thead><tr><th>Örneklem</th><th>Model</th><th>n</th><th>RMSE °C</th><th>MAE °C</th><th>R²</th><th>Yanlılık °C</th><th>Son hedef</th></tr></thead><tbody>{current.map(r=><tr key={r.cohort+r.model}><td>{r.cohort==='common_three'?'Üç model ortak':r.cohort==='paired_models'?'LSTM/XGBoost ortak':'Naive referansı yok'}</td><td>{r.model}</td><td>{r.n}</td><td>{fmt(r.rmse)}</td><td>{fmt(r.mae)}</td><td>{r.r2===null?'—':fmt(r.r2)}</td><td>{fmt(r.bias)}</td><td>{r.last_target}</td></tr>)}</tbody></table></div><small>Yanlılık = tahmin − gözlem. Pozitif değer fazla sıcak tahmindir. Farklı örneklemlerin RMSE değerleri doğrudan model iyileşmesi değildir.</small><label>Mevsim <select value={season} onChange={e=>setSeason(e.target.value)}>{["Kış","İlkbahar","Yaz","Sonbahar"].map(s=><option key={s}>{s}</option>)}</select></label>{seasonal?<p className="notice" role="note">{model} · {season}: RMSE {fmt(seasonal.rmse)} °C, yanlılık {fmt(seasonal.bias)} °C, {seasonal.n} hedef. Bu hata tek bir tahminin güven aralığı değildir.</p>:<p role="status">Bu mevsim ve ufukta eşleşen gözlem bulunmuyor.</p>}</section>:<p className="notice" role="note">Bu yayında güncel 2026 değerlendirmesi bulunmuyor. Arşiv test puanı güncel dönemde doğrulanmış başarı anlamına gelmez.</p>}
 {run&&visibleRun(run)?<article aria-label="İl model sonucu">{run.is_archived&&<h4>Arşiv · {run.model} · {run.h*8} günlük ufuk</h4>}<strong>{fmt(run.prediction)} °C</strong><p aria-label="Tahmin belirsizliği">{interval && interval.half_width!=null ? <>%90 hedefli tahmin aralığı {fmt(run.prediction-interval.half_width)} ile {fmt(run.prediction+interval.half_width)} °C · kalibrasyon n={interval.calibration_n} · 2026 kapsamı {interval.coverage!=null?fmt(100*interval.coverage)+"%":"ölçülemedi"} (n={interval.test_n}){interval.test_n<20?" · Az test gözlemi":""}</>:"Bu sürüm ve ufuk için yeterli kalibrasyon kaydı yok."}</p><p>{run.date<new Date().toISOString().slice(0,10)?'Arşiv tahmini':'Kalite eşiğini geçen aday tahmin'} · Hedef dönem başlangıcı {run.date} · Son girdi dönem başlangıcı {run.origin} · Test RMSE {fmt(run.rmse)} °C ({run.n} örnek)</p><small>{run.verification_status==='verified_observation'?'Hedef dönem gerçek MODIS gözlemiyle eşleştirilip doğrulandı.':'Model tahmini; hedef dönem gerçek uydu gözlemiyle henüz doğrulanmadı.'} · Üretim {run.forecast_generated_at_utc?.slice(0,10)||"kayıt yok"}{run.forecast_generated_at_utc&&run.forecast_generated_at_utc.slice(0,10)>=run.date.slice(0,10)?" · Hedef başladıktan sonra hesaplandı (geriye dönük)":""} · Son 8 dönemde {run.recent_n} ölçüm · Model oluşturma {run.trained_at?.slice(0,10)} · Eğitim verisi son yılı {run.training_end_year||'arşiv kaydında yok'} · Sürüm {run.version?.slice(0,12)} · Veri sürümü {run.data_version?.slice(0,12)||'—'}</small></article>:<p>Bu model ve ufuk için kalite eşiğini geçen tahmin yok. Eksik veri veya geçersiz sonuç olabilir.</p>}</section>
}
export function SpatialResults({data,city,research=[]}:{data:RegionExtra,city:string,research?:V9ResearchRow[]}){
 const [model,M]=useState('XGBoost'),[researchModel,RM]=useState('XGBoost');const experiment=data.spatialExperiments?.at(-1),scores=experiment?.scores||[],legacy=data.summerScores||[],single=data.spatial||[];
 if(!scores.length&&!legacy.length&&!single.length&&!data.cells?.length)return null;
 const currentGroups=new Set(scores.map(x=>x.group)),legacyGroups=new Set(legacy.map(x=>x.group)),singleGroups=new Set(single.map(x=>x.group));
 const status=(group:string)=>experiment?(currentGroups.has(group)?`49 sahne · ortak test n=${scores.find(x=>x.group===group)?.n??'—'}`:'bu sürümde sonuç yok'):legacyGroups.has(group)?'eski çok yıllı yayın sonucu var':singleGroups.has(group)?'yalnız tek-sahne keşif sonucu var; çok yıllı test yok':'gerçek verili test sonucu kaydedilmedi';
 const labels=[['A','NDVI + NDBI'],['B','A + SRTM yükseklik/eğim'],['C','B + Dynamic World'],['D','C + ERA5-Land hava/çiğ noktası']];
 return <section aria-label={experiment?'Gerçek 49 sahne A/B/C/D değerlendirmesi':'A/B/C/D mekânsal deney durumu'}><h2>A/B/C/D mekânsal deney durumu</h2><p>{experiment?`Şehir ve 2024–2025 test dönemleri eğitim dışında tutuldu. İç eğitim/doğrulama yılları ${experiment.train_years[0]}–${experiment.train_years.at(-1)}.`:'Sonuç yalnız mevcut deney kaydı varsa gösterilir. Arşiv puanları yeni deney sonucu yerine geçmez.'}</p><div className="scroll"><table aria-label="A/B/C/D deney durumu"><thead><tr><th>Grup</th><th>Özellikler</th><th>Durum</th></tr></thead><tbody>{labels.map(([group,features])=><tr key={group}><td>{group}</td><td>{features}</td><td>{status(group)}</td></tr>)}</tbody></table></div>
 {experiment&&<><p className="notice" role="note">Üç şehirde toplam 2.848 benzersiz bağımsız test anahtarı. Deney {experiment.experiment_id} · 49 sahne / {experiment.dataset_rows.toLocaleString('tr-TR')} hücre · A/B/C/D ortak tam-vaka örneklemi {experiment.common_rows.toLocaleString('tr-TR')} · Ortak anahtar SHA-256 {experiment.common_sample_sha256.slice(0,12)}… · Test yılları {experiment.test_years.join(', ')}. Sonuçlar keşifsel yeniden analizdir; yeni kör doğrulama değildir.</p>
 <div className="row"><h3>Gerçek A/B/C/D bağımsız test metrikleri</h3><select aria-label="Mekânsal test modeli" value={model} onChange={e=>M(e.target.value)}>{Array.from(new Set(scores.map(x=>x.model))).map(x=><option key={x}>{x}</option>)}</select></div>
 <div className="scroll"><table aria-label="Gerçek 49 sahne A/B/C/D metrikleri"><thead><tr>{['Grup','Test n','MAE °C','RMSE °C','R²','Yanlılık °C','Tahmin aralığı °C','İncelenecek','Model sürümü'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{scores.filter(x=>x.model===model).map(x=><tr key={x.group+x.model}><td>{x.group}</td><td>{x.test_n}</td><td>{fmt(x.mae)}</td><td>{fmt(x.rmse)}</td><td>{x.r2===null?'—':fmt(x.r2)}</td><td>{fmt(x.bias)}</td><td>{fmt(x.pred_min)} … {fmt(x.pred_max)}</td><td>{x.outside_review_range}</td><td title={x.model_version}>{x.model_version.slice(0,12)}</td></tr>)}</tbody></table></div>
 <p>Negatif R², test hedeflerinin ortalamasından daha kötü uyumu gösterir. Yanlılık = tahmin − gözlem; pozitif değer fazla sıcak tahmindir.</p>
 <p>Örneklem seçilimi ({experiment.selection_bias.city}): LST hedefi geçerli {experiment.selection_bias.target_valid_n.toLocaleString('tr-TR')}, ortak örneklem {experiment.selection_bias.ABCD_common_n.toLocaleString('tr-TR')} (%{fmt(100*experiment.selection_bias.retained_fraction_of_target)} tutuldu). Hedefin en sıcak %10’undaki hücrelerin %{fmt(100*experiment.selection_bias.top_decile_excluded_fraction)}’i dışarıda kaldı; ortak örneklem ortalaması genel hedeften {fmt(experiment.selection_bias.common_minus_target_mean_lst_c)} °C farklı. Bu tanımlayıcı bir risk göstergesidir; nedensel açıklama değildir.</p>
 <details><summary>Veri ve model sürüm bilgileri</summary><p>Veri SHA-256: {experiment.dataset_sha256} · Cohort SHA-256: {experiment.cohort_sha256} · Model kodu SHA-256: {experiment.code_sha256} · Paket SHA-256: {experiment.package_manifest_sha256}</p><p>{experiment.interpretation}. Bölme: {experiment.split}</p><ul>{Object.entries(experiment.feature_sources).map(([source,value])=><li key={source}>{source}: {value}</li>)}</ul></details>
 {legacy.length>0&&<details><summary>Önceki yayın arşivi A/B skorları</summary><div className="scroll"><table><thead><tr><th>Grup</th><th>Model</th><th>n</th><th>MAE °C</th><th>RMSE °C</th><th>R²</th></tr></thead><tbody>{legacy.map((x,i)=><tr key={x.group+x.model+i}><td>{x.group}</td><td>{x.model}</td><td>{x.n}</td><td>{fmt(x.mae)}</td><td>{fmt(x.rmse)}</td><td>{x.r2===null?'—':fmt(x.r2)}</td></tr>)}</tbody></table></div></details>}</>}
 {experiment?.dataset_sha256==="cb74775bb394821ba94ee83a4b90dbdd1c662c3acffdf423010c14d121080b5d"&&<section aria-label="V11 bağımsız mekânsal test"><h3>2026 · Yeni sahnede bağımsız test</h3><p>{city==="Antalya"?"9 Haziran · Elmalı":city==="Erzurum"?"2 Temmuz · Erzurum":"15 Mayıs · İstanbul"} · 16 sabit hücreden ortak geçerli olanlar. Sıcaklık hataları °C cinsindendir.</p><div className="scroll"><table><thead><tr>{["Model","Grup","n","MAE","RMSE","Bias","R²"].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{sceneScores.filter(x=>x.city===city).map(x=><tr key={x.model+x.group}><td>{x.model}</td><td>{x.group}</td><td>{x.n}</td>{[x.mae,x.rmse,x.bias,x.r2].map((v,i)=><td key={i}>{fmt(v)}</td>)}</tr>)}</tbody></table></div></section>}{!experiment&&legacy.length>0&&<><div className="row"><h3>Arşiv mekânsal test metrikleri</h3><select aria-label="Mekânsal test modeli" value={model} onChange={e=>M(e.target.value)}>{Array.from(new Set(legacy.map(x=>x.model))).map(x=><option key={x}>{x}</option>)}</select></div><div className="scroll"><table><thead><tr>{['Grup','n','MAE °C','RMSE °C','R²','Yanlılık °C','Tahmin aralığı °C','İncelenecek'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{legacy.filter(x=>x.model===model).map((x,i)=><tr key={x.group+i}><td>{x.group}</td><td>{x.n}</td><td>{fmt(x.mae)}</td><td>{fmt(x.rmse)}</td><td>{x.r2===null?'—':fmt(x.r2)}</td><td>{fmt(x.bias)}</td><td>{fmt(x.pred_min)} … {fmt(x.pred_max)}</td><td>{x.outside_review_range}</td></tr>)}</tbody></table></div></>}
 {!experiment&&<p>Negatif R², test hedeflerinin ortalamasından daha kötü uyumu gösterir. Yanlılık = tahmin − gözlem; pozitif değer fazla sıcak tahmindir. C/D sonucu gerçek özellik verisi ve ortak örneklem üzerinde test edilmediyse gösterilmez.</p>}
 <SpatialDiagnostics cells={data.heldoutMaps} importance={data.featureImportance}/>
 {data.experimentCells&&data.experimentCells.length>0&&<CellMap city={city} cells={data.experimentCells} source="experiment"/>}
 {data.cells&&data.cells.length>0&&<details><summary>Önceki tek-sahne Landsat arşivi</summary><CellMap city={city} cells={data.cells} source="archive"/></details>}
 {research.length>0&&<section aria-label="V9 C ve D araştırma adayları"><div className="row"><h3>V9 · C/D özellik araştırma adayları</h3><select aria-label="V9 araştırma modeli" value={researchModel} onChange={e=>RM(e.target.value)}><option>Ridge</option><option>XGBoost</option></select></div>
 <p className="notice" role="note">Araştırma çıktısıdır; etkin modele alınmadı. Hiperparametre ve özellik seçimi yalnız 2018–2023 eğitim verisindeki mekânsal blok doğrulamasıyla yapıldı. 2024–2025 dış şehir test satırları önceki çalışmada görülmüştü; buradaki puanlar yeni kör test değildir. Eksi ΔRMSE dondurulmuş grup sonucuna göre daha düşük RMSE gösterir.</p>
 <div className="scroll"><table aria-label={`${city} V9 C/D araştırma sonuçları`}><thead><tr><th>Grup</th><th>Aday özellik gösterimi</th><th>İç blok RMSE</th><th>Test n</th><th>MAE °C</th><th>RMSE °C</th><th>R²</th><th>Yanlılık °C</th><th>ΔRMSE °C</th><th>Model SHA</th></tr></thead><tbody>{research.filter(x=>x.city===city&&x.model===researchModel).map(x=><tr key={x.candidate+x.model}><td>{x.group}</td><td>{({"C-probability-control":"C · 9 sınıf olasılığı (referans)","C-dominant-plus-entropy":"C · baskın olasılık sınıfı + güven/entropi","C-probability-plus-season":"C · olasılıklar + yıl içi mevsim döngüsü","D-direct-weather-control":"D · ERA5-Land sıcaklık/çiğ noktası (referans)","D-relative-humidity-encoding":"D · günlük ortalamalardan türetilmiş RH","D-vapour-deficit-encoding":"D · günlük ortalamalardan türetilmiş VPD","D-direct-weather-plus-season":"D · doğrudan hava + yıl içi mevsim döngüsü"} as Record<string,string>)[x.candidate]||x.candidate}</td><td>{fmt(x.inner_cv_mean_rmse)}</td><td>{x.test_n.toLocaleString('tr-TR')}</td><td>{fmt(x.mae)}</td><td>{fmt(x.rmse)}</td><td>{fmt(x.r2)}</td><td>{fmt(x.bias)}</td><td>{fmt(x.retrospective_rmse_delta_vs_frozen)}</td><td title={x.model_version}>{x.model_version.slice(0,12)}…</td></tr>)}</tbody></table></div>
 <p>RH ve VPD, mevcut günlük ERA5-Land hava/çiğ noktası girdilerinin matematiksel türevleridir; saatlik uydu geçiş eşleşmesi veya yeni ölçüm değildir. ERA5-Land yaklaşık 9–11 km hücre verisidir; 300 m Landsat hücresi ölçeğine çözünürlük kazandırmaz. Dynamic World baskın sınıfı, hücredeki dokuz olasılığın argmax gösterimidir.</p></section>}
 </section>
}
