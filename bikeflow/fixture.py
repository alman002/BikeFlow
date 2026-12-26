"""Generate an original fictional station network and fit it for the offline tour."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from .experiment import Models,busy_ids,SPLIT,START,ROOT

def build():
    rng=np.random.default_rng(417)
    streets=["Alder","Bay","Beech","Birch","Bridge","Cedar","Canal","Elm","Ferry","Grove","Harbor","Hill","Maple","Oak","Orchard","Pine","Quay","Rail","Spruce","Water","Wharf","Willow","York","Mill"]
    suffixes=["Green","Square","Terrace","Yard"]
    centers=[(40.720,-74.069),(40.729,-74.052),(40.738,-74.039),(40.745,-74.033)]
    groups=[];sites=[]
    for i,n in enumerate(streets):
        j=i%4
        point=centers[j]+rng.normal(0,[.0035,.0042])
        site={"id":f"SIM-{i+1:02d}","name":f"{n} {suffixes[(i//4+j)%4]}","lat":round(point[0],5),"lon":round(point[1],5)}
        stamps=pd.date_range(START,SPLIT,inclusive="left",freq="h")
        h=stamps.hour.to_numpy();dow=stamps.dayofweek.to_numpy()
        scale=rng.uniform(.55,1.7)
        rate=scale*(.18+(.7+1.4*(j==1))*np.exp(-((h-8)/2.5)**2)*(dow<5)+(1.3+.9*(j==0))*np.exp(-((h-17)/3)**2)+1.1*np.exp(-((h-13)/4.5)**2)*(dow>=5))
        groups.append(pd.DataFrame({"station":site["id"],"ts":stamps,"y":rng.poisson(rate)}));sites.append(site)
    train=pd.concat(groups,ignore_index=True); model=Models().fit(train); busy=busy_ids(train)
    for s in sites:
        _,p=model.predict(pd.DataFrame({"station":s["id"],"ts":pd.date_range("2024-01-29",periods=168,freq="h")}))
        s.update(p=np.round(p,3).tolist(),busy=s["id"] in busy)
    return {"period":"Seed 417","mode":"synthetic","stations":sites}

if __name__=="__main__":
    (ROOT/"web/atlas.json").write_text(json.dumps(build(),separators=(",",":"))+"\n")
