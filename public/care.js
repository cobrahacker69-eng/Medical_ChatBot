(()=>{
"use strict";
const careForm=byId("care-search"), results=byId("care-results");
const area=byId("area"), kind=byId("kind"), radius=byId("radius"), sort=byId("sort");
const query=byId("facility-query"), locate=byId("locate");
let sequence=0, delay, centre, current=[], page=0, active=false, positionSource="";
const tabs=careForm.querySelector?.(".facility-tabs");
const map=typeof window!=="undefined"&&window.directoryMap?.(choose,point=>near(point,"Map centre"));
function setCareBusy(value){
  careForm.querySelectorAll("button:not(#clear-care)").forEach(b=>b.disabled=value);
  area.disabled=kind.disabled=radius.disabled=locate.disabled=value;
  if(query)query.disabled=value&&!active;
  results.setAttribute?.("aria-busy",String(value));
  if(query){
    sort.disabled=value;
    byId("search-centre").disabled=value;
    careForm.querySelector("button.primary").setAttribute("aria-busy",String(value));
  }
}
function hideResults(){
  current=[];
  results.textContent="";
  byId("sorting").hidden=true;
  byId("pages").hidden=byId("map-disclosure").hidden=true;
  map?.update([],null);
}
function reset(){
  ++sequence;if(delay)clearTimeout(delay);setCareBusy(false);hideResults();
  centre=null;positionSource="";active=false;page=0;
  query.value=byId("lat").value=byId("lon").value="";
  area.value=area.defaultValue;area.required=true;
  radius.value="10";sort.value="original";sort.options[2].disabled=true;
  kind.value="hospital";syncTabs();
  byId("pin-entry").open=false;
  byId("local-names").replaceChildren();
  results.textContent="Location cleared. Choose an area or search near a point.";
}
function syncTabs(){
  [...tabs.children].forEach((b,i)=>b.setAttribute("aria-pressed",String(kind.selectedIndex===i)));
}
function link(title,url){
  const a=element("a",title);
  a.href=url;a.rel="noopener noreferrer";a.target="_blank";
  return a;
}
function details(r){
  const box=element("div","","care-detail");
  if(Number.isFinite(r.latitude)&&Number.isFinite(r.longitude)){
    box.append(element("small","Mapped point · "+r.latitude+", "+r.longitude));
    const routes=element("div","","care-routes");
    const dest=r.latitude+","+r.longitude;
    routes.append(link("OSM directions ↗","https://www.openstreetmap.org/directions?to="+encodeURIComponent(dest)));
    for(const [mode,title] of [["driving","Drive"],["walking","Walk"],["transit","Transit"]]){
      const url=new URL("https://www.google.com/maps/dir/");
      url.search=new URLSearchParams({api:"1",destination:dest,travelmode:mode});
      routes.append(link(title+" ↗",url.href));
    }
    box.append(routes,element("small","Drive, Walk and Transit open Google Maps with the destination only. Routes depend on provider coverage."));
  }
  if(r.phone){
    const phones=element("p","Listed phone · ");
    for(const number of r.phone.split(";")){
      const digits=number.trim().replace(/[ ()-]/g,"");
      if(/^\+?\d{7,15}$/.test(digits)){
        const a=element("a",number.trim());a.href="tel:"+digits;phones.append(a," ");
      }else phones.append(number," ");
    }
    box.append(phones);
  }else box.append(element("p","Phone unavailable"));
  if(r.website&&r.website.startsWith("https://"))box.append(link("Listed website ↗",r.website));
  if(r.hours)box.append(element("p","Listed hours (unconfirmed) · "+r.hours.join(" · ")));
  if(r.specialties?.length)box.append(element("p","Source tags · "+r.specialties.join(", ")));
  if(r.categoryConflict)box.append(element("p","Conflicting facility types in the source. Check directly."));
  if(r.source&&/^https:\/\/www\.openstreetmap\.org\/(node|way)\/\d+$/.test(r.source))
    box.append(link("OSM record ↗",r.source));
  box.append(element("small","Snapshot "+(r.snapshot?.slice(0,10)||"unknown")+" · Imported "+(r.imported?.slice(0,10)||"unknown")+
    " · "+(r.coordinateSource||"location unavailable")+". All fields are directory entries, not independently verified."));
  if(r.missing?.length)box.append(element("small","Missing from extract · "+r.missing.join(", ")));
  return box;
}
function choose(index,fromMap=false){
  if(!current[index]||!byId("pick-"+index))return;
  current.forEach((r,i)=>{
    const b=byId("pick-"+i), selected=index===i;
    b.setAttribute("aria-pressed",String(selected));
    b.setAttribute("aria-expanded",String(selected));
    byId("detail-"+i).hidden=!selected;
  });
  map?.highlight(index,!fromMap);
  if(fromMap)byId("pick-"+index).focus({preventScroll:false});
}
function render(data){
  current=data.places;
  const total=data.total??current.length;
  if(!current.length){
    hideResults();
    results.textContent=query.value?"No matching facilities. Change the name or clear filters.":"No displayable listings found. Try another area or radius.";
    return;
  }
  const label=centre?positionSource+" · "+radius.value+" km radius":area.value;
  results.replaceChildren(element("h2",total+" "+(kind.value==="hospital"?"hospital":"clinic")+(total===1?"":"s")+" · "+label));
  if(centre)results.append(element("small","Blue point = search centre · Straight-line distance, not road distance or travel time."));
  current.forEach((r,i)=>{
    const card=element("article","","source");
    const b=element("button","","pick-place");
    b.type="button";b.id="pick-"+i;
    b.setAttribute("aria-pressed","false");b.setAttribute("aria-expanded","false");
    b.setAttribute("aria-controls","detail-"+i);
    b.append(element("span",(kind.value==="hospital"?"H":"C")+(i+1),"pin-count"),element("strong",r.name));
    b.onclick=()=>{
      if(b.getAttribute("aria-expanded")==="true"){
        b.setAttribute("aria-expanded","false");b.setAttribute("aria-pressed","false");
        byId("detail-"+i).hidden=true;map?.highlight(null,false);
      }else choose(i);
    };
    const extra=details(r);extra.id="detail-"+i;extra.hidden=true;
    card.append(b,element("p",r.address||"Address unavailable"));
    if(r.distance!=null)card.append(element("small",r.distance+" km straight line"));
    card.append(extra);results.append(card);
  });
  byId("sorting").hidden=false;
  byId("map-disclosure").hidden=false;
  byId("pages").hidden=total<=10;
  byId("prev-page").disabled=page===0;
  byId("next-page").disabled=page+current.length>=total;
  byId("page-number").textContent=(page+1)+"–"+(page+current.length)+" of "+total;
  map?.update(current,centre);
}
async function search(offset=0,scroll=false){
  if(delay)clearTimeout(delay);
  if(!centre&&!area.value.trim()){area.reportValidity();return;}
  const id=++sequence;
  active=true;page=offset;
  setCareBusy(true);byId("pages").hidden=true;
  results.textContent="Searching local directory…";
  const location=centre||{area:area.value.trim()};
  sort.options[2].disabled=!centre;
  try{
    const data=await post("care",{location,kind:kind.value,radius:Number(radius.value),
      query:query.value.trim(),order:sort.value,offset});
    if(id!==sequence)return;
    render(data);
  }catch(error){
    if(id!==sequence)return;
    hideResults();results.textContent=error.message+" ";
    const retry=element("button","Retry");
    retry.onclick=()=>search(offset);
    results.append(retry);
  }finally{
    if(id===sequence){
      setCareBusy(false);
      if(scroll)(current.length?byId("sorting"):results).scrollIntoView({block:"start"});
    }
  }
}
function near(point,source){
  centre=point;positionSource=source;
  area.value="";area.required=false;
  if(source!=="Selected point")byId("lat").value=byId("lon").value="";
  sort.value="distance";search(0,true);
}
careForm.onsubmit=e=>{
  e.preventDefault();
  if(area.value.trim()){
    centre=null;positionSource="";
    if(sort.value==="distance")sort.value="original";
  }
  search(0,true);
};
locate.onclick=()=>{
  const ticket=++sequence;
  if(delay)clearTimeout(delay);
  if(query){hideResults();centre=null;active=false;area.required=true;}
  setCareBusy(true);results.textContent="Waiting for location permission…";
  const denied=()=>{
    if(ticket!==sequence)return;
    setCareBusy(false);
    results.textContent="Location unavailable or denied. Enter a city or postal code instead.";
    results.scrollIntoView({block:"nearest"});
  };
  if(!navigator.geolocation)return denied();
  navigator.geolocation.getCurrentPosition(({coords})=>{
    if(ticket===sequence)near({latitude:coords.latitude,longitude:coords.longitude},"Device location");
  },denied,{timeout:8000,maximumAge:0});
};
if(tabs){
  const names=JSON.parse(byId("catalog").content.textContent);
  const category=new URLSearchParams(location.search).get("kind");
  if(category==="clinic")kind.value="medical_clinic";
  for(const option of kind.options){
    const b=element("button",option.textContent);
    b.type="button";
    b.onclick=()=>{kind.value=option.value;kind.dispatchEvent(new Event("change"));};
    tabs.append(b);
  }
  kind.closest("label").hidden=true;
  tabs.hidden=false;syncTabs();
  function suggest(){
    const term=query.value.toLowerCase().trim();
    const found=term?names[kind.value].filter(n=>n.toLowerCase().includes(term)).slice(0,8):[];
    byId("local-names").replaceChildren(...found.map(n=>new Option(n,n)));
  }
  kind.onchange=()=>{syncTabs();suggest();if(active)search();};
  sort.onchange=()=>search();
  radius.onchange=()=>{if(centre)search();};
  query.oninput=()=>{
    suggest();++sequence;setCareBusy(false);if(delay)clearTimeout(delay);
    if(centre||area.value.trim())delay=setTimeout(()=>search(),340);
  };
  area.oninput=()=>{
    centre=null;positionSource="";area.required=true;
    byId("lat").value=byId("lon").value="";
    if(delay)clearTimeout(delay);active=false;hideResults();
    if(sort.value==="distance")sort.value="original";
  };
  byId("use-pin").onclick=()=>{
    const [a,b]=["lat","lon"].map(id=>byId(id).value.trim());
    if(![a,b].every(s=>/^[+-]?\d+(?:\.\d+)?$/.test(s))||Math.abs(+a)>90||Math.abs(+b)>180){
      hideResults();results.textContent="Enter valid latitude and longitude.";return;
    }
    near({latitude:+a,longitude:+b},"Selected point");
  };
  byId("prev-page").onclick=()=>search(page-10,true);
  byId("next-page").onclick=()=>search(page+10,true);
  byId("clear-care").onclick=()=>{reset();area.required=true;area.focus();};
  if(!map)byId("show-map").hidden=true;
  addEventListener("pagehide",reset);
}
})();
