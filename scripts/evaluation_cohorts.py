"""Explicit paired evaluation populations; no training or data imputation."""
from pathlib import Path
import numpy as np
import pandas as pd
from confidence import interval
from spatial_train import metrics

KEYS = ['city', 'origin', 'date', 'h']

def metrics_with_bias(frame):
    return {**metrics(frame.actual,frame.prediction),
            'bias':float((frame.prediction-frame.actual).mean())}


def cohorts(predictions):
    data = predictions.copy()
    if data.duplicated(KEYS + ['model']).any():
        raise ValueError('Duplicate evaluation key')
    if set(data.model) != {'LSTM', 'XGBoost'}:
        raise ValueError('Both frozen models are required')
    for col in ['actual', 'prediction']:
        if not np.isfinite(data[col]).all():
            raise ValueError(f'Non-finite {col}')
    left = data[data.model == 'LSTM']
    right = data[data.model == 'XGBoost']
    paired = left.merge(right, on=KEYS, suffixes=('_lstm', '_xgb'), validate='one_to_one')
    if paired.empty:
        raise ValueError('No common observed targets')
    np.testing.assert_allclose(paired.actual_lstm, paired.actual_xgb, rtol=0, atol=1e-9)
    np.testing.assert_allclose(paired.baseline_lstm, paired.baseline_xgb, equal_nan=True)
    matched = data.merge(paired[KEYS], on=KEYS, validate='many_to_one')
    common = matched[np.isfinite(matched.baseline)].copy()
    naive = common[common.model == 'LSTM'].copy()
    naive['model'] = 'SeasonalNaive'
    naive['prediction'] = naive.baseline
    return {
        'common_three': pd.concat([common, naive], ignore_index=True),
        'paired_models': matched,
        'without_naive': matched[~np.isfinite(matched.baseline)].copy(),
    }


def summaries(frame, cohort):
    frame = frame.copy()
    frame['season'] = pd.to_datetime(frame.date).dt.month.map(
        lambda m: ['Kış', 'İlkbahar', 'Yaz', 'Sonbahar'][(m % 12) // 3])
    frame['month'] = pd.to_datetime(frame.date).dt.strftime('%Y-%m')
    rows = []
    for dimensions in [['model'], ['h', 'model'], ['city', 'h', 'model'],
                       ['season', 'h', 'model'], ['city', 'season', 'h', 'model'],
                       ['month', 'h', 'model']]:
        for key, g in frame.groupby(dimensions):
            key = key if isinstance(key, tuple) else (key,)
            rows.append(dict(cohort=cohort, dimension='|'.join(dimensions),
                             **dict(zip(dimensions, key)), **metrics_with_bias(g),
                             first_target=str(pd.to_datetime(g.date).min().date()),
                             last_target=str(pd.to_datetime(g.date).max().date()),
                             review_outside_range=int((~g.prediction.between(-50, 85)).sum())))
    return pd.DataFrame(rows)


def write_reports(predictions, out):
    out = Path(out)
    populations = cohorts(predictions)
    all_scores = []
    aggregates = []
    confidence = []
    for name, frame in populations.items():
        if frame.empty:
            continue
        frame.to_csv(out / f'{name}.csv', index=False)
        scores = summaries(frame, name)
        all_scores.append(scores)
        cells = scores[scores.dimension == 'city|h|model']
        for model, g in frame.groupby('model'):
            metric_values=metrics_with_bias(g)
            aggregates.append(dict(cohort=name, model=model, **metric_values,
                                   pooled_rmse=metric_values['rmse'],
                                   mean_city_horizon_rmse=float(cells[cells.model == model].rmse.mean()),
                                   city_horizon_cells=int((cells.model == model).sum()),
                                   cities=g.city.nunique(), first_target=str(g.date.min().date()),
                                   last_target=str(g.date.max().date())))
        for reference in ['XGBoost', 'SeasonalNaive']:
            baseline = frame[frame.model == reference][KEYS + ['prediction']].rename(columns={'prediction': 'reference'})
            if baseline.empty:
                continue
            candidate = frame[frame.model == 'LSTM'].merge(baseline, on=KEYS, validate='one_to_one')
            for h, g in [('all', candidate), *list(candidate.groupby('h'))]:
                for days in [32, 96, 192]:
                    g = g.copy()
                    g['baseline'] = g.reference
                    g['block'] = (pd.to_datetime(g.date) - pd.Timestamp('2026-01-01')).dt.days // days
                    n, low, high = interval(g, 'block')
                    confidence.append(dict(cohort=name, model='LSTM', reference=reference, h=h,
                                           block_days=days, blocks=n, low=low, high=high,
                                           limited_clusters=n < 10,
                                           method='paired pooled RMSE difference; whole time blocks across all cities; 1000 resamples; seed 42; exploratory, unadjusted'))
    pd.concat(all_scores, ignore_index=True).to_csv(out / 'error-slices.csv', index=False)
    pd.DataFrame(aggregates).to_csv(out / 'aggregate-scores.csv', index=False)
    pd.DataFrame(confidence).to_csv(out / 'paired-confidence.csv', index=False)
    # Preserve the legacy three-model contract, explicitly named in experiment.json.
    common = populations['common_three']
    common.to_csv(out / 'backtest.csv', index=False)
    scores = [dict(city=city, h=int(h), model=model, **metrics_with_bias(g))
              for (city, h, model), g in common.groupby(['city', 'h', 'model'])]
    pd.DataFrame(scores,columns=['city','h','model','n','mae','rmse','r2','bias']).to_csv(out / 'scores.csv', index=False)
    coverage = predictions.assign(baseline_available=np.isfinite(predictions.baseline))
    coverage['month'] = pd.to_datetime(coverage.date).dt.strftime('%Y-%m')
    coverage.groupby(['city', 'h', 'model', 'month'], as_index=False).agg(
        real_targets=('actual', 'size'), with_naive=('baseline_available', 'sum'),
        first_target=('date', 'min'), last_target=('date', 'max')).to_csv(out / 'coverage.csv', index=False)
    return populations
