"use strict";

const careForm = byId("care-search");
const careResults = byId("care-results");
let searchId = 0;
const tabs=careForm.querySelector?.(".facility-tabs");
if(tabs){
  const kind=byId("kind");
  for(const option of kind.options){
    const b=element("button",option.textContent);
    b.type="button";
    b.onclick=()=>{kind.value=option.value;kind.dispatchEvent(new Event("change"));};
    tabs.append(b);
  }
  function sync(){
    [...tabs.children].forEach((b,i)=>b.setAttribute("aria-pressed",String(kind.selectedIndex===i)));
  }
  kind.onchange=sync;
  sync();
  tabs.hidden=false;
}
function overview(rows){
  const points=rows.filter(r=>Number.isFinite(r.latitude)&&Number.isFinite(r.longitude));
  if(!points.length)return;
  const box=element("details","","geo");
  const plot=element("div","","geo-plot");
  box.append(element("summary","Show relative locations"),element("p","North up · Numbered listings with coordinates only. Points can overlap. Open Directions for a street map."),plot);
  const x=points.map(r=>r.longitude),y=points.map(r=>r.latitude);
  const at=(a,v)=>Math.max(...a)===Math.min(...a)?50:10+80*(v-Math.min(...a))/(Math.max(...a)-Math.min(...a));
  for(const r of points){
    const i=rows.indexOf(r);
    const pin=element("button",String(i+1));
    pin.type="button";
    pin.title=r.name;
    pin.setAttribute("aria-label","Select "+r.name);
    pin.style.left=at(x,r.longitude)+"%";
    pin.style.bottom=at(y,r.latitude)+"%";
    pin.onclick=()=>{
      const select=byId("pick-"+i);
      if(select.getAttribute("aria-pressed")!=="true")select.click();
      select.focus();
    };
    plot.append(pin);
  }
  careResults.append(box);
}

function beginSearch() {
  byId("sorting").hidden = true;
  careResults.setAttribute?.("aria-busy","true");
  if(byId("facility-query"))byId("facility-query").value="";
  if(careForm.querySelector)careForm.querySelector("button.primary").setAttribute("aria-busy","true");
  careForm.querySelectorAll("button").forEach(button => button.disabled = true);
  byId("area").disabled = byId("kind").disabled = byId("radius").disabled = true;
  byId("sort").value = "original";
  return ++searchId;
}
function finishSearch() {
  careResults.removeAttribute?.("aria-busy");
  careForm.querySelector?.("button.primary").removeAttribute("aria-busy");
  byId("area").disabled = byId("kind").disabled = byId("radius").disabled = false;
  const target = byId("sorting").hidden ? careResults : byId("sorting");
  target.scrollIntoView({block:"start"});
  careForm.querySelectorAll("button").forEach(button => button.disabled = false);
}

async function findCare(location, id) {
  if (id !== searchId) return;
  careResults.textContent = "Searching regional listings…";
  const category = byId("kind").selectedOptions[0].textContent;
  try {
    const result = await post("care", {kind:byId("kind").value, location, radius:Number(byId("radius").value)});
    if (id !== searchId) return;
    careResults.replaceChildren();
    if (!result.places.length) {
      careResults.textContent = "No displayable listings found. Try a different area.";
      return;
    }
    byId("sort").options[0].text = location.area ? "Directory order" : "Nearest first";
    byId("sorting").hidden = false;
    const showResults = () => {
      const term=byId("facility-query").value.toLowerCase().trim();
      const rows=result.places.filter(item=>[item.name,item.address].join(" ").toLowerCase().includes(term));
      if(!rows.length){
        careResults.textContent="No matching facilities in these listings. Clear the filter or try another area.";
        return;
      }
      if (byId("sort").value === "name") rows.sort((a,b) => a.name.localeCompare(b.name));
      careResults.replaceChildren(element("h2", category + " results (" + rows.length + ")"
        + (location.area ? " in " + location.area : " near your device")));
      overview(rows);
      for (const [i,item] of rows.entries()) {
        const card = element("article", "", "source");
        card.append(element("strong", item.name), element("p", item.address || "Street address unavailable"));
        if (item.latitude != null) card.append(element("p", item.latitude + ", " + item.longitude));
        if (item.distance != null) card.append(element("p", "Approx. " + item.distance + " km straight line"));
        if (item.phone) card.append(element("p", "Listed phone · " + item.phone));
        if (item.hours) card.append(element("p", "Listed hours · " + item.hours.join(" · ")));
        const link = element("a", "Directions ↗");
        link.href = item.directions;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        const pick=element("button","Select "+(i+1),"pick-place");
        pick.id="pick-"+i;
        pick.setAttribute("aria-pressed","false");
        pick.onclick=()=>{
          const selected=pick.getAttribute("aria-pressed")==="true";
          for(const b of careResults.querySelectorAll(".pick-place"))b.setAttribute("aria-pressed","false");
          pick.setAttribute("aria-pressed",String(!selected));
        };
        card.append(pick,link);
        if (item.source) {
          const source = element("a", "OSM record ↗");
          source.href = item.source;
          source.target = "_blank";
          source.rel = "noopener noreferrer";
          card.append(" · ", source);
        }
        careResults.append(card);
      }
    };
    byId("facility-query").oninput=showResults;
    byId("sort").onchange = showResults;
    showResults();
  } catch (error) {
    if (id === searchId) careResults.textContent = error.message;
  } finally {
    if (id === searchId) finishSearch();
  }
}

careForm.onsubmit = event => {
  event.preventDefault();
  findCare({area:byId("area").value.trim()}, beginSearch());
};
byId("locate").onclick = () => {
  const id = beginSearch();
  const denied = () => {
    if (id !== searchId) return;
    careResults.textContent = "Location unavailable or denied. Enter a city or postal code instead.";
    finishSearch();
  };
  if (!navigator.geolocation) return denied();
  careResults.textContent = "Waiting for location permission…";
  navigator.geolocation.getCurrentPosition(position => {
    const {latitude, longitude} = position.coords;
    findCare({latitude, longitude}, id);
  }, denied, {timeout:8000, maximumAge:0});
};
