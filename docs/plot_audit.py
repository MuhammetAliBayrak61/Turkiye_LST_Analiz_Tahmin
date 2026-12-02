"""Plots existing measured results only; no fit and no generated/synthetic observations."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
root=Path(__file__).resolve().parents[1]
base=root/'results/audit-2026-11-29'
out=base/'figures';out.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':150,'savefig.bbox':'tight'})
colors={'LSTM':'#167d9a','XGBoost':'#bd4e31','SeasonalNaive':'#818c99'}
df=pd.read_csv(base/'temporal-2026-11-17/aggregate-scores.csv')
fig,axes=plt.subplots(1,2,figsize=(10,4))
for ax,(cohort,title) in zip(axes,[('common_three','Üç model ortak · 1 Ocak–26 Haziran'),('paired_models','İki model ortak · 1 Ocak–17 Kasım')]):
 part=df[df.cohort==cohort].sort_values('mean_city_horizon_rmse')
 x=np.arange(len(part));w=.35
 ax.bar(x-w/2,part.mean_city_horizon_rmse,w,color=[colors[m] for m in part.model],label='İl × ufuk RMSE ortalaması')
 ax.bar(x+w/2,part.pooled_rmse,w,color=[colors[m] for m in part.model],alpha=.4,label='Toplu RMSE')
 ax.set_xticks(x,part.model);ax.set_ylabel('RMSE (°C)');ax.set_ylim(0,8)
 ax.set_title(title+'\n'+f'n={int(part.n.iloc[0]):,} / model',fontsize=11)
 for k,r in enumerate(part.itertuples()):
  ax.text(k-w/2,r.mean_city_horizon_rmse+.1,f'{r.mean_city_horizon_rmse:.2f}',ha='center',fontsize=9)
  ax.text(k+w/2,r.pooled_rmse+.1,f'{r.pooled_rmse:.2f}',ha='center',fontsize=9)
axes[0].legend(loc='upper left',fontsize=8)
fig.suptitle('2026 test kapsamı ve RMSE hesaplama yöntemi',fontsize=14)
fig.tight_layout()
for suffix in ['png','svg','pdf']:fig.savefig(out/f'temporal-cohorts.{suffix}')
plt.close(fig)
slices=pd.read_csv(base/'temporal-2026-11-17/error-slices.csv')
cities=['Ardahan','Ağrı','Kars','Bayburt','Erzurum']
part=slices.query("cohort=='paired_models' and dimension=='city|season|h|model' and season=='Kış' and h==4")
fig,ax=plt.subplots(figsize=(9,4))
for i,model in enumerate(['LSTM','XGBoost']):
 g=part[part.model==model].set_index('city').loc[cities]
 ax.bar(np.arange(len(cities))+(i-.5)*.36,g.bias,.36,label=model,color=colors[model])
ax.set_xticks(np.arange(len(cities)),cities);ax.set_ylabel('Ortalama tahmin − gözlem (°C)');ax.axhline(0,color='#24334a',lw=.7)
ax.set_title('2026 Ocak–Şubat · 32 nominal gün ufku\nPozitif yanlılık: model fazla sıcak tahmin ediyor',fontsize=12);ax.legend()
fig.tight_layout()
for suffix in ['png','svg','pdf']:fig.savefig(out/f'winter-bias.{suffix}')
plt.close(fig)
s=pd.read_csv(base/'spatial/verified-scores.csv')
fig,axes=plt.subplots(1,3,figsize=(12,4),sharey=True)
for ax,city in zip(axes,['Antalya','Erzurum','İstanbul']):
 p=s[(s.city==city)&(s.group=='B')].set_index('model').loc[['Mean','LinearRegression','Ridge','RandomForest','XGBoost']]
 ax.bar(np.arange(len(p)),p.rmse,color=['#818c99','#c1a277','#9e7d56','#569589','#bd4e31'])
 ax.set_xticks(np.arange(len(p)),['Mean','LR','Ridge','RF','XGB']);ax.set_title(city+f' · n={int(p.n.iloc[0])}')
 for i,r in enumerate(p.itertuples()):ax.text(i,r.rmse+.2,f'{r.rmse:.2f}',ha='center',fontsize=8)
ax=axes[0];ax.set_ylabel('RMSE (°C)');ax.set_ylim(0,15)
fig.suptitle('B grubu · test ili ve 2024–2025 eğitim dışında',fontsize=14);fig.tight_layout()
for suffix in ['png','svg','pdf']:fig.savefig(out/f'spatial-baselines.{suffix}')
plt.close(fig)
(out/'method.json').write_text(json.dumps(dict(source='Measured archived/frozen-model evaluations only',matplotlib=matplotlib.__version__,pandas=pd.__version__,training=False),indent=2))
