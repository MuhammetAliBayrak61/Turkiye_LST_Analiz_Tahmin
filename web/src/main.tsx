import React,{useState,useEffect} from 'react';
import {createRoot} from 'react-dom/client';
import raw from './snapshot.json';
import archive from './dec21-estimates.json';
import spatialCanary from './v10-spatial.json';
import v9Research from './v9-research.json';
import './style.css';
import {DailyData,visibleRun, Province, SpatialResults, type RegionExtra,type Run} from './Province';
type Cell={date:string,sentinel_date?:string,lat:number,lon:number,row?:number|null,col?:number|null,lst:number|null,ndvi:number|null,ndbi:number|null,thermal_fraction?:number|null,optical_fraction?:number|null,landsat_scene?:string|null,sentinel_scene?:string|null,height?:number|null,slope?:number|null};
type Score={city:string,model:string,mae:number,rmse:number,r2:number|null,bias:number,n:number,h?:number,group?:string,mode?:string};
type Region=RegionExtra & {cells?:Cell[],experimentCells?:Cell[],candidates?:number,spatial?:Score[],history?:{date:string,lst:number|null}[],location?:{lat:number,lon:number},scores?:Score[],future?:{date:string,h:number,origin:string,mode:string,model:string,prediction:number,version?:string,trained_at?:string,verification_status?:string}[],archiveFuture?:{date:string,h:number,origin:string,mode:string,model:string,prediction:number,version?:string,trained_at?:string,verification_status?:string}[]};
type Feature={properties:{name:string,observation?:{date:string,lst:number|null}},geometry:{type:string,coordinates:unknown}};
type Atlas={features:Feature[],regions:Record<string,Region>,release?:{id:string,created_at:string,status?:string,platform?:{data_source?:string,last_observation_date?:string,latest_period?:{date?:string,total_cities?:number,valid_cities?:number,masked_cities?:number,mean_valid_fraction?:number},candidate_only?:boolean}}};
type PlatformCandidate={release_id?:string,prepared_at?:string,last_observation_date?:string,source_sha256?:string,latest_quality?:{date?:string,total_cities?:number,valid_cities?:number,masked_cities?:number,mean_valid_fraction?:number},model_versions?:Record<string,string>,forecast_ledger?:{forecast_rows_total?:number,forecast_rows_added?:number,outcomes_total?:number,outcomes_added?:number,forecasts_sha256?:string,outcomes_sha256?:string}};
type PlatformStatus={active_release_id?:string,active_release_created_at?:string,active_release?:{platform?:{last_observation_date?:string,model_versions?:Record<string,string>,latest_period?:{date?:string,total_cities?:number,valid_cities?:number,masked_cities?:number,mean_valid_fraction?:number}}},update_pipeline?:{state?:string,phase?:string,updated_at?:string,last_successful_candidate?:PlatformCandidate}};
const initial=raw as unknown as Atlas;
const offline=import.meta.env.VITE_OFFLINE==='true';
const colors=['#440154','#3b528b','#21918c','#5ec962','#fde725'];
const color=(v:number)=>colors[Math.max(0,Math.min(4,Math.floor((v+20)/20)))];
function Legend(){return <div className="legend" aria-label="Sıcaklık renk ölçeği"><span>LST °C</span>{[-20,0,20,40,60].map(t=><span key={t}><i style={{background:color(t)}}/>{t===-20?'<0':t===60?'≥60':t+'–<'+(t+20)} °C</span>)}<span><i style={{background:'#dbe5de'}}/>Veri yok</span></div>}

function shape(f:Feature){
 const polys=(f.geometry.type==='Polygon'?[f.geometry.coordinates]:f.geometry.coordinates) as number[][][][];
 return polys.flatMap(p=>p.map(r=>r.map(([x,y],i)=>(i?'L':'M')+((x-25.4)*36).toFixed(1)+' '+((42.4-y)*45).toFixed(1)).join('')+'Z')).join('');
}
const fmt=(v:number|null|undefined)=>v==null||!Number.isFinite(v)?'—':v.toLocaleString('tr-TR',{maximumFractionDigits:2});
const platformStateLabel=(state:string)=>({not_started:'Henüz çalışmadı',not_configured:'Durum kaynağı yapılandırılmadı',unavailable:'Durum bilgisi okunamıyor',running:'Güncelleme çalışıyor',no_new_data:'Yeni dönem yok',candidate_ready:'Aday hazır',failed:'Güncelleme başarısız',offline:'Çevrimdışı arşiv'}[state]||state);
const dateLabel=(value?:string)=>value?value.slice(0,19).replace('T',' '):'—';
function Table({rows}:{rows:Score[]}){return <div className="scroll"><table><thead><tr>{['Model','Grup','n','MAE (°C)','RMSE (°C)','R²','Yanlılık (°C)'].map(s=><th key={s}>{s}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}><td>{r.model}</td><td>{r.group||'—'}</td><td>{r.n}</td><td>{fmt(r.mae)}</td><td>{fmt(r.rmse)}</td><td>{fmt(r.r2)}</td><td>{fmt(r.bias)}</td></tr>)}</tbody></table></div>}
function csvCell(value:unknown){
 if(value==null||typeof value==='number'&&!Number.isFinite(value))return '""';
 let text=typeof value==='object'?JSON.stringify(value):String(value);
 if(typeof value==='string'&&/^[=+\-@\t\r]/.test(text))text="'"+text;
 return '"'+text.replaceAll('"','""')+'"';
}
function History({data}:{data:Region}) {
 const years=Array.from(new Set((data.history||[]).map(i=>+i.date.slice(0,4)))).sort((a,b)=>b-a);
 const [choice,Y]=useState<number|undefined>();
 const year=choice!==undefined&&years.includes(choice)?choice:years[0];
 const available=new Map((data.history||[]).map(r=>[r.date,r.lst]));
 const rows=Array.from({length:46},(_,i)=>{const date=new Date(Date.UTC(year,0,1+i*8)).toISOString().slice(0,10);return {date,lst:available.get(date)??null}});
 const earlier=(data.history||[]).filter(i=>i.date.startsWith(String(year-1)));
 const deltas=rows.flatMap(r=>{const t=earlier.find(q=>Math.round((Date.parse(r.date)-Date.parse(year+"-01-01"))/86400000)===Math.round((Date.parse(q.date)-Date.parse((year-1)+"-01-01"))/86400000));return r.lst!=null&&t?.lst!=null?[r.lst-t.lst]:[]});

 const vals=rows.flatMap(i=>i.lst===null?[]:[i.lst]);
 const lo=Math.floor(Math.min(...vals)/10)*10,hi=Math.max(lo+10,Math.ceil(Math.max(...vals)/10)*10);
 const px=(i:number)=>42+i*550/45,py=(v:number)=>115-(v-lo)*90/(hi-lo);
 return <section><div className="row"><h2>Tek piksel · Geçmiş yüzey sıcaklığı</h2><select aria-label="Tek piksel serisi yılı" value={year} onChange={e=>Y(+e.target.value)}>{years.map(y=><option key={y}>{y}</option>)}</select></div><p>MODIS gündüz · {data.location?.lat}° K, {data.location?.lon}° D · Tek uydu pikseli</p>{vals.length>0&&<svg viewBox="0 0 620 145" role="img" aria-label="Sekiz günlük sıcaklık serisi">{[lo,(lo+hi)/2,hi].map(v=><g key={v}><text x="0" y={py(v)+4}>{fmt(v)}°</text><line x1="38" x2="597" y1={py(v)} y2={py(v)} stroke="#dce4de"/></g>)}{rows.map((r,i)=>r.lst===null?null:<g key={r.date}>{i>0&&rows[i-1].lst!==null&&<line x1={px(i-1)} x2={px(i)} y1={py(rows[i-1].lst!)} y2={py(r.lst)} stroke="#08796e" strokeWidth="2"/>}<circle cx={px(i)} cy={py(r.lst)} r="3" fill="#08796e"><title>{r.date} · {fmt(r.lst)} °C</title></circle></g>)}<text x="40" y="138">Ocak</text><text x="550" y="138">Aralık</text></svg>}<small>{rows.length} dönemin {vals.length} tanesinde kalite eşiğini geçen ölçüm var. {deltas.length>0&&<>Önceki yılla ortak {deltas.length} dönemde ortalama fark {fmt(deltas.reduce((a,b)=>a+b,0)/deltas.length)} °C.</>}</small></section>
}
function App(){
 const [atlas,A]=useState<Atlas>(initial);
 const names=atlas.features.map(f=>f.properties.name).sort((a,b)=>a.localeCompare(b,'tr'));
 const shapes=atlas.features.map(f=>({name:f.properties.name,d:shape(f)}));
 const release=atlas.release?.id;
 const [city,C]=useState('Antalya'),[h,H]=useState(2),[mode,M]=useState("uni"),[region,R]=useState<Region>(atlas.regions.Antalya||{}),[error,E]=useState(''),[busy,B]=useState(false);
 const [platformStatus,PS]=useState<PlatformStatus|null>(null);
 useEffect(()=>{if(offline)return;let active=true;const refresh=()=>fetch('/api/platform-status').then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{if(active)PS(data)}).catch(()=>{if(active)PS({update_pipeline:{state:'unavailable'}})});refresh();const timer=window.setInterval(refresh,60000);return()=>{active=false;window.clearInterval(timer)}},[]);
 useEffect(()=>{if(offline)return;const ctrl=new AbortController();fetch('/api/atlas',{signal:ctrl.signal}).then(r=>{if(!r.ok)throw Error('Veri hizmetine ulaşılamıyor.');return r.json()}).then(A).catch(e=>{if(!ctrl.signal.aborted)E(e.message)});return()=>ctrl.abort()},[]);
 useEffect(()=>{if(offline){R(atlas.regions[city]||{});return}if(!release)return;const ctrl=new AbortController();B(true);E('');fetch('/api/iller/'+encodeURIComponent(city)+'?release='+encodeURIComponent(release),{signal:ctrl.signal}).then(r=>{if(!r.ok)throw Error(r.status===409?'Yayın değişti; sayfayı yenileyin.':'İl verisi yüklenemedi.');return r.json()}).then(data=>{R(data);B(false)}).catch(e=>{if(!ctrl.signal.aborted){E(e.message);B(false)}});return()=>ctrl.abort()},[city,release,atlas]);
 const [layers,L]=useState<Run[]>(()=>offline?Object.values(atlas.regions).flatMap(r=>(r.runs||[]).filter(x=>x.mode==='province'&&visibleRun(x))):[]);
 const [layerModel,LM]=useState('LSTM'),[layerH,LH]=useState(1),[layerError,LE]=useState(false);
 useEffect(()=>{if(offline||!release)return;const ctrl=new AbortController();fetch('/api/tahmin-katmani?includeArchive=true&release='+encodeURIComponent(release),{signal:ctrl.signal}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(L).catch(()=>{if(!ctrl.signal.aborted)LE(true)});return()=>ctrl.abort()},[release]);
 const layer=layers.filter(x=>x.model===layerModel&&(layerH===0||x.h===layerH));
 const [mapMode,setMapMode]=useState("pred");
 const observations=mapMode==="obs";
 const experimental=mapMode==="pred";
 const [target,T]=useState('');
 const [live,setLive]=useState<typeof archive|null>(null);
 const [today,setDay]=useState(()=>istanbulDay());
 function istanbulDay(){return new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Istanbul'}).format(new Date())}
 useEffect(()=>{
  const tick=()=>setDay(istanbulDay());
  const timer=setInterval(tick,15000);
  window.addEventListener('focus',tick);
  return ()=>{clearInterval(timer);window.removeEventListener('focus',tick)};
 },[]);
 useEffect(()=>{
  if(offline||!release)return;
  const ctrl=new AbortController();
  const refresh=async()=>{
   try{
    const res=await fetch('/api/daily-forecasts',{signal:ctrl.signal,cache:'no-store'});
    if(res.status!==200){setLive(null);return}
    const data=await res.json();
    if(!ctrl.signal.aborted){if(data.release!==release){setLive(null);fetch("/api/atlas",{signal:ctrl.signal,cache:"no-store"}).then(r=>r.ok?r.json():null).then(a=>{if(a?.release?.id===data.release)A(a)}).catch(()=>{});return}setLive(data.forecasts)}
   }catch{if(!ctrl.signal.aborted)setLive(null)}
  };
  refresh();const timer=setInterval(refresh,60000);
  return ()=>{ctrl.abort();clearInterval(timer)};
 },[release,today]);
 const estimates=live??archive;
 const rolling=[8,16,24,32].map(d=>new Date(Date.parse(today)+d*86400000).toISOString().slice(0,10));
 const targets=experimental?rolling:Array.from(new Set(layer.map(x=>x.date))).sort().reverse();
 const selected=experimental&&layerH?rolling[layerH-1]:targets.includes(target)?target:targets[0];
 const batch=estimates.rows.filter(row=>row.period<=selected&&selected<=row.end);
 const period=batch[0];
 const experimentValues=new Map<string,number>();
 for(const row of batch){

  const value=layerModel==="LSTM"?row.values.LSTM:row.values.XGBoost;
  if(typeof value==="number"&&Number.isFinite(value))experimentValues.set(row.city,value);
 }
 const observedValues=new Map<string,number>();
 for(const f of atlas.features){const rows=atlas.regions?.[f.properties.name]?.provinceHistory;const point=offline?rows?.[rows.length-1]:f.properties.observation;if(point?.date===atlas.release?.platform?.last_observation_date&&typeof point?.lst==="number")observedValues.set(f.properties.name,point.lst)}
 const values=observations?observedValues:experimental?experimentValues:new Map(layer.filter(x=>x.date===selected).sort((a,b)=>b.h-a.h||a.origin.localeCompare(b.origin)).map(x=>[x.city,x.prediction]));
 const cells=region.cells||[];
 const [showArchive,SA]=useState(false);
 const pointRuns=region.runs?.filter(visibleRun)??region.future;
 const future=((showArchive?region.archiveFuture:pointRuns)||[]).filter(x=>x.h===h&&x.mode===mode);
 const hasExportRows=!!(region.provinceHistory?.length||region.history?.length||region.runs?.length||region.archiveFuture?.length||region.scores?.length||region.provinceScores?.length||region.recentEvaluation?.scores?.length||region.cells?.length||region.experimentCells?.length||region.spatial?.length||region.summerScores?.length||region.spatialExperiments?.length);
 const exportRegion=()=>{
  const rows:Record<string,unknown>[]=[];
  const add=(kind:string,items:unknown[])=>items.forEach(item=>rows.push({record_type:kind,release_id:release||'offline-archive',city,...item as Record<string,unknown>}));
  add('province_observation',region.provinceHistory||[]);
  add('single_pixel_observation',(region.history||[]).map(x=>({...x,...region.location})));
  add('forecast',region.runs||[]);
  add('archive_forecast',region.archiveFuture||[]);
  add('model_score',region.scores||[]);
  add('province_score',region.provinceScores||[]);
  add('recent_evaluation',region.recentEvaluation?.scores||[]);
  add('spatial_cell',region.cells||[]);
  add('spatial_experiment_cell',region.experimentCells||[]);
  add('spatial_score',region.spatial||[]);
  add('summer_score',region.summerScores||[]);
  for(const experiment of region.spatialExperiments||[]){
   add('spatial_experiment_metadata',[{experiment_id:experiment.experiment_id,created_at:experiment.created_at,dataset_sha256:experiment.dataset_sha256,dataset_rows:experiment.dataset_rows,cohort_sha256:experiment.cohort_sha256,common_sample_sha256:experiment.common_sample_sha256,common_rows:experiment.common_rows,train_years:experiment.train_years,test_years:experiment.test_years,split:experiment.split,selection:experiment.selection,interpretation:experiment.interpretation,feature_groups:experiment.feature_groups,feature_sources:experiment.feature_sources,code_sha256:experiment.code_sha256,package_manifest_sha256:experiment.package_manifest_sha256,selection_bias:experiment.selection_bias}]);
   add('spatial_experiment_metric',experiment.scores);
  }
  if(!rows.length)return;
  const columns=[...new Set(rows.flatMap(row=>Object.keys(row)))];
  const body=[columns.map(csvCell).join(','),...rows.map(row=>columns.map(name=>csvCell(row[name])).join(','))].join('\r\n');
  const url=URL.createObjectURL(new Blob(['\uFEFF'+body],{type:'text/csv;charset=utf-8'}));
   const link=document.createElement('a');link.href=url;link.download='LST-il-raporu.csv';link.click();
   window.setTimeout(()=>URL.revokeObjectURL(url),1000);
 };
 const update=platformStatus?.update_pipeline;
 const candidate=update?.last_successful_candidate;
 const activePlatform=platformStatus?.active_release?.platform;
 const latestQuality=activePlatform?.latest_period;
 const activeModels=activePlatform?.model_versions;
 const modelVersionLabel=activeModels?`LSTM ${activeModels.LSTM?.slice(0,12)||'—'} · XGBoost ${activeModels.XGBoost?.slice(0,12)||'—'}`:'Etkin yayın metadata’sında kayıtlı değil';
 return <main><header><span>UYDU GÖZLEMLERİ</span><h1>Yüzey Sıcaklığı Atlası</h1><p>Türkiye’de arazi yüzey sıcaklığının mekânsal dağılımı ve sekiz günlük dönem tahminleri. LST, meteorolojik hava sıcaklığından farklıdır.</p><small>{offline?"V11.6 çevrimdışı teslim · 21.12.2026":"API üzerinden güncel yayın"} · Yayın {release||"arşiv"}{offline&&atlas.release?.status?` · ${atlas.release.status==='candidate'?'ADAY':'YEREL STAGING KOPYASI'}`:''}</small>{offline&&atlas.release?.platform&&<p className="notice" role="note">Çevrimdışı dosyaya gömülü MODIS {atlas.release.platform.data_source||'verisi'} · son gözlem {atlas.release.platform.last_observation_date||'—'} · son dönemde {atlas.release.platform.latest_period?.valid_cities??'—'}/{atlas.release.platform.latest_period?.total_cities??'—'} il geçerli. {atlas.release.platform.candidate_only?'Bu veri sürümü adaydır.':''} Gelecek tarihli tahminler model çıktısıdır ve gerçek uydu gözlemiyle henüz doğrulanmamıştır.</p>}</header>{!offline&&<section className="platform-status" aria-label="Uydu veri güncelleme durumu"><div className="row"><h2>Veri ve güncelleme durumu</h2><strong className={'state state-'+(update?.state||'loading')}>{platformStateLabel(update?.state||'not_started')}</strong></div><div className="platform-grid"><article><small>Son başarılı aday hazırlığı</small><strong>{dateLabel(candidate?.prepared_at)}</strong><small>{candidate?.release_id||'Henüz aday hazırlanmadı'} · aday kaydı · gözlem {candidate?.last_observation_date||'—'}</small></article><article><small>Son uydu gözlem dönemi</small><strong>{activePlatform?.last_observation_date||'—'}</strong><small>Etkin veri sürümündeki gözlem</small></article><article><small>Son dönem veri kalitesi</small><strong>{latestQuality?`${latestQuality.valid_cities??'—'}/${latestQuality.total_cities??'—'} il geçerli`: '—'}</strong><small>{latestQuality?`${latestQuality.masked_cities??0} il QA nedeniyle maskeli · ort. geçerli piksel oranı ${fmt((latestQuality.mean_valid_fraction??0)*100)}%`:'Kalite özeti kayıtlı değil'}</small></article><article><small>Etkin model sürümleri</small><strong>{modelVersionLabel}</strong><small>{candidate?.model_versions ? <>Hazırlanan aday: LSTM {candidate.model_versions.LSTM?.slice(0,12)||"—"} · XGBoost {candidate.model_versions.XGBoost?.slice(0,12)||"—"}</> : "Aday model sürümü kaydı yok"}</small></article><article><small>Güncelleme aşaması</small><strong>{update?.phase||'—'}</strong><small>Son durum {dateLabel(update?.updated_at)}</small></article><article><small>Gerçek gözlemle doğrulanan tahmin</small><strong>{candidate?.forecast_ledger?.outcomes_total??'—'}</strong><small>{candidate?.forecast_ledger?.forecast_rows_total??'—'} sürümlü tahmin kaydı · yeni gözlem eşleşince hata günlüğüne eklenir</small></article><article><small>Etkin veritabanı yayını</small><strong>{platformStatus?.active_release_id||'—'}</strong><small>{dateLabel(platformStatus?.active_release_created_at)}</small></article></div></section>}<section><div className="row"><h2>81 il · MODIS il ortalaması</h2><select aria-label="İl seçimi" value={city} onChange={e=>C(e.target.value)}>{names.map(n=><option key={n}>{n}</option>)}</select></div><label>Harita katmanı <select value={mapMode} onChange={e=>{setMapMode(e.target.value);T("")}}><option value="pred">Model tahmini</option><option value="archive">Önceki model sonuçları</option><option value="obs">Gerçek MODIS gözlemi</option></select></label>{!observations&&selected&&<p role="note"><b>{experimental?(live?'Otomatik hesaplama':'Kayıtlı hesaplama')+' · '+estimates.as_of+' · Deneysel tahmin':selected<new Date().toISOString().slice(0,10)?"Arşiv tahmini":"Model tahmini"}</b> · {layerModel} · Hedef {selected} · {city} {values.has(city)?fmt(values.get(city))+" °C":"Veri yok"}</p>}<svg viewBox="0 0 720 305" role="group" aria-label={observations?"İl ortalaması gözlem katmanı":"İl ortalaması tahmin katmanı"}>{shapes.map(f=><path key={f.name} d={f.d} fill={values.has(f.name)?color(values.get(f.name)!):'#dbe5de'} role="button" tabIndex={0} aria-label={f.name+' '+(values.has(f.name)?fmt(values.get(f.name))+' °C':'Veri yok')} onKeyDown={e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();C(f.name)}}} stroke={f.name===city?'#122a2c':'#fff'} strokeWidth={f.name===city?2:.8} onClick={()=>C(f.name)}><title>{f.name} · {values.has(f.name)?fmt(values.get(f.name))+" °C":"Veri yok"}</title></path>)}</svg><Legend/>{experimental&&<p>{offline?"Çevrimdışı arşiv":live?"Otomatik çıkarım":"Canlı sonuç bekleniyor · Arşiv"} · Hesaplama {estimates.as_of} · Bugün {today} (Türkiye). {today!==estimates.as_of?"Bugüne ait yeni hesaplama yok. ":""}Aynı MODIS döneminde sıcaklık değişmeyebilir.</p>}{observations?<p>MODIS dönem başlangıcı {atlas.release?.platform?.last_observation_date} · {observedValues.size}/81 ilde geçerli uydu gözlemi.</p>:<><div className="row"><select aria-label="Harita modeli" value={layerModel} onChange={e=>LM(e.target.value)}><option>LSTM</option><option>XGBoost</option></select><select aria-label="Harita ufku" value={layerH} onChange={e=>LH(+e.target.value)}><option value={0}>Hedef tarihinde tüm ufuklar</option>{[1,2,3,4].map(i=><option key={i} value={i}>{i*8} gün</option>)}</select><select aria-label="Harita hedef dönemi" value={selected||''} onChange={e=>{T(e.target.value);if(experimental)LH(rolling.indexOf(e.target.value)+1)}}>{targets.map(t=><option key={t}>{t}</option>)}</select></div>{experimental&&!period&&<p>Bu dönem için hesaplanmış tahmin yok.</p>}{experimental&&period&&<p className="notice">Düşük güven · {period.period} – {period.end} döneminin ortalama gündüz yüzey sıcaklığı. Son geçerli MODIS girdisi {batch.find(x=>x.city===city)?.last} · Eksik dönem sayısı {batch.find(x=>x.city===city)?.missing}. En fazla üç dönem için son değer ve eksiklik işareti kullanılır.</p>}<small>{!experimental&&layerError?'Tahmin katmanı yüklenemedi.':values.size+' ilde kayıtlı model sonucu · Gri illerde yeterli veri yok.'} {selected&&selected<new Date().toISOString().slice(0,10)?" Arşiv tahmini · hedef tarih geçmişte.":""} {layerH===0&&"Bir ilde aynı hedef için birden fazla tahmin varsa en kısa ufuk gösterilir. "}Bu katmandaki tüm değerler model tahminidir; henüz hedef dönem MODIS gözlemiyle doğrulanmış sayılmaz. Gözlemler ayrı geçmiş serisinde gösterilir. Model: {layerModel} · Hedef: {selected||"—"} · En düşük {values.size?fmt(Math.min(...values.values())):"—"} °C, en yüksek {values.size?fmt(Math.max(...values.values())):"—"} °C</small></>}</section><section className="row export-row"><div><h2>İl verisini dışa aktar</h2><small>Gözlemler, arşiv ve güncel tahminler, model metrikleri ve varsa mekânsal hücreler.</small></div><button type="button" onClick={exportRegion} disabled={busy||!!error||!hasExportRows}>CSV indir</button></section><h2 className="city">{city}</h2>{!busy&&!error&&<><DailyData.Provider value={estimates}><Province key={city} city={city} region={region}/></DailyData.Provider>{(city==="Antalya"||city==="Erzurum")&&region.spatialExperiments?.some(x=>x.experiment_id==="gee49-abcd-20261205-v1")&&<section aria-label="2026 sahne testi"><h2>{city} · Yeni sahnede mekânsal model testi</h2>{city==="Erzurum"?<p>15 Ekim 2026 · Önceden seçilen 16 hücrede kalite kontrolünden geçen ortak gözlem bulunamadı.</p>:<><p>30 Nisan 2026 · Elmalı · 16 hücrenin 12’sinde gerçek Landsat LST ve tüm model girdileri mevcut. Dondurulmuş XGBoost modelleri aynı 12 hücre üzerinde değerlendirildi.</p><div className="scroll"><table><thead><tr>{["Grup","MAE °C","RMSE °C","Bias °C","R²"].map(label=><th key={label}>{label}</th>)}</tr></thead><tbody>{spatialCanary.map(row=><tr key={row.group}><th>{row.group}</th>{[row.mae,row.rmse,row.bias,row.r2].map((v,i)=><td key={i}>{fmt(Number(v))}</td>)}</tr>)}</tbody></table></div><small>Tek sahnedeki yakın hücreler ortak hava koşullarını paylaşır. Sonuç diğer kentlere veya mevsimlere genellenemez.</small></>}</section>}<SpatialResults city={city} data={region} research={region.spatialExperiments?.some(x=>x.dataset_sha256==="cb74775bb394821ba94ee83a4b90dbdd1c662c3acffdf423010c14d121080b5d" && x.experiment_id==="gee49-abcd-20261205-v1")?v9Research.rows:[]}/></>}{busy?<p role="status">Yükleniyor…</p>:error?<p role="alert">{error} <button onClick={()=>location.reload()}>Yeniden dene</button></p>:!region.history?.length?<section>Bu il için tek piksel pilot deneyi bulunmuyor.</section>:<>
 <History key={city} data={region}/><section><div className="row"><h2>Dönem tahmini</h2><label><input type="checkbox" checked={showArchive} onChange={e=>SA(e.target.checked)}/> İlk eğitim arşivi</label><select aria-label="Girdi türü" value={mode} onChange={e=>M(e.target.value)}><option value="uni">Geçmiş LST · 2003 sonrası</option><option value="common">Geçmiş LST · Ortak 2018 sonrası</option>{region.scores?.some(r=>r.mode==="multi")&&<option value="multi">LST + çevresel veriler</option>}</select><select value={h} aria-label="Tahmin ufku" onChange={e=>H(+e.target.value)}>{[1,2,3,4].map(i=><option key={i} value={i}>{8*i} günlük ufuk</option>)}</select></div>{future.length?<p>{future[0]?.date<new Date().toISOString().slice(0,10)?"Arşiv tahmini":"Son doğrulanmış veriyle tahmin"} · Son girdi döneminin başlangıcı {future[0]?.origin||'—'}. Hedef dönem {future[0]?.date||'—'} itibarıyla başlar.</p>:<p>Bu ufukta gösterilebilir tek piksel tahmini yok.</p>}<div className="cards">{future.map(r=><article key={r.model}><small>{r.model}</small><strong>{fmt(r.prediction)} °C</strong>{r.model!=="SeasonalNaive"&&<small>{r.trained_at?.slice(0,10)||'Eğitim tarihi bu arşiv kaydında yok'} · {r.version?.slice(0,12)||'—'}</small>}</article>)}</div><h3>2024–2025 bağımsız test sonuçları</h3><Table rows={(region.scores||[]).filter(r=>r.h===h&&r.mode===mode)}/></section>
 </>}<footer>MODIS il ortalaması: yaklaşık 1 km kaynak pikselleri. Çok değişkenli seri indisleri MOD09A1 kaynaklıdır. Yıl sınırındaki kompozitler 8 günden kısa olabilir. · Landsat Collection 2 · Sentinel-2 L2A · MODIS Terra · Natural Earth</footer></main>
}
createRoot(document.getElementById('root')!).render(<App/>);
