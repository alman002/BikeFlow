"""Optional: refresh the public-domain U.S. Census TIGERweb water geometry."""
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
from shapely import make_valid
from shapely.geometry import box,mapping,shape
q=dict(where="1=1",geometry="-74.11,40.69,-73.99,40.775",geometryType="esriGeometryEnvelope",inSR="4326",outSR="4326",outFields="NAME",spatialRel="esriSpatialRelIntersects",maxAllowableOffset="0.00016",geometryPrecision=5,f="geojson")
url="https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Hydro/MapServer/1/query?"+urlencode(q)
with urlopen(url,timeout=45) as response: data=json.load(response)
features=[]
for item in data["features"]:
    geom=make_valid(shape(item["geometry"])).intersection(box(-74.16,40.65,-73.95,40.82))
    parts=list(geom.geoms) if geom.geom_type=="GeometryCollection" else [geom]
    for part in parts:
        if part.geom_type in ("Polygon","MultiPolygon") and part.area>0.000001:
            features.append({"type":"Feature","properties":{},"geometry":mapping(part)})
Path(__file__).resolve().parents[1].joinpath("web/water.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features},separators=(",",":")))
