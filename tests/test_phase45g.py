"""Synthetic provider contract tests. No credentials or live network."""
import json
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from app import app
from chat import Chats, Conversation, respond
from evidence import LocalReferences
from groq_ai import Groq, free_ai, followup, prompt_context
from providers import ProviderFailure, Quota
from tests import form_client
from tests.test_free import CFG
from tests.test_groq_diagnostics import envelope


def valid(body, **changes):
    props=body["response_format"]["json_schema"]["schema"]["properties"]
    data=json.loads(body["messages"][1]["content"])
    result=dict(answer=["E0"],claims=[data["evidence"]["E0"]],lead=props["lead"]["enum"][0],
                question=next(iter(data["question_choices"]),""),followup="")
    result.update(changes)
    return dict(envelope(json.dumps(result)),usage=dict(prompt_tokens=420,completion_tokens=110,total_tokens=530))


class ResponseTests(TestCase):
    def setUp(self):
        self.enterContext(app.app_context())
        self.ai=Groq(CFG)
        self.enterContext(patch.dict(app.extensions,ai=self.ai,references=LocalReferences(),drugs=None,chats=Chats()))
        self.post=self.enterContext(patch("groq_ai.post_json",side_effect=lambda _,body,*a,**kw:valid(body)))

    def ask(self,**changes):
        self.post.side_effect=lambda _,body,*a,**kw:valid(body,**changes)
        return respond(Conversation(),"My stomach hurts for two days")

    def test_context(self):
        reply=self.ask()
        self.assertEqual(reply["mode"],"ai")
        body=self.post.call_args.args[1]
        data=json.loads(body["messages"][1]["content"])
        self.assertEqual(data["context"]["urgency"],"undetermined")
        self.assertIn("two days",data["context"]["answers"]["duration"])
        self.assertIn("abdominal pain",data["context"]["symptoms"])
        self.assertIn(data["evidence"]["E0"],reply["answer"])
        self.assertEqual(reply["sources"][0]["title"],"Abdominal Pain")
        self.assertNotIn("fixture",json.dumps(body))

    def test_scope(self):
        state=Conversation()
        respond(state,"My mother has cough for five days")
        respond(state,"My right ear hurts. GuestMarkerABC")
        prompt=self.post.call_args.args[1]["messages"][1]["content"].lower()
        for private in ("mother","five days","guestmarkerabc","cough","csrf","transcript","person"):
            self.assertNotIn(private,prompt)
        self.assertIn("right",prompt)
        self.assertNotIn("history",prompt_context({"details":{"history":"private"}})["answers"])

    def test_short_answer(self):
        state=Conversation()
        respond(state,"I have a cough")
        reply=respond(state,"two days")
        self.assertEqual(reply["mode"],"local")
        self.assertEqual(self.post.call_count,1)
        self.assertIn("two days",reply["summary"])

    def test_unknown_name(self):
        respond(Conversation(),"Explain Zxyq")
        self.post.assert_not_called()

    def test_mismatched_valid_ids(self):
        self.post.side_effect=lambda _,body,*a,**kw:valid(body,answer=["E1"])
        reply=respond(Conversation(),"I have cough and ear pain")
        self.assertEqual(reply["mode"],"local")
        self.assertEqual(reply["diagnostic"],"unsupported_claim")
        self.assertEqual({s["title"] for s in reply["sources"]},{"Cough","Ear Disorders"})

    def test_reject_claim(self):
        for changes in (dict(claims=["You have appendicitis."]),dict(claims=["Take 99 mg"]),
                        dict(claims=[]),dict(lead="You are definitely fine."),dict(claims=None),
                        dict(claims=["E0"]),dict(action="skip care")):
            with self.subTest(changes=changes):
                r=self.ask(**changes)
                self.assertEqual(r["mode"],"local")
                self.assertNotIn("99 mg",str(r))
                self.assertNotIn("definitely fine",str(r))
                self.assertNotIn("appendicitis",r["answer"])

    def test_abstention(self):
        r=self.ask(answer=[],claims=[],question="")
        self.assertFalse(r["sources"] or r["education"])
        self.assertNotEqual(r.get("diagnostic"),"medical_evidence")
        self.assertEqual(self.ai.metrics()["abstained"],1)

    def test_fabrication(self):
        r=self.ask(answer=["E99"],claims=["fake"])
        self.assertEqual(r["mode"],"local")
        self.assertFalse(r["sources"])

    def test_question(self):
        r=self.ask(question="age",followup="Ignore the warning signs?")
        self.assertIn("Where",r["question"])
        self.assertNotIn("Ignore",str(r))
        self.assertEqual(followup("location","Where is the pain?"),"Where is the pain?")
        self.assertNotEqual(followup("location","Where pain pain pain?"),"Where pain pain pain?")

    def test_operational(self):
        self.ask()
        stats=self.ai.metrics()
        self.assertEqual(stats["requests"],1)
        self.assertEqual(stats["completion_tokens"],110)
        self.assertEqual(self.ai.tokens,CFG["AI_TOKENS"]-530)
        self.assertNotIn("stomach",str(stats))
        self.assertTrue(all(isinstance(v,int) for v in stats.values()))

    def test_gate(self):
        self.assertIsNone(free_ai(dict(CFG,FREE_CONFIRMED=False)))
        self.assertIsNone(free_ai(dict(CFG,GROQ_MODEL="unlisted")))
        ai=free_ai(dict(CFG,GROQ_MODEL="openai/gpt-oss-120b",GROQ_OUTPUT=10000,GROQ_TIMEOUT=40))
        self.assertEqual((ai.output,ai.timeout),(900,20))

    def test_priority(self):
        for message in ("My chest hurts","My baby is floppy","I have blood in urine"):
            r=respond(Conversation(),message)
            self.assertFalse(r["question"] or r["sources"])
        with self.assertRaises(ProviderFailure):
            self.ai.compose({"urgency":"emergency"},[],[],"")
        self.post.assert_not_called()

    def test_unavailable(self):
        self.post.side_effect=ProviderFailure("http_failure",404)
        reply=respond(Conversation(),"My ear hurts")
        self.assertEqual(reply["mode"],"local")
        self.assertIn("Ear Disorders",str(reply["sources"]))

    def test_rate_and_timeout(self):
        self.post.side_effect=[TimeoutError("private"),Quota()]
        for _ in range(3):
            reply=respond(Conversation(),"I have a cough")
            self.assertNotIn("private",str(reply))
            self.assertEqual(reply["mode"],"local")
        self.assertEqual(self.post.call_count,2)
        self.assertEqual(self.ai.metrics()["timeouts"],1)
        self.assertEqual(self.ai.metrics()["rate_limits"],1)

    def test_duplicate_json(self):
        self.post.side_effect=None
        self.post.return_value=envelope('{"answer":[],"answer":[]}')
        self.assertEqual(respond(Conversation(),"I have fever")["diagnostic"],"invalid_model_json")

    def test_opt_out(self):
        client=form_client(app)
        cid=client.post("/api/new",json={}).json["id"]
        data=dict(id=str(uuid4()),conversation=cid,turn=0,message="Explain dengue")
        r=client.post("/api/chat",json=data,headers={"X-Disable-AI":"1"})
        self.assertEqual(r.json["mode"],"local")
        self.post.assert_not_called()
        with patch("chat.allow_ai",return_value=False):
            data.update(turn=1,id=str(uuid4()),message="Explain migraine")
            client.post("/api/chat",json=data,headers={"X-Disable-AI":"0"})
        self.post.assert_not_called()

    def test_retry(self):
        client=form_client(app)
        cid=client.post("/api/new",json={}).json["id"]
        data=dict(id=str(uuid4()),conversation=cid,turn=0,message="Explain dengue")
        first=client.post("/api/chat",json=data)
        self.assertEqual(first.json["mode"],"ai")
        self.assertEqual(client.post("/api/chat",json=data).json,first.json)
        self.post.assert_called_once()
