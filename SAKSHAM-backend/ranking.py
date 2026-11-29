import re
from collections import Counter
from math import log1p

from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

import pandas as pd

from profile_input import eligible, preference_matches


def tokens(text):
    return re.findall(r"[a-z0-9]+(?:[+#]+)?", text.casefold())


def evidence(p, row):
    background = " ".join([*p["skills"], p["summary"], p["projects"]]).casefold()
    matched, missing = [], []
    for skill in row["required_skills"]:
        pattern = r"(?<!\w)" + re.escape(skill.casefold()) + r"(?!\w)"
        (matched if re.search(pattern, background) else missing).append(skill)
    return matched, missing


class Ranker:
    def __init__(self, rows, model):
        self.rows = rows
        self.model = model

        texts = [" ".join([r["title"], *r["roles"], r["description"], *r["required_skills"]]) for r in rows]
        self.positions = {r["id"]: i for i, r in enumerate(rows)}
        self.counts = [Counter(tokens(text)) for text in texts]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average_length = sum(self.lengths) / max(1, len(rows))
        df = Counter(word for counts in self.counts for word in counts)
        self.idf = {word: log1p((len(rows) - n + 0.5) / (n + 0.5)) for word, n in df.items()}
        if texts:
            self.vectorizer = TfidfVectorizer(tokenizer=tokens, token_pattern=None)
            matrix = self.vectorizer.fit_transform(texts)
            self.svd = TruncatedSVD(n_components=min(12, *matrix.shape), random_state=17)
            self.embeddings = normalize(self.svd.fit_transform(matrix))

    def bm25(self, query, i):
        counts = self.counts[i]
        penalty = 1.2 * (0.25 + 0.75 * self.lengths[i] / self.average_length)
        return sum(self.idf[t] * counts[t] * 2.2 / (counts[t] + penalty)
                   for t in sorted(set(tokens(query))) if t in counts)

    def rank(self, p, method):
        candidates = [row for row in self.rows if eligible(p, row)]
        if not candidates:
            return []
        query = " ".join([*p["roles"], *p["skills"], p["projects"], p["summary"]])
        if method == "legacy":
            scores = self.legacy(p, candidates)
        elif method == "bm25":
            scores = [self.bm25(query, self.positions[r["id"]]) for r in candidates]
        elif method == "embedding":
            vector = normalize(self.svd.transform(self.vectorizer.transform([query])))[0]
            scores = [self.embeddings[self.positions[r["id"]]] @ vector for r in candidates]
        else:
            raise ValueError("Unknown ranker")

        def order(pair):
            row, score = pair
            soft = sum(ok for key, ok in preference_matches(p, row).items() if not p["require_" + key])
            return (-round(float(score), 10), -soft if method != "legacy" else 0, row["id"])
        return sorted(zip(candidates, scores), key=order)

    def legacy(self, p, candidates):
        features = []
        for row in candidates:
            skills = set(row["required_skills"])
            overlap = len(skills.intersection(p["skills"])) / max(1, len(skills))
            features.append([overlap, int(preference_matches(p, row)["location"])])
        frame = pd.DataFrame(features, columns=["skill_overlap", "location_match"])
        return self.model.predict_proba(frame)[:, 1]


def result(p, row, score):
    matched, missing = evidence(p, row)
    reasons = []
    for key, ok in preference_matches(p, row).items():
        if ok:
            value = ", ".join(sorted(set(p["roles"]).intersection(row["roles"]))) if key == "roles" else row[key]
            reasons.append(f"Matches your {key} preference ({value}).")
    if matched:
        reasons.append(f"Your profile mentions {', '.join(matched)}, which the listing requests.")
    if missing:
        reasons.append(f"The listing also requests {', '.join(missing)}. These have no matching mention in your profile.")
    return dict(row, score=float(score), matched_skills=matched, missing_skills=missing,
                explanation=" ".join(reasons))
