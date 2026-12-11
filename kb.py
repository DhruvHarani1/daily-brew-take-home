# kb.py: load the knowledge base and find the entries that match a question.
# Search = BM25 (a classic keyword-ranking formula), written out by hand so it is easy to read.
import glob, math, re

STOPWORDS = set("""a an the is are was were be to of in on for and or it its this that my your our
i me we you do does did can could should would will how what when where which who why with at by
from as if so not no yes please hi hello one any have has had""".split())

# Words customers use -> words that appear in the KB. Mostly Hinglish, plus a few English
# synonyms. Small on purpose: add a word when a real question misses (see AI_NOTES.md).
SYNONYMS = {
    "money": "refund", "pay": "payment", "paytm": "upi", "gpay": "upi", "phonepe": "upi",
    "fridge": "fridge refrigerated", "late": "delivery", "delayed": "delivery", "decaf": "decaf caffeine",
    "din": "days", "dino": "days", "chalega": "last", "chalti": "last", "kitne": "how many",
    "kitna": "how much", "kaise": "how", "banaye": "make", "banau": "make", "rakhe": "store",
    "rakhna": "store", "kharab": "spoil", "khula": "opened", "kholne": "opened", "baad": "after",
    "milega": "get off", "chhoot": "discount", "chhut": "discount", "code": "code",
    "garbhavastha": "pregnancy", "pregnant": "pregnancy", "doodh": "milk", "thanda": "cold",
    "paisa": "refund", "wapas": "refund", "mein": "", "ka": "", "ki": "", "ke": "", "hai": "",
    "aur": "", "karu": "", "kare": "", "kya": "",
}


def load_entries(folder="kb"):
    """Read every kb/*.txt file into a dict: {id, topic, text}."""
    entries = []
    for path in sorted(glob.glob(f"{folder}/*.txt")):
        entry = {}
        for line in open(path, encoding="utf-8"):
            if ":" in line:
                key, value = line.split(":", 1)
                entry[key.strip()] = value.strip()
        entries.append(entry)
    return entries


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    out = []
    for w in words:
        w = SYNONYMS.get(w, w)            # translate words we know into KB words
        for part in w.split():
            if part not in STOPWORDS:
                out.append(part[:-1] if len(part) > 3 and part.endswith("s") else part)  # crude plural -> singular
    return out


class Index:
    """BM25 index over the KB entries. Built once, then search() is cheap."""

    def __init__(self, entries, k1=1.5, b=0.75):
        self.entries, self.k1, self.b = entries, k1, b
        self.docs = [tokenize(e["topic"] + " " + e["text"]) for e in entries]
        self.avg_len = sum(len(d) for d in self.docs) / len(self.docs)
        n = len(self.docs)
        self.idf = {}
        for word in {w for d in self.docs for w in d}:
            df = sum(1 for d in self.docs if word in d)
            self.idf[word] = math.log(1 + (n - df + 0.5) / (df + 0.5))

    def score(self, query_words, i):
        doc, total = self.docs[i], 0.0
        for w in query_words:
            tf = doc.count(w)
            if tf:
                total += self.idf[w] * tf * (self.k1 + 1) / (
                    tf + self.k1 * (1 - self.b + self.b * len(doc) / self.avg_len))
        return total

    def search(self, question, k=3):
        """Return up to k (score, entry) pairs, best first. Score 0 = no shared words."""
        words = tokenize(question)
        scored = [(self.score(words, i), e) for i, e in enumerate(self.entries)]
        scored = [s for s in scored if s[0] > 0]
        return sorted(scored, key=lambda s: -s[0])[:k]
