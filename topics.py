"""Load only public topic metadata, never build search terms from raw chat."""
from pathlib import Path
import json
import re
import difflib

DRUGS = {"tylenol": "acetaminophen", "paracetamol": "acetaminophen", "advil": "ibuprofen",
         "motrin": "ibuprofen", "glucophage": "metformin", "lipitor": "atorvastatin",
         "zocor": "simvastatin", "ventolin": "albuterol", "synthroid": "levothyroxine",
         "aspirin": "aspirin", "amoxicillin": "amoxicillin", "lisinopril": "lisinopril"}
DRUGS.update({v: v for v in DRUGS.values()})


def extend(topics):
    for alias, generic in DRUGS.items():
        topics[generic] = (*topics.get(generic, ()), alias)
    path = Path(__file__).parent / "topic-index.json"
    if path.exists():
        for key, values in json.loads(path.read_text(encoding="utf8")).items():
            topics[key] = (*topics.get(key, ()), *values)


def corrected(text, topics):
    phrase = re.sub(r"^(what is|explain|tell me about|define) (?:an? )?", "", text)
    if not re.fullmatch("[a-z ]{7,50}", phrase):
        return []
    near = difflib.get_close_matches(phrase, topics, n=2, cutoff=.87)
    return near if len(near) == 1 else []


if __name__ == "__main__":
    # Run manually to refresh the NLM health topic vocabulary.
    import zipfile
    from io import BytesIO
    from xml.etree import ElementTree
    from urllib.request import urlopen
    from urllib.parse import urljoin

    def download(url, maximum):
        with urlopen(url, timeout=25) as response:
            raw = response.read(maximum + 1)
            if len(raw) > maximum:
                raise ValueError("NLM file too large")
            return raw

    page = "https://medlineplus.gov/xml.html"
    link = re.search(r'href="([^"]+\.zip)"', download(page, 500000).decode())
    url = urljoin(page, link[1])
    if not url.startswith("https://medlineplus.gov/"):
        raise ValueError("Unexpected archive origin")
    with zipfile.ZipFile(BytesIO(download(url, 10000000))) as archive:
        info = next(item for item in archive.infolist() if item.filename.endswith(".xml"))
        if info.file_size > 80000000:
            raise ValueError("NLM XML too large")
        xml = archive.read(info)
    if b"<!ENTITY" in xml.upper():
        raise ValueError("Invalid XML")
    terms = {}
    for node in ElementTree.fromstring(xml).findall("health-topic"):
        if node.get("language") != "English":
            continue
        title = node.get("title", "").lower()
        if len(title) < 4:
            continue
        terms[title] = [alias.text.lower() for alias in node.findall("also-called")
                        if alias.text and len(alias.text) >= 5]
    if len(terms) < 500:
        raise ValueError("Incomplete vocabulary")
    Path("topic-index.json").write_text(json.dumps(terms, sort_keys=True, indent=1) + "\n", encoding="utf8")
    print(len(terms), "official English topic titles")
