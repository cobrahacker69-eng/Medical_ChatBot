"use strict";

const careForm = byId("care-search");
const careResults = byId("care-results");
let searchId = 0;

byId("care").addEventListener("close", () => {
  searchId++;
  careForm.reset();
  careResults.replaceChildren();
});

async function findCare(location, id) {
  if (id !== searchId) return;
  careResults.textContent = "Searching regional listings…";
  try {
    const result = await post("care", {kind:byId("kind").value, location, radius:Number(byId("radius").value)});
    if (id !== searchId) return;
    careResults.replaceChildren();
    if (!result.places.length) careResults.textContent = "No displayable listings found. Try a different area.";
    for (const item of result.places) {
      const card = element("article", "", "source");
      card.append(element("strong", item.name), element("p", item.address));
      if (item.latitude != null) card.append(element("p", item.latitude + ", " + item.longitude));
      if (item.distance != null) card.append(element("p", "Approx. " + item.distance + " km straight line"));
      if (item.phone) card.append(element("p", "Listed phone · " + item.phone));
      if (item.hours) card.append(element("p", "Listed hours · " + item.hours.join(" · ")));
      const link = element("a", "Directions ↗");
      link.href = item.directions;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      card.append(link);
      if (item.source) {
        const source = element("a", "OSM record ↗");
        source.href = item.source;
        source.target = "_blank";
        source.rel = "noopener noreferrer";
        card.append(" · ", source);
      }
      careResults.append(card);
    }
  } catch (error) {
    if (id === searchId) careResults.textContent = error.message;
  }
}

careForm.onsubmit = event => {
  event.preventDefault();
  findCare({area:byId("area").value.trim()}, ++searchId);
};
byId("locate").onclick = () => {
  const id = ++searchId;
  const denied = () => {
    if (id === searchId) careResults.textContent = "Location unavailable or denied. Enter a city or postal code instead.";
  };
  if (!navigator.geolocation) return denied();
  careResults.textContent = "Waiting for location permission…";
  navigator.geolocation.getCurrentPosition(position => {
    const {latitude, longitude} = position.coords;
    findCare({latitude, longitude}, id);
  }, denied, {timeout:8000, maximumAge:0});
};
