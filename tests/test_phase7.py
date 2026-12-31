import unittest
from facility_index import Directory


def node(n, lon=0, **fields):
    return {"properties": dict({"name": f"Unit {n}", "amenity": "hospital",
                                "osm": f"node/{n}", "addr:city": "Town"}, **fields),
            "geometry": dict(type="Point", coordinates=[lon, 0])}


class Discovery(unittest.TestCase):
    def test_invalid(self):
        self.assertFalse(Directory([node(1, True), node(2, 181), node(3, osm="../1"),
                                    node(4, name=" ")]).rows)

    def test_identity(self):
        d = Directory([node(1), node(1), node(2, name="Unit 1")])
        self.assertEqual(len(d.rows), 2)

    def test_filter_before_page(self):
        d = Directory(node(i) for i in range(1, 24))
        self.assertEqual(d.search({"area": "Town"}, "hospital", 5, query="23 UNIT")["total"], 1)
        self.assertEqual(len(d.search({"area": "town"}, "hospital", 5, offset=20)["places"]), 3)

    def test_radius(self):
        d = Directory([node(1, .01799), node(2, .01798), node(3)])
        found = d.find(dict(latitude=0, longitude=0), "hospital", 2)
        self.assertEqual([r["id"] for r in found], ["node/3", "node/2"])

    def test_missing(self):
        d = Directory([node(1, website="javascript:alert(1)", emergency="yes")])
        self.assertIn("website", d.entries["node/1"]["missing"])
        self.assertNotIn("emergency", d.entries["node/1"])

    def test_category(self):
        d = Directory([node(1, amenity="clinic"), node(2)])
        self.assertEqual(d.find({"area": "town"}, "medical_clinic")[0]["id"], "node/1")
