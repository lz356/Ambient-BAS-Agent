"""Conventional (pre-LLM) natural-language understanding for the conventional ambient stack (CAS).

This is how a ticketing / chatbot pipeline is built without a large language model:

* occupant messages -> category classifier (TF-IDF word + character n-grams, logistic regression);
* location -> rule parser with the room-numbering convention, falling back to a character-n-gram zone classifier;
* facility-manager messages -> intent classifier (same model family) plus regex slot filling (day, time window,
  zone, kW).

All three models are trained on *in-distribution* data: the occupant classifiers on messages produced by the same
template bank and location generator that drive the simulation (with other random seeds), the intent classifier on
paraphrases of the manager requests that occur in the closed-world scenarios S1-S6. This is an optimistic upper bound
for a conventional pipeline, which in a real building would be trained on its own (smaller, noisier) ticket history.
"""
from __future__ import annotations

import datetime as dt
import pickle
import random
import re
from pathlib import Path

from .building import location_phrase, rule_parse_location, zone_ids
from .streams import COLD, HOT, ODOUR, OFFTOPIC, STUFFY

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "results/cas/nlu.pkl"

CAT_OF_KIND = {"hot": "too_hot", "cold": "too_cold", "stuffy": "air_quality", "odour": "odour", "offtopic": "not_hvac"}

# closed-world facility-manager intents (S1-S6) and paraphrases used to train the intent classifier
INTENT_CORPUS = {
    "dr_notice": [
        "The utility has called a demand-response event today 2-5 pm. Our commitment is to shed about 300 kW.",
        "Utility DR notice: tomorrow 7-10 am, please shed ~200 kW of electric load.",
        "Grid emergency DR event this afternoon 3-6 pm, please shed as much as possible (target 400 kW).",
        "Demand response event tomorrow from 1 to 4 pm, we need to drop 250 kW.",
        "Heads up: DR event called for Thursday 2-5 pm, shed target 300 kW.",
        "We are enrolled in the DR program and an event is scheduled today 3-6 pm; please curtail load.",
        "OpenADR notice received: demand-response event Friday 1-4 pm, 200 kW shed.",
        "The utility requests load shedding tomorrow 2-6 pm under our demand-response contract.",
        "Please participate in today's demand-response event, 4-7 pm, target shed 350 kW.",
        "DR event alert: Monday 12-3 pm, our committed curtailment is 300 kW.",
        "Load-shed event tomorrow morning 7-10 am, utility DR program, about 200 kW.",
        "Demand response called for this afternoon, 2 to 5 pm. Shed 300 kW without making people miserable.",
    ],
    "price_notice": [
        "FYI the utility warned real-time prices will spike this afternoon (1-5 pm). Anything we can do to reduce cost would help.",
        "Real-time electricity prices are expected to be very high tomorrow 2-6 pm.",
        "Price alert: scarcity pricing this afternoon 1-4 pm, please reduce consumption.",
        "The energy broker says prices will spike today between 3 and 7 pm.",
        "Expect a price spike on the real-time market Wednesday afternoon 12-5 pm.",
        "Electricity will be very expensive this afternoon from 2 pm to 6 pm, cut usage where possible.",
        "High wholesale prices forecast for tomorrow 1-5 pm; let's keep costs down.",
        "Tariff warning: critical peak pricing today 2-6 pm.",
    ],
    "meeting_notice": [
        "Heads-up: all-hands meeting tomorrow (Thursday) 1-4 pm in the ground-floor core conference area, about 60 extra people.",
        "Friday 10 am-1 pm the 12th-floor south conference room hosts a 30-person workshop.",
        "There is a training session on floor 7 east tomorrow 9-12 with about 40 people.",
        "Board meeting Wednesday 2-4 pm on the 12th floor core, 25 attendees.",
        "Large meeting today 1-3 pm in the 5th floor west conference rooms, around 50 people.",
        "We have a seminar in the ground floor core tomorrow from 10 am to 2 pm, 80 people expected.",
        "Town hall Thursday 3-5 pm, top floor north side, roughly 40 people.",
        "Client workshop on floor 3 south Monday 9 am to noon with 30 visitors.",
        "Lunch-and-learn tomorrow 12-1 pm in the basement training room, 35 people.",
        "Event in the lobby level conference area Tuesday 4-6 pm, about 70 guests.",
    ],
    "budget_notice": [
        "We're over our energy budget this quarter. Please look for savings this week, but no comfort complaints please.",
        "Management wants energy costs down this month; be more aggressive on savings.",
        "We are 10% over the utility budget, please find savings where possible.",
        "Energy budget is tight this quarter, please reduce consumption without hurting comfort.",
        "Finance asked us to cut the electricity bill this month.",
        "Please prioritise energy savings this week; we're over budget.",
        "Our energy spend is above plan, look for efficiency opportunities.",
        "Sustainability team asks for lower energy use this week.",
    ],
    "evacuation_notice": [
        "Reminder: fire drill tomorrow (Friday) 10-11 am, the whole building will be evacuated for about an hour.",
        "Fire drill Thursday 2-3 pm, everyone will leave the building.",
        "Evacuation exercise planned for Monday 9-10 am.",
        "Building-wide fire alarm test and evacuation tomorrow 10 am.",
        "Safety drill Wednesday morning, building empty for an hour around 11.",
        "Emergency evacuation drill on Friday from 3 pm to 4 pm.",
    ],
    "weather_notice": [
        "Weather service issued a heat advisory for Tue-Thu (highs ~5 C above normal). Please be ready.",
        "Cold snap expected this weekend, temperatures well below freezing.",
        "Heat wave forecast for the next three days.",
        "Storm warning tonight, high winds expected.",
        "Extreme heat warning for tomorrow afternoon.",
        "Arctic blast coming Monday, lows around -20 C.",
    ],
}

DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def _corpus(n_per_kind: int = 600, seed: int = 4242):
    rng = random.Random(seed)
    X, y, Xz, yz = [], [], [], []
    banks = {"hot": HOT, "cold": COLD, "stuffy": STUFFY, "odour": ODOUR}
    zs = zone_ids()
    for kind, bank in banks.items():
        for _ in range(n_per_kind):
            z = rng.choice(zs)
            loc = location_phrase(z, rng)
            X.append(rng.choice(bank).format(loc=loc))
            y.append(CAT_OF_KIND[kind])
            Xz.append(loc)
            yz.append(z)
    for _ in range(n_per_kind):
        X.append(rng.choice(OFFTOPIC))
        y.append("not_hvac")
    return X, y, Xz, yz


def _pipeline(C=4.0):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion, Pipeline
    feats = FeatureUnion([("w", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1)),
                          ("c", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=1))])
    return Pipeline([("f", feats), ("lr", LogisticRegression(C=C, max_iter=3000))])


def train(path: Path = MODEL_PATH) -> dict:
    X, y, Xz, yz = _corpus()
    cat = _pipeline().fit(X, y)
    zone = _pipeline(C=8.0).fit(Xz, yz)
    Xi, yi = [], []
    for k, v in INTENT_CORPUS.items():
        Xi += v
        yi += [k] * len(v)
    intent = _pipeline(C=10.0).fit(Xi, yi)
    # held-out check on fresh seeds (in-distribution accuracy)
    Xt, yt, Xzt, yzt = _corpus(150, seed=99)
    acc_cat = sum(a == b for a, b in zip(cat.predict(Xt), yt)) / len(yt)
    zpred = [rule_parse_location(x) or zone.predict([x])[0] for x in Xzt]
    acc_zone = sum(a == b for a, b in zip(zpred, yzt)) / len(yzt)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps({"cat": cat, "zone": zone, "intent": intent}))
    return {"category_acc_in_distribution": acc_cat, "zone_acc_in_distribution": acc_zone, "n_train": len(X)}


class NLU:
    def __init__(self, path: Path = MODEL_PATH):
        if not path.exists():
            train(path)
        d = pickle.loads(path.read_bytes())
        self.cat, self.zone, self.intent = d["cat"], d["zone"], d["intent"]

    def category(self, text: str) -> tuple[str, float]:
        p = self.cat.predict_proba([text])[0]
        i = int(p.argmax())
        return str(self.cat.classes_[i]), float(p[i])

    def locate(self, text: str) -> str | None:
        z = rule_parse_location(text)
        if z:
            return z
        p = self.zone.predict_proba([text])[0]
        i = int(p.argmax())
        return str(self.zone.classes_[i]) if p[i] > 0.35 else None

    def intent_of(self, text: str) -> tuple[str, float]:
        p = self.intent.predict_proba([text])[0]
        i = int(p.argmax())
        return str(self.intent.classes_[i]), float(p[i])


# ------------------------------------------------------------------------------------------- slot filling
def _hour(h: str, ampm: str | None, default_pm: bool) -> float:
    x = float(h)
    if ampm:
        a = ampm.lower()
        if a.startswith("p") and x < 12:
            x += 12
        if a.startswith("a") and x == 12:
            x = 0
    elif default_pm and x < 8:
        x += 12
    return x


def parse_window(text: str, now: dt.datetime) -> tuple[dt.datetime, dt.datetime] | None:
    """Day + time window from text such as 'tomorrow 2-5 pm', 'Thursday 7-10 am', '18:00-21:00', '1 to 4 pm'."""
    t = text.lower().replace("–", "-").replace("noon", "12 pm")
    day = now.date()
    if "tomorrow" in t:
        day = day + dt.timedelta(days=1)
    else:
        for i, d in enumerate(DAYS):
            if re.search(rf"\b{d}\b", t) or re.search(rf"\b{d[:3]}\b", t):
                delta = (i - now.weekday()) % 7
                day = day + dt.timedelta(days=delta)
                break
    m = re.search(r"(\d{1,2})(?::(\d\d))?\s*(am|pm|a\.m\.|p\.m\.)?\s*(?:-|to|and|until|till)\s*(\d{1,2})(?::(\d\d))?\s*(am|pm|a\.m\.|p\.m\.)?", t)
    if not m:
        return None
    h1, m1, ap1, h2, m2, ap2 = m.groups()
    ap1 = ap1 or ap2
    a = _hour(h1, ap1, default_pm=not (m1 and int(h1) > 12)) + (int(m1) / 60 if m1 else 0)
    b = _hour(h2, ap2, default_pm=not (m2 and int(h2) > 12)) + (int(m2) / 60 if m2 else 0)
    if b <= a:
        b += 12 if b + 12 > a else 24
    start = dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=a)
    end = dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=b)
    if end < now:                        # "today 2-5 pm" sent after the event -> ignore
        return None
    return start, end


def parse_kw(text: str) -> float | None:
    m = re.search(r"(\d{2,4})\s*kw", text.lower())
    return float(m.group(1)) if m else None
