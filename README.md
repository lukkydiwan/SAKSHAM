# SAKSHAM internship search

Describe your background, set your required preferences and inspect the evidence behind each result. The demo has 25 educational listings adapted from the original SAKSHAM CSV. Roles, descriptions and work modes are synthetic. The source supplies no employer names or application links. The UI identifies demo entries and shows application availability explicitly.

## Start the demo

From the repository root with Docker Compose:

```sh
docker compose up --build -d
docker compose exec api python evaluate.py
docker compose exec api python -m unittest test_recommendations
```

Open [the student form](http://localhost:8189). The web container serves the compiled React application and proxies `/api/` to Flask. The API container waits for PostgreSQL, applies the SQL migration, and seeds stable IDs in one transaction. Repeat with `docker compose exec api python catalog.py` and `docker compose restart api` after changing catalog data. Restart refreshes the per-process search index. `docker compose down` retains the database volume.

**Native development.** Use Python 3.12 or 3.13, Node 22, and a local PostgreSQL database. Set `DATABASE_URL` to a PostgreSQL connection URI for a database your account can create tables in. From the root:

```sh
python -m pip install -r SAKSHAM-backend/requirement.txt
python SAKSHAM-backend/catalog.py
python -m flask --app SAKSHAM-backend/app run --port 5000
```

In a second terminal run `npm --prefix saksham-intern-match-main ci`, then `npm --prefix saksham-intern-match-main run dev`. Open localhost:8080. Vite proxies API requests to port 5000. Set `SAKSHAM_API_URL` to override the development proxy target. Evaluation and unit checks read the versioned snapshot directly and run without a database service or API key.

## Follow a student through the system

1. **Original system.** Read `SAKSHAM-backend/app.py`, `train_model.py`, `training_data.csv` and `internships.csv`. The original Flask endpoint filtered by education and at least one exact skill, then ranked by a checked-in logistic regression trained on skill overlap and city equality. A live Flask test-client call to `/ans` with bachelor, Python/SQL (lowercase), Shillong returned IDs 2, 3, 13, 22. ID 2 scored 0.77546. Its top-five array contract remains available. The old React form sent a string for skills and incompatible degree names, then tried to read an object from the array response. Its language selector had no translation implementation. The repository had frontend-only Lovable deployment instructions, no résumé upload, and no ranking evaluation.
2. **Student flow.** Read `src/pages/Home.tsx` and `Results.tsx` under the frontend, then backend `profile_input.py`, `catalog.py` and `migrations/001_catalog.sql`. Try bachelor, Python and SQL, project “Built a Flask REST API”, backend, Shillong, on-site. Require Shillong. Edit the location to Kochi to see the empty state. Search stores no student profile or résumé in SQL.
3. **Ranking.** Read `ranking.py`. The shared candidate filter checks minimum education and every required preference. A required role accepts any one of the supplied role tags. Location is case-insensitive exact city text. Work mode is a separate field. Every eligible candidate is scored, including partial and zero skill overlaps. The legacy comparison uses the original model's two features on this common pool. The original endpoint retains its own skill gate. BM25 uses unique query tokens and standard length normalization (k1=1.2, b=0.75). Local latent semantic analysis fits TF-IDF and a 12-component truncated SVD on listing text alone with seed 17. Listing vectors are normalized and precomputed once per index. Queries use the fitted listing transform and cosine similarity. This small dense embedding requires no external model service. Exact scoring in memory is sufficient for 25 rows. For the text rankers, flexible preference matches break equal scores (rounded to ten decimals), followed by ascending listing ID. The legacy scorer breaks ties by ID. Run `python SAKSHAM-backend/evaluate.py --split dev` to compare their orders.
4. **Evaluation.** Read `SAKSHAM-backend/evaluation/v1/` and `evaluate.py`. Run `python SAKSHAM-backend/evaluate.py` for the held-out report. It prints the per-profile pool size, strong fits, both metrics, top IDs and macro averages.
5. **Explanation.** Read `evidence()` and `result()` in `ranking.py`. Remove Flask from the sample project to move it into the gap list. Each reason uses a matching preference or literal whole skill phrase from the catalog and profile. Text mentions are self-reported evidence, with no proficiency or negation analysis. Scores and explanations are computed separately. The tests check a skill supported by a project and a missing skill independently of rank.
6. **Verification.** Run `python -m unittest discover -s SAKSHAM-backend`, then build with `npm --prefix saksham-intern-match-main run build`. Against a running stack, install Playwright with `python -m pip install playwright`, run `python -m playwright install chromium`, then `python SAKSHAM-backend/browser_check.py`. Set `CHROME_PATH` to use an installed Chrome executable or `DEMO_URL` for another frontend address.

## Recommendation API

POST JSON to `/recommendations` on Flask or `/api/recommendations` on the frontend origin. Example request:

```json
{
  "education": "bachelor",
  "skills": ["python", "sql"],
  "projects": "Built a Flask REST API",
  "summary": "I build database services.",
  "roles": ["backend"],
  "location": "Shillong",
  "mode": "on-site",
  "require_location": true,
  "require_mode": false,
  "require_roles": false
}
```

Required fields are education (`10th`, `12th`, `diploma`, `bachelor`, `master`), skills and roles (nonempty string arrays). Work mode accepts an empty string, `remote`, `hybrid` or `on-site`. Optional text defaults to empty. Flags default to false. For mandatory roles use the catalog tags, e.g. `backend`, `software engineering`, `ai engineering`, `data science` or `product design`. Missing required preference values and invalid fields return HTTP 400 with an `error` string.

HTTP 200 returns `ranker`, `eligible_count` before truncation, and up to ten `internships` sorted best first. Each item contains its stable ID, title, nullable company, location, mode, roles, minimum education, description, required skills, source, nullable source/application URLs, status, numeric score, matched and missing skills, and explanation. Scores are method-specific. An empty search returns count zero and an empty array. Archived rows are omitted. An active row with an application URL exposes a working Apply link.

## Preliminary offline comparison

The v1 snapshot fixes 25 listing IDs, two development profiles and six held-out profiles. The 200 profile/listing judgments were assigned from role, main skill requirements and profile evidence before inspecting ranking outputs. Grade 2 means the role aligns and the main requirements are supported. Grade 1 means the role aligns with a meaningful gap. Grade 0 means weak alignment or mismatch. Only grade 2 counts as relevant in both primary metrics. Unjudged eligible pairs stop evaluation. The student/user has not independently reviewed these labels.

BM25 was fixed as the demo default before test evaluation for its transparent keyword scoring. No weights were tuned and no hybrid was tested. The same candidates and judgments feed all three rankers. Each profile contributes equally. P@5 always divides by five, even when fewer results are available. R@10 divides by all strong eligible listings. Profiles with zero strong listings contribute zero precision and are excluded from mean recall. As a hand check, for 11 results in ID order with only IDs 1 and 11 relevant, P@5 = 1/5 and R@10 = 1/2. The test suite verifies both values.

| Held-out method | Profiles | Zero strong | Mean P@5 | Mean R@10 |
|---|---:|---:|---:|---:|
| Original logistic scorer | 6 | 2 | 0.167 | 1.000 |
| BM25 | 6 | 2 | 0.167 | 1.000 |
| Local SVD embedding | 6 | 2 | 0.167 | 1.000 |

| Test profile | Eligible | Strong | P@5 (all) | R@10 (all) |
|---|---:|---:|---:|---:|
| AI research | 25 | 1 | 0.2 | 1 |
| Web builder | 24 | 1 | 0.2 | 1 |
| Analyst | 24 | 2 | 0.4 | 1 |
| Remote editor | 2 | 1 | 0.2 | 1 |
| Career switch | 24 | 0 | 0 | Excluded |
| City search | 0 | 0 | 0 | Excluded |

On development, all methods scored 0.200 P@5 and 1.000 R@10 across two profiles with 24 and 4 eligible candidates respectively. Both had one strong listing.

**Two differences hidden by the averages.** For the analyst, the legacy top two were Business Analyst and Finance. Finance shared Excel and the preferred city. BM25 placed Business Analyst and Data Science first and second, while the embedding reversed them. Both are labeled strong. For the career switcher, the legacy scorer put Finance first on city and Excel overlap. BM25 put Backend Developer first, matching the stated role and database interest. The embedding put UI/UX Design first. The backend listing is plausible with a skills gap, so its improved position earns no binary credit.

A small demo catalog, sparse strong labels and six synthetic test profiles limit conclusions. Four profiles supply the entire recall estimate. Exact skill mentions miss synonyms and can include negated statements. These results provide no evidence of placement success or superiority on live postings.

## Deployment

On an authorized Docker host, build the Compose services, provide a private PostgreSQL volume, set a strong URL-safe `POSTGRES_PASSWORD` in the host environment, and put a TLS reverse proxy in front of the loopback web port. For a managed database, point the API's `DATABASE_URL` at it, run `python catalog.py` as a release step, then start Gunicorn and serve the built frontend with the supplied nginx routing. Keep the API and database private. Verify the example search and the Kochi empty case before sharing the demo URL.

## 90-second interview walkthrough

“I'll use the backend student from our development set. They have a bachelor's degree, know Python and SQL, and built a Flask REST API. I enter those details, choose backend, and require Shillong. Three listings survive the education and location checks. Backend Developer comes first. The result card shows where the match comes from: Python and SQL come from the skills field, and Flask appears in the project. Removing Flask makes that requirement visible as a gap. Changing the required city to Kochi produces an empty result.

“After eligibility, BM25 scores terms from the profile against each listing’s title, role, description and skills. I compared it with the repository’s original logistic regression and a local cosine-similarity embedding. I fixed the demo configuration before evaluating six held-out students. For each profile, I graded role alignment and support for the main requirements. Only strong fits counted toward the binary metrics.

“All three methods reached 0.167 mean precision at five and 1.0 recall at ten. Two profiles had no strong eligible listing, so only four contributed to recall. The same averages hid different orders. On the analyst profile, the embedding put Data Science first and BM25 put Business Analyst first. Both were strong fits. With only 25 demo listings and preliminary judgments, I’d want independent labels on a larger real catalog before choosing a ranker on quality alone.”
