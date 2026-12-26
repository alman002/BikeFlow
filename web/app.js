"use strict";
const $=id=>document.getElementById(id), days=["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"];
const option=(sel,v,t)=>{const o=document.createElement("option");o.value=v;o.textContent=t;sel.append(o);};
const hour=h=>String(h).padStart(2,"0")+":00";
const colors=["#bedfcf","#58b598","#167f78","#243f68"];
async function boot(){
 const d=await (await fetch("atlas.json")).json(), realRequested=new URLSearchParams(location.search).get("layer")==="research";
 const a=realRequested?await (async()=>{const r=await fetch("local-atlas.json");if(!r.ok)throw Error("Research map has not been built. Run python -m bikeflow.experiment first, or open the default demo.");return r.json();})():d;
 const real=a.mode==="observed", items=a.stations, markers=new Map();let active=items.find(s=>s.busy)?.id||items[0].id;
 $("layer").textContent=real?"January 2024 · research fit":"Synthetic · offline tour";$("network").textContent=items.length+" stations";
 $("context").textContent=real?"Jersey City + Hoboken · modeled from January 2024 departures.":"Fictional station network on a real NJ shoreline. Not the January benchmark.";
 days.forEach((t,i)=>option($("day"),i,t));items.forEach(s=>option($("station"),s.id,s.name));$("station").value=active;
 const map=L.map("map",{scrollWheelZoom:false,minZoom:11,maxZoom:16,zoomSnap:.25,zoomDelta:.5,attributionControl:true,preferCanvas:false,zoomAnimation:false});
 map.fitBounds(L.latLngBounds(items.map(s=>[s.lat,s.lon])).pad(.12),{padding:[12,12]});
 map.attributionControl.setPrefix(false);map.attributionControl.addAttribution("Water: U.S. Census Bureau · Leaflet");
 const water=await (await fetch("water.geojson")).json();L.geoJSON(water,{style:{stroke:false,fillColor:"#c3dedf",fillOpacity:1},interactive:false}).addTo(map);
 for(let i=-7410;i<=-7398;i++) L.polyline([[40.68,i/100],[40.78,i/100]],{color:"#86948d",weight:.7,opacity:.35,dashArray:"3 4",interactive:false}).addTo(map);
 for(let i=4069;i<=4077;i++) L.polyline([[i/100,-74.13],[i/100,-73.98]],{color:"#86948d",weight:.7,opacity:.35,dashArray:"3 4",interactive:false}).addTo(map);
 for(const [lat,lon,name,cls] of [[40.716,-74.062,"JERSEY CITY",""],[40.748,-74.041,"HOBOKEN",""],[40.737,-74.018,"Hudson River","river"]]) L.marker([lat,lon],{icon:L.divIcon({className:"geolabel "+cls,html:name,iconSize:[90,14]}),interactive:false,keyboard:false}).addTo(map);
 for(const s of items){let mk=L.circleMarker([s.lat,s.lon],{radius:5,fillOpacity:.92,weight:1,color:"#ffffff"}).addTo(map);
 const tip=document.createElement("span");tip.textContent=s.name;mk.bindTooltip(tip);mk.on("click",()=>{active=s.id;$("station").value=active;draw();});markers.set(s.id,mk);}

 L.control.scale({imperial:false,position:"bottomleft",maxWidth:80}).addTo(map);
 function draw(){const day=Number($("day").value),h=Number($("hour").value),ind=24*day+h,s=items.find(x=>x.id===active),series=s.p.slice(day*24,day*24+24);
 $("clock").textContent=hour(h);$("demand").textContent=s.p[ind].toFixed(2);$("identity").textContent=s.id+" · "+(s.busy?"High-volume training cohort":"Standard station");$("chartday").textContent=days[day];
 const peak=Math.max(...series),peakHour=series.indexOf(peak);$("peak").textContent=hour(peakHour)+" · "+peak.toFixed(2)+" rides";
 for(const x of items){const v=x.p[ind],sel=x.id===active,m=markers.get(x.id);
 m.setStyle({color:sel?"#e56d2a":"#fff",weight:sel?3:1.1,fillColor:colors[v<1?0:v<2?1:v<4?2:3]});m.setRadius((sel?6:4)+Math.min(8,1.7*Math.sqrt(v)));if(sel)m.bringToFront();}
 const svg=$("chart");svg.replaceChildren();svg.setAttribute("aria-label",days[day]+": peak "+hour(peakHour)+", "+peak.toFixed(2)+" expected rides.");
 const add=(tag,attr)=>{const n=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(attr))n.setAttribute(k,v);svg.append(n);};
 const max=Math.max(1,peak), y=v=>117-105*v/max,x=i=>4+i*312/23;
 [12,64,117].forEach(yy=>add("line",{x1:2,x2:319,y1:yy,y2:yy,stroke:"#dce5e1","stroke-dasharray":"3 4"}));
 const pts=series.map((v,i)=>x(i)+","+y(v)).join(" ");add("polygon",{points:"4,117 "+pts+" 316,117",fill:"#c4edda"});add("polyline",{points:pts,fill:"none",stroke:"#087561","stroke-width":3});add("line",{x1:x(h),x2:x(h),y1:4,y2:117,stroke:"#bc641f","stroke-dasharray":"3 3"});add("circle",{cx:x(h),cy:y(series[h]),r:4,fill:"#e77d37",stroke:"#fff","stroke-width":2});
 }
 $("hour").addEventListener("input",draw);$("day").addEventListener("change",draw);$("station").addEventListener("change",()=>{active=$("station").value;draw();});draw();document.body.dataset.ready="true";
}
boot().catch(e=>{$("err").textContent=e.message;});
