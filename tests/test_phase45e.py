"""Synthetic temporary complaint and transport regressions."""
from unittest import TestCase
from unittest.mock import patch, Mock
from uuid import uuid4

from app import app
from chat import Chats, Conversation, respond
from evidence import LocalReferences
from tests import form_client
from tests.test_accounts import Fixture, fake_profile
from local_demo import Window


class Complaints(TestCase):
    def setUp(self):
        self.enterContext(app.app_context())
        self.enterContext(patch.dict(app.config,AI="off"))
        self.enterContext(patch.dict(app.extensions,ai=None,references=LocalReferences(),drugs=None))

    def play(self,*messages):
        self.s = Conversation()
        for message in messages:
            reply = respond(self.s,message)
        return reply

    def test_explicit_pain_site_replacement(self):
        r=self.play("I have a low back ache", "Actually it is my shoulder that hurts")
        self.assertIn("shoulder", r["summary"])
        self.assertNotIn("back pain", r["summary"])
        self.assertEqual(self.play("I have chest pain", "Actually it is my knee that hurts")["level"],"emergency")

    def test_paining_and_spelling(self):
        for text, concept in [("My ear is paining since yesterday","ear pain"),
                              ("My tummy is paining","abdominal pain"),
                              ("A mild hedache","headache"),("A stomack ache","abdominal pain")]:
            with self.subTest(text=text):
                self.assertIn(concept,self.play(text)["summary"])

    def test_return_to_own_site_after_relative(self):
        r=self.play("My wrist aches","My child has a cough","My own wrist still aches")
        self.assertIn("wrist", r["summary"])
        self.assertNotIn("child", r["summary"])
        self.assertNotIn("cough", r["summary"])
        r=self.play("My daughter has a cough","My own knee feels odd")
        self.assertNotIn("daughter",r["summary"])

    def test_switches(self):
        for first,second,target in [
            ("My stomach hurts for two days","My ear hurts","ear pain"),
            ("I have cough for two days","new issue: headache","headache"),
            ("I have a rash","new topic: stomach pain","abdominal pain"),
            ("I have fever","separate issue: cough","cough")]:
            with self.subTest(second=second):
                self.play(first,second)
                self.assertEqual(self.s.archived[1]["turns"],[first])
                self.assertEqual(self.s.turns,[second])
                self.assertNotIn("duration",self.s.details)
                self.assertEqual(self.s.observations[0]["symptom"],target)

    def test_return(self):
        for message in ("What is aspirin?","What is dengue?"):
            reply=self.play("I have cough for two days",message,"back to my cough")
            self.assertIn("two days",reply["summary"])
            self.assertNotIn("Location",reply["summary"])
            self.assertEqual(self.s.active_id,1)
            self.assertNotIn("dengue",self.s.topics)

    def test_short(self):
        self.play("My ear hurts","no","right","two days","mild")
        self.assertEqual(self.s.details["hearing"],"no")
        self.assertEqual(self.s.observations[0]["side"],"right")
        self.assertEqual(self.s.observations[0]["duration"],"two days")
        self.assertEqual(self.s.pending,"progression")

    def test_negative(self):
        self.play("I have a cough","two days","mild","no")
        self.assertTrue(any(m["symptom"]=="fever" and m["status"]=="negated"
                            for m in self.s.observations))

    def test_warning_answer(self):
        r=self.play("My ear hurts","yes","yes")
        self.assertEqual(r["level"],"urgent")
        self.assertFalse(r["question"] or r["sources"])

    def test_unrelated(self):
        r=self.play("My ear hurts","What is the weather?")
        self.assertFalse(r["sources"])
        self.assertEqual(self.s.events[-1]["kind"],"nonmedical")

    def test_correction(self):
        self.play("My right ear hurts","Actually it is my left ear")
        self.assertEqual(self.s.observations[0]["side"],"left")
        self.assertEqual(self.s.events[0]["changes"]["side"],"right")
        self.assertTrue(self.s.events[1]["time"])

    def test_resolution(self):
        r=self.play("I have fever","I don't have fever anymore")
        self.assertFalse(r["sources"] or self.s.evidence_refs)
        self.assertEqual(self.s.turn_kind,"resolution")

    def test_person(self):
        self.play("I have a cough for two days","My mother has a cough")
        self.assertEqual(self.s.person,"my mother")
        self.assertNotIn("duration",self.s.details)
        self.play("I have a headache","That symptom was my brother's, not mine")
        self.assertEqual(self.s.person,"my brother")

    def test_emergency_owner(self):
        r=self.play("My father has chest pain","I have a cough","it went away")
        self.assertEqual(r["level"],"emergency")
        self.assertFalse(r["question"] or r["sources"])
        self.assertEqual(self.s.safety[1][1],"my father")

    def test_ambiguous(self):
        r=self.play("My ear hurts","maybe")
        self.assertEqual(self.s.pending,"hearing")
        self.assertNotIn("hearing",self.s.details)
        self.assertIn("hearing",r["question"])

    def test_provider_failure(self):
        provider=Mock()
        provider.generate.side_effect=TimeoutError()
        with patch.dict(app.extensions,ai=provider):
            r=self.play("I have a cough","two days")
            self.assertIn("two days",r["summary"])
            self.assertEqual(r["mode"],"local")


class Transport(TestCase):
    def test_signed_in_sessions(self):
        provider=Fixture()
        with patch.dict(app.extensions,chats=Chats(),auth=provider,auth_limit=Window(12),
                        requests=Window(40),ai=None,references=None),patch("accounts.profile",side_effect=fake_profile):
            def login():
                client=app.test_client()
                client.get("/sign-in")
                with client.session_transaction() as session:
                    token=session["csrf"]
                response=client.post("/sign-in",data=dict(csrf_token=token,email="demo@example.org",
                                                         password="synthetic example only"))
                self.assertEqual(response.location,"/")
                with client.session_transaction() as session:
                    client.environ_base["HTTP_X_CSRF_TOKEN"]=session["csrf"]
                return client
            first=login()
            cid=first.post("/api/new",json={}).json["id"]
            headers={"X-Conversation":cid}
            payload=dict(conversation=cid,turn=0,message="My ear hurts",id=str(uuid4()))
            self.assertEqual(first.post("/api/chat",json=payload).status_code,200)
            self.assertEqual(first.get("/settings").status_code,200)
            self.assertEqual(first.get("/api/restore",headers=headers).json["turn"],1)
            provider.uid=uuid4()
            self.assertNotEqual(login().get("/api/restore",headers=headers).status_code,200)
            self.assertNotEqual(form_client(app).get("/api/restore",headers=headers).status_code,200)

    def test_interrupted_turn(self):
        with patch.dict(app.extensions,chats=Chats(),ai=None,references=None),patch.dict(app.config,TESTING=True):
            client=form_client(app)
            cid=client.post("/api/new",json={}).json["id"]
            data=dict(conversation=cid,turn=0,message="I have cough",id=str(uuid4()))
            with patch("chat.retrieve",side_effect=RuntimeError("synthetic interruption")):
                with self.assertRaises(RuntimeError):
                    client.post("/api/chat",json=data)
            self.assertEqual(client.get("/api/restore",headers={"X-Conversation":cid}).json["turn"],0)
            self.assertEqual(client.post("/api/chat",json=data).status_code,200)

    def test_isolation_restore_and_retry(self):
        store=Chats()
        with patch.dict(app.extensions,chats=store,ai=None,references=None):
            client=form_client(app)
            cid=client.post("/api/new",json={}).json["id"]
            for turn,text in enumerate(("I have a cough","two days","My ear hurts")):
                data=dict(conversation=cid,turn=turn,message=text,id=str(uuid4()))
                first=client.post("/api/chat",json=data)
                self.assertEqual(first.status_code,200)
                self.assertEqual(client.post("/api/chat",json=data).json,first.json)
            headers={"X-Conversation":cid}
            self.assertEqual(client.get("/api/restore",headers=headers).json["turn"],3)
            self.assertNotEqual(form_client(app).get("/api/restore",headers=headers).status_code,200)
            self.assertEqual(client.post("/api/chat",json=dict(data,id=str(uuid4()))).status_code,409)
            state=next(iter(store.entries.values()))
            with state.lock:
                self.assertEqual(client.get("/api/restore",headers=headers).status_code,409)
            self.assertIn("two days",state.archived[1]["details"]["duration"])
