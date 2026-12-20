// Run with node --test tests/care.test.js. No browser permissions or network needed.
const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");

function fixture(getCurrentPosition) {
  const nodes = {"care-search": {querySelectorAll:()=>[]}, "care-results": {scrollIntoView(){}},
    sorting:{}, sort:{}, area:{}, kind:{selectedOptions:[{textContent:"Clinic"}]}, radius:{}, locate: {}, care: {addEventListener() {}}};
  const context = {
    byId: id => nodes[id],
    navigator: {geolocation: {getCurrentPosition}},
    post: () => assert.fail("No search after denial")
  };
  vm.runInNewContext(fs.readFileSync("public/care.js", "utf8"), context);
  return nodes;
}

test("no location request on page load, denial offers manual entry", () => {
  let calls = 0;
  const nodes = fixture((success, denied) => { calls++; denied(); });
  assert.equal(calls, 0);
  nodes.locate.onclick();
  assert.equal(calls, 1);
  assert.match(nodes["care-results"].textContent, /denied.*city/);
});
