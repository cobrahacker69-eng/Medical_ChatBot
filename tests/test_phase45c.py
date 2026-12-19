"""Synthetic development examples, independent of the held-out evaluation."""
from unittest import TestCase
from unittest.mock import Mock, patch
from flask import Flask
from conversation import Conversation, advance
from chat import respond
from symptom_processing import process_symptoms
from symptom_terms import SYSTEM

EXAMPLES = {
    "abdominal pain":"My stomach is hurting|I have pain in my tummy|My belly hurts|My belly aches|stomach ache|bellyache|pain around my navel|stomack pain",
    "ear pain":"My ears have been aching|earach|my ear aches|sore ears|pain inside my right ear|both ears hurt",
    "headache":"my head is pounding|headeche|my head aches|Head-ache",
    "nausea":"I feel like throwing up|I feel nauseous|queasy",
    "joint pain":"My joints are aching|my wrist joint aches|my knee hurts when I walk|aching joints|pain in my joints",
    "runny nose":"My nose keeps running|rhinorrhea",
    "painful swallowing":"My throat burns when I swallow|odynophagia|painful swallowing",
    "palpitations":"My heart is beating very fast|heart is racing",
    "dizziness":"I feel like the room is spinning|vertigo",
    "fever":"pyrexia|I have a little fever|fevr|FEVERISH!",
    "painful urination":"dysuria|pain passing urine|painful urinaton",
    "cough":"I am couging|I have a cough",
    "rash":"rashes|skin rash","weakness":"Feeling weakness",
    "swelling":"my ankle is swollen|swollen knees","toothache":"my tooth hurts|toothache",
    "poor feeding":"My baby is feeding poorly","period cramps":"menstrual cramps",
    "chills":"shivering","hives":"urticaria","low mood":"feeling down",
    "hot flashes":"hot flushes","night sweats":"night sweats","constipation":"constipated",
    "reduced fetal movement":"my baby is moving less than usual",
    "eye irritation":"gritty eyes","body aches":"body aches","sneezing":"sneezing"
}
SITES = {"ear":"ear pain","eye":"eye pain","knee":"joint pain","shoulder":"joint pain",
         "wrist":"joint pain","hip":"joint pain","ankle":"joint pain","arm":"limb pain",
         "hand":"limb pain","finger":"limb pain","leg":"limb pain","foot":"limb pain",
         "upper abdomen":"abdominal pain","lower abdomen":"abdominal pain",
         "upper back":"back pain","lower back":"back pain","neck":"neck pain","chest":"chest pain"}


class Recognition(TestCase):
    def test_examples(self):
        for key, inputs in EXAMPLES.items():
            for text in inputs.split("|"):
                with self.subTest(text=text):
                    result = process_symptoms(text)
                    self.assertIn(key,result.active)
                    for m in result.mentions:
                        self.assertEqual(m.original,text[slice(*m.span)])
                        self.assertEqual(m.system,SYSTEM[m.symptom])

    def test_sites(self):
        for site,key in SITES.items():
            for side in ("left","right","both"):
                text = f"Pain in my {side}   {site}."
                with self.subTest(text=text):
                    record = next(m for m in process_symptoms(text).mentions if m.symptom==key)
                    self.assertEqual((record.location,record.side),(site,side))

    def test_status(self):
        for phrase,status in [("I don't have chest pain","negated"),("no fever","negated"),
                              ("I might have fever","uncertain"),("previously experienced headache","historical"),
                              ("I had a headache yesterday, but it is gone now","historical")]:
            with self.subTest(phrase=phrase):
                m = process_symptoms(phrase).mentions[0]
                self.assertEqual(m.status,status)
                if "gone" in phrase:
                    self.assertTrue(m.resolved)
        self.assertEqual(process_symptoms("My mother has knee pain").mentions[0].person,"my mother")
        self.assertEqual(process_symptoms("My brother has been vomiting").mentions[0].person,"my brother")
        self.assertNotIn("vomiting",process_symptoms("I feel like throwing up").active)

    def test_independent_records(self):
        a,b = process_symptoms("I have had a mild cough for five days, but my right ear started hurting this morning.").mentions
        self.assertEqual((a.duration,a.severity,a.side,a.onset),("for five days","mild",None,None))
        self.assertEqual((b.onset,b.duration,b.severity,b.side),("this morning",None,None,"right"))
        a,b = process_symptoms("My knee hurts when I walk and my ankle is swollen").mentions
        self.assertEqual((a.aggravating,b.location,b.aggravating),("when i walk","ankle",None))
        for text,expected in [("I have fever, cough and body aches",{"fever","cough","body aches"}),
                              ("my stomach hurts and I feel nauseous",{"abdominal pain","nausea"}),
                              ("my right ear hurts and my hearing feels reduced",{"ear pain","hearing loss"}),
                              ("headache and dizziness since yesterday",{"headache","dizziness"})]:
            with self.subTest(text=text):
                self.assertEqual(process_symptoms(text).active,expected)

    def test_descriptors(self):
        for key,values in {"onset":"since morning|since yesterday night|since yesterday|last night|suddenly|gradually",
                           "frequency":"every morning|on and off|constant|comes and goes|coming and going",
                           "duration":"from two days|for three weeks|for two days",
                           "progression":"getting worse|getting better","relieving":"better with rest"}.items():
            for value in values.split("|"):
                with self.subTest(value=value):
                    self.assertEqual(getattr(process_symptoms("my knee hurts "+value).mentions[0],key),value)

    def test_not_symptoms(self):
        for text in ("hello","how is the weather","MRI","ibuprofen","asthma","diabetes","pressure","x"*4000):
            with self.subTest(text=text):
                self.assertFalse(process_symptoms(text).active)
        with self.assertRaises(ValueError):
            process_symptoms("x"*4001)

    def test_condition_status(self):
        for text,status in (("I have never had asthma","denied"),("My doctor diagnosed asthma last year","reported diagnosis"),
                            ("Could my symptoms be related to diabetes?","question")):
            s = Conversation()
            advance(s,text)
            self.assertEqual(s.conditions[0][1],status)

    def test_turn_scoping(self):
        state = Conversation()
        advance(state,"My stomach hurts from two days")
        reply,_ = advance(state,"My left ear hurts since morning")
        self.assertNotIn("two days",reply["summary"])
        self.assertNotIn("abdominal",reply["summary"])
        self.assertEqual(state.turn_kind,"new")
        advance(state,"Actually my right ear hurts")
        self.assertEqual(state.turn_kind,"correction")
        self.assertEqual(state.details["side"],"right")

    def test_privacy(self):
        app = Flask(__name__)
        app.config["AI"]="off"
        service,ai = Mock(),Mock()
        service.search.return_value=[]
        app.extensions.update(ai=ai,references=service)
        with app.test_request_context("/api/chat"), patch("chat.allow_ai",return_value=False):
            respond(Conversation(),"my ear is aching since morning")
            service.search.assert_called_once_with("ear disorders")
            self.assertFalse(ai.mock_calls)
            service.reset_mock()
            for text in ("My father has chest pain","possibly dyspnea","my brother is gasping for air"):
                self.assertEqual(respond(Conversation(),text)["level"],"emergency")
            self.assertFalse(service.mock_calls)

    def test_chest_descriptions(self):
        for text in ("My sister has tightness in her chest","He has pressure across his chest",
                     "They report squeezing in their chest","Maybe pressure in the chest"):
            with self.subTest(text=text):
                reply,work = advance(Conversation(),text)
                self.assertEqual(reply["level"],"emergency")
                self.assertIsNone(work)
        for text in ("no tightness in her chest","no pressure across his chest","pressure in the office"):
            with self.subTest(text=text):
                self.assertNotEqual(advance(Conversation(),text)[0]["level"],"emergency")

    def test_prior_warning_preserved(self):
        reply,work = advance(Conversation(),"I have dengue and feel like throwing up")
        self.assertEqual(reply["level"],"emergency")
        self.assertIsNone(work)
