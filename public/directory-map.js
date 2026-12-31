/* Only loaded on /care. Street tiles require a separate explicit action. */
window.directoryMap = function(select, around) {
  const el=id=>document.getElementById(id);
  const pane=el("map-pane"), open=el("show-map"), status=el("map-status");
  const pins=new Map();
  let map, layer, origin, rows=[], selected, timeout, group;
  function removeTiles(){
    clearTimeout(timeout);
    if(layer){layer.remove();layer.off();layer=null;}
  }
  function failed(){
    removeTiles();
    status.textContent="Street tiles unavailable. Use the listings or retry. Pins show coordinates only.";
    el("retry-map").hidden=false;
  }
  function tiles(){
    removeTiles();
    status.textContent="Loading street map…";
    el("retry-map").hidden=true;
    layer=L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",{
      maxZoom:18,minZoom:10,noWrap:true,keepBuffer:0,updateWhenIdle:true,
      referrerPolicy:"origin",crossOrigin:"anonymous"
    });
    const current=layer;
    layer.on("loading",()=>{
      clearTimeout(timeout);
      timeout=setTimeout(()=>{if(layer===current)failed();},10000);
    }).on("load",()=>{
      clearTimeout(timeout);
      status.textContent="Map ready · Straight-line distances only";
    }).on("tileerror",()=>{if(layer===current)failed();});
    layer.addTo(map);
  }
  function fit(){
    const points=rows.map(r=>[r.latitude,r.longitude]);
    if(origin)points.push([origin.latitude,origin.longitude]);
    if(points.length)map.fitBounds(points,{padding:[36,36],maxZoom:16,animate:false});
  }
  function highlight(index,pan){
    selected=index;
    if(!map)return;
    pins.forEach((pin,i)=>{
      pin.getElement()?.classList.toggle("chosen",index===i);
      pin.setZIndexOffset(index===i?1000:0);
    });
    const record=rows[index];
    el("map-picked").textContent=record?(index+1)+" · "+record.name:"Choose a listing or a numbered marker.";
    el("back-list").disabled=!record;
    if(pan&&pins.has(index))map.panTo(pins.get(index).getLatLng(),{animate:false});
  }
  function render(){
    if(!map)return;
    group.clearLayers();pins.clear();fit();
    const used=new Map();
    rows.forEach((r,i)=>{
      if(!Number.isFinite(r.latitude)||!Number.isFinite(r.longitude))return;
      const position=[r.latitude,r.longitude], key=position.join(",");
      const overlap=used.get(key)||0;
      used.set(key,overlap+1);
      const label=(i+1)+" · "+r.name;
      const badge=document.createElement("span");
      badge.textContent=(r.category==="clinic"?"C":"H")+(i+1);
      const marker=L.marker(position,{title:label,keyboard:true,icon:L.divIcon({
        className:"care-pin "+(r.category==="clinic"?"clinic":"hospital"),
        iconSize:[38,38],iconAnchor:[19+overlap*35,38],html:badge
      })}).addTo(group);
      const node=marker.getElement();
      node.setAttribute("aria-label",label);
      node.addEventListener("keydown",e=>{
        if(["Enter"," "].includes(e.key)){e.preventDefault();e.stopPropagation();select(i,true);}
      });
      marker.on("click",()=>select(i,true));
      pins.set(i,marker);
    });
    if(origin)L.circleMarker([origin.latitude,origin.longitude],{radius:8,weight:3,
      color:"#fff",fillColor:"#155bd4",fillOpacity:1,interactive:false}).addTo(group);
    highlight(selected,false);
  }
  function close(){
    removeTiles();
    if(map)map.remove();
    map=group=null;pins.clear();
    pane.hidden=true;open.setAttribute("aria-expanded","false");open.textContent="Show map";
    el("directory-grid").classList.remove("mapped");
  }
  function show(){
    if(map)return;
    pane.hidden=false;
    el("directory-grid").classList.add("mapped");
    open.setAttribute("aria-expanded","true");open.textContent="Hide map";
    if(!window.L){
      status.textContent="Map library unavailable. Listings and directions still work.";
      for(const id of ["fit-map","reset-map","search-centre","back-list"])el(id).disabled=true;
      return;
    }
    map=L.map("care-map",{minZoom:10,maxZoom:18,zoomAnimation:false,fadeAnimation:false,
      markerZoomAnimation:false,inertia:false,scrollWheelZoom:false,
      maxBounds:[[12.70,77.30],[13.27,77.92]]});
    map.attributionControl.setPrefix(false);
    map.attributionControl.addAttribution('© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a>');
    group=L.layerGroup().addTo(map);
    render();tiles();
    pane.scrollIntoView({block:"nearest"});
    el("care-map").focus({preventScroll:true});
  }
  open.onclick=()=>pane.hidden?show():close();
  el("retry-map").onclick=tiles;
  el("close-map").onclick=()=>{close();open.focus();};
  el("fit-map").onclick=fit;
  el("reset-map").onclick=()=>map.setView([12.985,77.61],10,{animate:false});
  el("search-centre").onclick=()=>{const c=map.getCenter();around({latitude:c.lat,longitude:c.lng});};
  el("back-list").onclick=()=>el("pick-"+selected)?.focus();
  return {highlight,close,update(records,point){
    rows=records;origin=point;selected=null;
    if(!rows.length)close();else render();
  }};
};
