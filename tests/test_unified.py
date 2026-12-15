from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from app import app, GUEST_MENU
from chat import Chats, TTL
from free_services import RegionalCare
from tests import form_client


class UnifiedTests(TestCase):
    def setUp(self):
        self.store = Chats()
        self.enterContext(patch.dict(app.extensions, chats=self.store, references=None,
                                     ai=None, drugs=None, places=None))
        self.client = form_client(app)
        self.cid = self.client.post("/api/new", json={}).json["id"]

    def send(self, text, turn):
        response = self.client.post("/api/chat", json=dict(conversation=self.cid, turn=turn,
                                                            message=text, id=str(uuid4())))
        self.assertEqual(response.status_code, 200)
        return response.json

    def restore(self, client=None):
        return (client or self.client).get("/api/restore", headers={"X-Conversation": self.cid})

    def test_pages_and_refresh(self):
        first = self.send("I have a cough and fever", 0)
        self.assertTrue(first["sources"])
        second = self.send("two days", 1)
        for path, label, _ in GUEST_MENU:
            page = self.client.get(path)
            self.assertEqual(page.status_code, 200)
            self.assertIn('href="' + path + '" aria-current="page"', page.text)
            self.assertIn('id="rail"', page.text)
            self.assertIn('/shell.js', page.text)
            self.client.get("/")
            restored = self.restore()
            self.assertEqual(restored.headers["Cache-Control"], "no-store")
            messages = restored.json["messages"]
            self.assertEqual([m["role"] for m in messages], ["user", "assistant"] * 2)
            self.assertEqual(messages[1]["reply"], first)
            self.assertEqual(messages[3]["reply"], second)
        self.assertIn("4/10", self.send("4", 2)["summary"])

    def test_owner_only(self):
        self.send("synthetic cough", 0)
        other = form_client(app)
        self.assertEqual(self.restore(other).status_code, 410)
        self.assertEqual(other.get("/api/conversations").json["items"], [])
        self.assertEqual(other.post("/api/rename", json=dict(conversation=self.cid, title="other")).status_code, 409)
        other.post("/api/reset", json=dict(conversation=self.cid))
        self.assertEqual(self.restore().json["turn"], 1)

    def test_new_chat_and_safety(self):
        first = self.cid
        self.send("chest pain", 0)
        self.client.get("/emergency")
        self.cid = self.client.post("/api/new", json={}).json["id"]
        self.assertNotEqual(first, self.cid)
        self.assertEqual(self.restore().json["messages"], [])
        self.assertEqual(self.send("Explain migraine", 0)["level"], "information")
        self.cid = first
        self.assertEqual(self.restore().json["messages"][1]["reply"]["level"], "emergency")
        self.assertEqual(self.send("explain migraine", 1)["level"], "emergency")

    def test_rename_and_delete(self):
        payload = dict(conversation=self.cid)
        self.client.post("/api/rename", json=dict(payload, title="Synthetic"))
        self.assertEqual(self.client.get("/api/conversations").json["items"][0]["title"], "Synthetic")
        self.client.post("/api/reset", json=payload)
        self.assertEqual(self.restore().status_code, 410)

    def test_expired(self):
        next(iter(self.store.entries.values())).touched -= TTL
        self.assertIn("expired", self.restore().json["error"])

    def test_entry_points(self):
        for path in ("/", "/assessment", "/preferences", "/emergency"):
            self.assertIn('href="/care"', self.client.get(path).text)
        self.assertIn("unavailable", self.client.get("/care").text)
        self.assertNotIn('id="locate"', self.client.get("/care").text)

    def test_regional_validation(self):
        service = RegionalCare([dict(geometry=dict(type="Point", coordinates=[77.6,13]),
                                properties={"amenity":"hospital", "name":"Synthetic", "addr:postcode":"000000"})])
        service.bounds = [12.84,77.45,13.13,77.77]
        app.extensions["places"] = service
        def search(location, radius=10):
            return self.client.post("/api/care", json=dict(location=location, kind="hospital", radius=radius))
        self.assertEqual(search(dict(area="Unavailable")).status_code, 422)
        self.assertEqual(search(dict(latitude=91, longitude=77)).status_code, 400)
        self.assertEqual(search(dict(latitude=0, longitude=0)).status_code, 422)
        self.assertEqual(search(dict(area="000000"), -1).status_code, 400)
        self.assertTrue(search(dict(area="000000")).json["places"])
        self.assertFalse(search(dict(latitude=13.05,longitude=77.6),2).json["places"])
        self.assertTrue(search(dict(latitude=13.05,longitude=77.6)).json["places"])

    def test_real_bengaluru_directory_when_present(self):
        service = RegionalCare.load()
        if not service or service.region != "Bengaluru":
            self.skipTest("Optional Bengaluru extract not installed")
        app.extensions["places"] = service
        for kind in ("hospital", "medical_clinic"):
            for place in (dict(area="Bengaluru"), dict(latitude=12.97,longitude=77.59)):
                response = self.client.post("/api/care", json=dict(location=place, kind=kind, radius=10))
                self.assertEqual(response.status_code, 200)
                rows = response.json["places"]
                self.assertTrue(rows)
                for row in rows:
                    self.assertTrue(row["source"].startswith("https://www.openstreetmap.org/"))
                    self.assertTrue(row["name"])
                    if "latitude" in place:
                        self.assertLessEqual(row["distance"], 10)
        for field in ("addr:postcode", "addr:suburb"):
            import json
            from pathlib import Path
            data = json.loads(Path("instance/care.geojson").read_bytes())
            tags = next(f["properties"] for f in data["features"] if f["properties"].get(field))
            kind = "hospital" if tags["amenity"] == "hospital" else "medical_clinic"
            r = self.client.post("/api/care", json=dict(location=dict(area=tags[field]), kind=kind))
            self.assertTrue(r.json["places"])
