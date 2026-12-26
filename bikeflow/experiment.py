"""Reproduce the January 2024 Jersey City/Hoboken station-demand benchmark."""
from __future__ import annotations
import argparse, hashlib, json, math, shutil, sys, urllib.request, zipfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import PoissonRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from threadpoolctl import threadpool_limits

ROOT=Path(__file__).resolve().parents[1]
URL="https://s3.amazonaws.com/tripdata/JC-202401-citibike-tripdata.csv.zip"
SHA="d59d149f200fb81e204099afb0f76f1b02267bb2d605e92309e6f9974b176e15"
MEMBER="JC-202401-citibike-tripdata.csv"
START, SPLIT, END=map(pd.Timestamp,["2024-01-01","2024-01-25","2024-02-01"])

def get_csv(cache):
    cache.mkdir(parents=True,exist_ok=True)
    archive=cache/(MEMBER+".zip")
    if not archive.exists():
        tmp=archive.with_suffix(".part")
        with urllib.request.urlopen(URL,timeout=60) as r,tmp.open("wb") as f:
            shutil.copyfileobj(r,f)
        if hashlib.sha256(tmp.read_bytes()).hexdigest()!=SHA: raise ValueError("Download hash differs; do not use unexpected data")
        tmp.replace(archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=SHA: raise ValueError("Unexpected archive hash")
    csv=cache/MEMBER
    with zipfile.ZipFile(archive) as z, z.open(MEMBER) as src, csv.open("wb") as dst:
        shutil.copyfileobj(src,dst)
    return csv

def transform(con, start=START, end=END):
    """Build an inclusive-start, exclusive-end panel and verify conservation."""
    con.execute("create temp table cfg as select ?::timestamp month_start, ?::timestamp month_end",[start,end])
    con.execute((ROOT/"sql/station_hours.sql").read_text())
    panel=con.sql("select * from hour_grid order by station,ts").df()
    valid=con.sql("select count(*) from valid").fetchone()[0]
    if int(panel.y.sum())!=valid: raise AssertionError("Trip conservation failed")
    return panel,valid

def clock_frame(df):
    ts=df.ts.dt
    return pd.DataFrame({"s":df.station.astype(str),"dow":ts.dayofweek,"hour":ts.hour},index=df.index)

def features(df):
    f=clock_frame(df); h=f.hour
    period=np.select([h<6,h<10,h<16,h<20],["night","am","day","pm"],default="eve")
    weekend=np.where(f.dow>=5,"end","work")
    return pd.DataFrame({"station":f.s,"weekhour":f.dow.astype(str)+":"+h.astype(str),
        "station_period":f.s+":"+weekend+":"+period},index=f.index)

class Models:
    """Train both estimators on the caller's pre-cutoff rows only."""
    def fit(self, train):
        if train.empty: raise ValueError("Empty training data")
        f=clock_frame(train).assign(y=train.y)
        self.means=f.groupby(["s","dow","hour"]).y.mean()
        self.station_means=f.groupby("s").y.mean()
        self.mean=float(f.y.mean())
        self.reg=make_pipeline(OneHotEncoder(handle_unknown="ignore"),
            PoissonRegressor(alpha=.0005,max_iter=500,tol=1e-7))
        with threadpool_limits(limits=1):
            self.reg.fit(features(train),train.y)
        return self
    def predict(self, df):
        f=clock_frame(df)
        avg=self.means.reindex(pd.MultiIndex.from_frame(f[["s","dow","hour"]])).to_numpy()
        fallback=f.s.map(self.station_means).fillna(self.mean).to_numpy()
        return np.where(np.isnan(avg),fallback,avg),self.reg.predict(features(df))

def busy_ids(train):
    totals=train.groupby("station").y.sum().sort_index().sort_values(ascending=False,kind="stable")
    return totals.head(math.ceil(len(totals)*.2)).index.tolist()

def scores(y,base,model):
    return {"n":int(len(y)),"station_weekhour_mae":round(float(np.abs(y-base).mean()),6),
            "poisson_mae":round(float(np.abs(y-model).mean()),6)}

def run(csv, out, web):
    con=duckdb.connect()
    try:
        con.read_csv(str(csv),all_varchar=True).create_view("trips")
        panel,n=transform(con); train=panel[panel.ts<SPLIT].copy(); test=panel[panel.ts>=SPLIT].copy()
        known=set(train.groupby("station").y.sum().loc[lambda v:v>0].index)
        # Panel includes new test-only stations for conservation, but they cannot be known at forecast time.
        heldout_new=int(test.loc[~test.station.isin(known),"y"].sum())
        train=train[train.station.isin(known)]; test=test[test.station.isin(known)].copy()
        model=Models().fit(train); base,pred=model.predict(test); busy=busy_ids(train)
        mask=test.station.isin(busy).to_numpy(); y=test.y.to_numpy()
        metadata=con.execute("""select station,mode(name order by name) as name,
          median(lat) filter(where isfinite(lat) and lat between 40 and 41) as lat,
          median(lon) filter(where isfinite(lon) and lon between -75 and -73) as lon
          from valid where started<? group by station order by station""",[SPLIT]).df()
        # One generic Monday-Sunday model-generated profile; publication is an analysis, not a ride dataset.
        records=[]
        for t in metadata.itertuples():
            if pd.isna(t.lat) or pd.isna(t.lon): continue
            days=pd.DataFrame({"station":t.station,"ts":pd.date_range("2024-01-29",periods=168,freq="h")})
            _,pr=model.predict(days)
            records.append({"id":t.station,"name":t.name or t.station,"lat":round(t.lat,5),"lon":round(t.lon,5),
                            "busy":t.station in busy,"p":np.round(pr,3).tolist()})
        m={"period":"2024-01","source_url":URL,"archive_bytes":1883296,"sha256":SHA,
           "scope":"NJ origin IDs matching (JC|HB)[0-9]+","split":"2024-01-25T00:00:00",
           "raw_records":int(con.sql("select count(*) from parsed").fetchone()[0]),
           "valid_trips":n,"panel_departures":int(panel.y.sum()),"panel_rows":len(panel),
           "zero_station_hours":int((panel.y==0).sum()),"stations":len(known),
           "train_hours_per_station":576,"test_hours_per_station":168,"cold_start_test_departures_excluded":heldout_new,
           "busy_stations":busy,"overall":scores(y,base,pred),"busy":scores(y[mask],base[mask],pred[mask]),
           "software":{"python":sys.version.split()[0],"scikit-learn":sklearn.__version__,"duckdb":duckdb.__version__,"numpy":np.__version__,"pandas":pd.__version__},
           "example":{"station":records[0]["id"],"monday_08_forecast":records[0]["p"][8]}}
        out.mkdir(parents=True,exist_ok=True);web.mkdir(parents=True,exist_ok=True)
        (out/"metrics.json").write_text(json.dumps(m,indent=2,ensure_ascii=False)+"\n")
        (web/"local-atlas.json").write_text(json.dumps({"period":"January 2024","mode":"observed","stations":records},ensure_ascii=False,separators=(",",":"))+"\n")
        print(json.dumps(m,indent=2))
    finally: con.close()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",type=Path,default=ROOT/".cache");p.add_argument("--out",type=Path,default=ROOT/"results")
    p.add_argument("--web",type=Path,default=ROOT/"web");args=p.parse_args()
    run(get_csv(args.cache),args.out,args.web)

if __name__=="__main__": main()
