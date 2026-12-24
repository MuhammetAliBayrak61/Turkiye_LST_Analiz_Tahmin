"""Inner spatial folds group every repeated date of a sampling site together."""
import hashlib
import json
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import GroupKFold, ParameterGrid
from spatial_train import metrics

def blocks(frame):
    if 'validation_block' in frame:
        return frame.validation_block.astype(str)
    if 'era5_cell_id' in frame and 'site' in frame:
        return assign_validation_blocks(frame).validation_block.astype(str)
    if 'site' in frame:
        return frame.city.astype(str)+'|'+frame.site.astype(str)
    # Fixed 0.05 degree cells for older pilot files, explicitly distinct from 300m cells.
    return frame.city.astype(str)+'|'+np.floor(frame.lat/.05).astype(int).astype(str)+'|'+np.floor(frame.lon/.05).astype(int).astype(str)

def assign_validation_blocks(frame):
    """Keep repeated sites and observations sharing a native ERA5 pixel in one fold.

    Site/pixel links are treated as an undirected graph. Connected components are
    deterministic and independent of row order, so a site spanning multiple ERA5
    pixels also remains indivisible.
    """
    if 'city' not in frame or 'site' not in frame or 'era5_cell_id' not in frame:
        raise ValueError('Mekânsal validation için city, site ve era5_cell_id gerekli')
    parent={}; members={}
    def find(node):
        parent.setdefault(node,node)
        if parent[node]!=node:parent[node]=find(parent[node])
        return parent[node]
    def union(left,right):
        a,b=find(left),find(right)
        if a!=b:
            # Stable tie-break makes component roots reproducible.
            if a>b:a,b=b,a
            parent[b]=a
    row_nodes=[]
    for city,site,cell in frame[['city','site','era5_cell_id']].itertuples(index=False,name=None):
        if pd.isna(city) or pd.isna(site) or pd.isna(cell):
            raise ValueError('Mekânsal validation anahtarları boş olamaz')
        site_node='site|'+str(city)+'|'+str(site)
        cell_node='era5|'+str(cell)
        union(site_node,cell_node)
        root=find(site_node)
        members.setdefault(root,set()).update((site_node,cell_node))
        row_nodes.append(site_node)
    component_nodes={}
    for node in list(parent):
        component_nodes.setdefault(find(node),set()).add(node)
    labels={root:'block-'+hashlib.sha256('\n'.join(sorted(nodes)).encode('utf-8')).hexdigest()[:16]
            for root,nodes in component_nodes.items()}
    return frame.assign(validation_block=[labels[find(node)] for node in row_nodes])

def splits(frame):
    groups=blocks(frame)
    if groups.nunique()<3:raise ValueError('En az üç bağımsız mekânsal blok gerekli')
    return list(GroupKFold(n_splits=min(3,groups.nunique())).split(frame,groups=groups))

def select(model,name,train,features,city,group):
    grid={'Ridge':{'ridge__alpha':[1.,10.,100.]},
          'RandomForest':{'min_samples_leaf':[5,15]},
          'XGBoost':{'max_depth':[2,3]}}.get(name)
    if grid is None:return model,[]
    independent_blocks=int(blocks(train).nunique())
    if independent_blocks<3:
        # Keep predeclared estimator settings; never use the outer test set to compensate.
        return model,[dict(city=city,group=group,model=name,fold=None,params="fixed-predeclared-defaults",
            train_n=len(train),validation_n=0,rmse=np.nan,selection_status="skipped_insufficient_independent_blocks",
            independent_blocks=independent_blocks,reason="At least three independent site/native-pixel components are required for inner CV.")]
    rows=[];best=None
    for params in ParameterGrid(grid):
        errors=[]
        for fold,(a,b) in enumerate(splits(train)):
            fitted=clone(model).set_params(**params)
            fitted.fit(train.iloc[a][features],train.iloc[a].lst)
            scores=metrics(train.iloc[b].lst,fitted.predict(train.iloc[b][features]))
            errors.append(scores['rmse'])
            rows.append(dict(city=city,group=group,model=name,fold=fold,params=json.dumps(params,sort_keys=True),
                             train_n=len(a),validation_n=len(b),rmse=scores['rmse'],
                             selection_status="completed",independent_blocks=independent_blocks,reason=""))
        value=float(np.mean(errors))
        if best is None or value<best[0]:best=(value,params)
    return clone(model).set_params(**best[1]),rows
