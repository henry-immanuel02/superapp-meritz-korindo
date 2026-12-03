import pandas as pd
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
RI_P = ['REINSURANCE_PREMIUM_'+s for s in ['BPPDAN','MAIPARK','QUOTASHARE','SURPLUS_1','FAC_OUT']]
RI_C = ['REINSURANCE_COMMISSION_'+s for s in ['BPPDAN','MAIPARK','QUOTASHARE','SURPLUS_1','FAC_OUT']]
GROSS = ['PREMIUM_GROSS','DISCOUNT','COMMISSION_INWARD_COINSURANCE','COMMISSION_INWARD_REINSURANCE','COMMISSION_BROKER','COMMISSION_AGENT','VAT']
REQUIRED = ['COB','INCEPTION','EXPIRY'] + GROSS + RI_P + RI_C

def add_ri(table):
    for name, cols in [('RI_PREMIUM',RI_P),('RI_COMM',RI_C)]:
        total = None
        for col in cols:
            v = pc.fill_null(pc.cast(table[col],pa.float64()),0.)
            total = v if total is None else pc.add(total,v)
        if name in table.column_names:
            table = table.set_column(table.column_names.index(name),name,total)
        else:
            table = table.append_column(name,total)
    return table

def calculate(table, as_at, years, inclusive_expiry=True):
    # Excel: expiry - inception + 1; monthly As At remains inclusive.
    # All source amounts are already IDR; no FX conversion.
    years = sorted(set(years))
    if not years: raise ValueError('Select at least one earned year.')
    cutoff = pd.Timestamp(as_at).normalize()+pd.Timedelta(days=1)
    if max(years)>pd.Timestamp(as_at).year: raise ValueError('Earned year cannot exceed As At year.')
    parts=[]
    for batch in table.select(['COB','INCEPTION','EXPIRY']+GROSS+['RI_PREMIUM','RI_COMM']).to_batches(max_chunksize=100000):
        d=batch.to_pandas()
        start=pd.to_datetime(d.INCEPTION,errors='coerce').dt.normalize()
        end=pd.to_datetime(d.EXPIRY,errors='coerce').dt.normalize()+pd.Timedelta(days=int(inclusive_expiry))
        duration=(end-start).dt.days
        invalid=start.isna()|end.isna()|(duration<=0)|d.COB.isna()|d.COB.astype(str).str.strip().eq('')
        if invalid.any(): raise ValueError(f'{invalid.sum():,} invalid dates, coverage durations or missing COB in a data batch. Correct source data before calculating.')
        amounts=d[GROSS+['RI_PREMIUM','RI_COMM']].apply(pd.to_numeric,errors='raise')
        if not np.isfinite(amounts.fillna(0).to_numpy(dtype=float)).all(): raise ValueError('Non-finite premium amount.')
        gross=amounts[GROSS].fillna(0).sum(axis=1)
        ri=-amounts.RI_PREMIUM.fillna(0)-amounts.RI_COMM.fillna(0)
        for y in years:
            lo=pd.Timestamp(y,1,1); hi=min(pd.Timestamp(y+1,1,1),cutoff)
            days=(end.clip(upper=hi)-start.clip(lower=lo)).dt.days.clip(lower=0)
            f=days/duration
            x=pd.DataFrame({'COB':d.COB,'YEAR':y,'GROSS_EARNED_PREMIUM':gross*f,'RI_EARNED_PREMIUM':ri*f})
            parts.append(x.groupby(['COB','YEAR'],as_index=False,observed=True).sum(numeric_only=True))
    cols=['COB','YEAR','GROSS_EARNED_PREMIUM','RI_EARNED_PREMIUM','NET_EARNED_PREMIUM']
    if not parts: return pd.DataFrame(columns=cols)
    result=pd.concat(parts).groupby(['COB','YEAR'],as_index=False,observed=True).sum(numeric_only=True)
    result['NET_EARNED_PREMIUM']=result.GROSS_EARNED_PREMIUM-result.RI_EARNED_PREMIUM
    return result[cols]
