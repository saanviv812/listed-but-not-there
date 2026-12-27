"""Two small question sets whose answers are decided by code, not by a person or an AI.

codes:     the question holds an exact product code taken from the catalogue.
no_answer: the question asks for a code or a subject that appears in no dataset record.
Run: python src/make_small_sets.py
"""
import json
import random
import re
from pathlib import Path

import corpus
import measure

OUT = Path(__file__).parents[1] / "results"
ASK = ["I need {}.", "Where can I get the {} product?", "Find the NASA dataset with the code {}.",
       "I want to download {} files for my project."]
# Subjects that NASA's Earth data does not hold. Each is kept only if its key word is in no record.
SUBJECTS = [("UPI payment volumes for Hyderabad", "upi"), ("IPL cricket scores since 2015", "cricket"),
            ("Bollywood box office collections by week", "bollywood"), ("Sensex closing prices", "sensex"),
            ("NEET exam ranks by state", "neet"), ("Swiggy restaurant ratings in Pune", "swiggy"),
            ("Aadhaar enrolment counts by district", "aadhaar"), ("podcast listening hours by age", "podcast"),
            ("smartphone sales by brand", "smartphone"), ("Netflix viewing by country", "netflix"),
            ("chess ratings of Indian players", "chess"), ("passport applications processed each month", "passport"),
            ("kidney transplant waiting lists", "transplant"), ("mutual fund returns", "mutual fund"),
            ("Tamil film song lyrics", "lyrics"), ("used car prices in Mumbai", "used car"),
            ("Kannada newspaper archives", "newspaper"), ("wedding venue bookings in Jaipur", "wedding"),
            ("electric scooter registrations", "scooter"), ("hotel occupancy in Goa", "occupancy")]


def main():
    rows = corpus.datasets()
    record = "\n".join(corpus.text_for_words(d).lower() for d in rows)
    names = {d["shortName"].lower() for d in rows}
    rng = random.Random(7)
    # a code has a letter and a digit and no spaces, like MOD13Q1
    codes = sorted({d["shortName"] for d in rows if re.fullmatch(r"(?=.*\d)(?=.*[A-Za-z])[\w.-]{5,30}", d["shortName"])})
    picked = rng.sample(codes, 101)[:100]
    if "MOD13Q1" not in picked:
        picked[0] = "MOD13Q1"
    code_set = [{"question": rng.choice(ASK).format(c), "code": c,
                 "answer": [d["globalId"] for d in rows if d["shortName"] == c]} for c in picked]

    fake = []
    for c in rng.sample(codes, 400):
        digits = [i for i, ch in enumerate(c) if ch.isdigit()]
        i = rng.choice(digits)
        wrong = c[:i] + rng.choice([d for d in "0123456789" if d != c[i]]) + c[i + 1:]
        if wrong.lower() not in record and wrong.lower() not in names and len(fake) < 30:
            fake.append({"question": rng.choice(ASK).format(wrong), "kind": "code that does not exist", "near": c})
    subjects = [{"question": f"I need {s}.", "kind": "subject not in the catalogue"}
                for s, key in SUBJECTS if not re.search(rf"\b{re.escape(key)}\b", record)]
    dropped = [s for s, key in SUBJECTS if re.search(rf"\b{re.escape(key)}\b", record)]
    OUT.mkdir(exist_ok=True)
    (OUT / "small_sets.json").write_text(json.dumps(
        {"codes": code_set, "no_answer": fake + subjects}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(code_set), "code questions,", len(fake), "codes that do not exist,", len(subjects), "missing subjects. Dropped:", dropped)


if __name__ == "__main__":
    main()
