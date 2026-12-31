# Discovery inventory at ea83caa

Before implementation the local [audit](inventory.json) found 1,837 named Bengaluru OSM nodes, 864 hospitals and 973 clinics, all with valid coordinates. The Geofabrik southern-zone source timestamp was 2026-12-13T21:20:59Z and generation was 2026-12-14T11:09:01Z. The retained nodes-only file excludes unnamed features and ways. Its bounding box is 12.84–13.13 N, 77.45–77.77 E. No duplicate IDs or repeated name and three-decimal cell keys. One additional record shares a coordinate. Two category conflicts between clinic and hospital tags need manual review. No operating status or verified specialty fields. 593 listings lack usable address fields, 1,581 lack phone, 63 include raw hours. Only nine have suburb tags. District alone was excluded from address coverage.

Existing POST /api/care supported exact indexed areas or validated device coordinates and 2/5/10/25 km. Only ten records were returned. Name and street filters and sorting ran on those ten. Eleven of 121 retained area strings failed the old expression. Distances were rounded before radius tests. The relative location grid independently stretched both axes without street geography. Chat linked to the generic directory, and emergency access used the separate public page.

Fresh independent point checks used spaced single-record OSM API reads. All five matched the local name, category and exact coordinates. Source update dates follow. This is not a review of operating status.

| Node | Last OSM edit in response |
|---|---|
| [266740082](https://www.openstreetmap.org/node/266740082) | 2026-10-29 |
| [4447075424](https://www.openstreetmap.org/node/4447075424) | 2022-05-26 |
| [6947701126](https://www.openstreetmap.org/node/6947701126) | 2022-05-22 |
| [7577248285](https://www.openstreetmap.org/node/7577248285) | 2020-06-01 |
| [14108663682](https://www.openstreetmap.org/node/14108663682) | 2026-08-21 |
