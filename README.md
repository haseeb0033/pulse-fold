# Pulse Fold

[Launch the live browser demo](https://haseeb0033.github.io/pulse-fold/) • Original Python grouping engine via Pyodide; synthetic CSV, edit/reset and JSON export, client-only. First load downloads the pinned browser runtime from CDN. Use sanitized input only. The desktop Flask version remains unchanged.

**A local alert review desk for on-call handovers.** Group repeated notifications across pods while keeping each event available for inspection. Compare exact matching against a text-based grouping strategy before changing any monitoring rules.

![Running Pulse Fold demo with the synthetic Karachi checkout incident expanded](docs/desktop.png)

A [Grafana user reported receiving two to four notifications for the same alert](https://github.com/grafana/grafana/issues/81198). Pulse Fold explores the review burden that follows. It does not fix the upstream cause, suppress pages, contact services or acknowledge incidents.

## Run the demo

Use Python 3.12 with a browser. From this repository on Linux or macOS run

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

On Windows use `.venv\Scripts\activate` for activation. Open **http://127.0.0.1:5054**. Keep this development server on loopback.

1. The [generated shift](demo.csv) has seven events. Exact matching gives seven groups. NLP gives four.
2. Expand Checkout in Karachi. Three messages describe a full database pool. The group inherits critical severity from P2. A Lahore message and a Karachi resolution stay separate.
3. Open the CSV editor, change Karachi to Multan, then click **Rebuild groups**. Export JSON to inspect the updated groups, shared terms and all seven event IDs. Reset returns to the synthetic demo.

<img src="docs/mobile.png" width="310" alt="Real mobile-size browser capture of the synthetic alert replay">

## Bring a sanitized export

Use the exact CSV header shown in the demo. Provide 1–400 records, unique IDs, ISO timestamps with UTC offsets, case-sensitive scope labels, firing or resolved state, and warning or critical severity. Fields must contain 1–500 characters. Quote messages containing commas. Input is trimmed and times are normalized to UTC. Exported evidence includes message text, so remove credentials and personal data first.

## How grouping works

- Parse, validate and order by timestamp and ID. Require matching service, environment, region, state and detected standalone 4xx/5xx numbers. Cap each group at ten minutes from its first alert.
- Normalize common English operations terms, remove selected instance identifiers and duration values, and build unigram and bigram TF-IDF vectors over the current replay batch.
- Score an event against every member of a candidate group. The **lowest cosine similarity** must reach 0.55. This limits chains where only adjacent messages resemble each other. If the best two qualifying groups are within 0.06, start a separate group.
- Surface critical groups first. Export preserves the original IDs and messages after whitespace trimming. The processing core is available as `engine.group(engine.parse(csv_text))`.

## Reproduce the stress test

```sh
python -m unittest -v
python evaluate.py
```

Eight tests cover time chaining, scope separation, status codes, invalid inputs, normalization, empty vectors, escaped HTML and export integrity. Compare output with [results.json](results.json).

The synthetic generator sweeps six cutoffs on two development services. It selects the highest pairwise F1 with ties favoring a higher cutoff. A separate 252-event replay uses four new service names and modified message variants. Both methods share scope and time constraints. A predicted link is any pair placed in the same group. Ground truth comes from the generator's incident IDs.

| Method | Groups | Correct links | False links | Missed links | Pair F1 |
|---|---:|---:|---:|---:|---:|
| Exact message | 204 | 48 | 0 | 228 | 0.2963 |
| Pulse Fold | 108 | 216 | 0 | 60 | 0.8780 |

**Limits.** The templates overlap and service names are grouping keys. These checks do not establish performance on new operational language. No model was trained on production logs. Removing a host identifier can merge independent failures. Resolutions are separate records and do not reset a firing group. Unrelated numbers can look like HTTP codes. Batch IDF depends on the input mix. The greedy search is quadratic and order-sensitive. Always inspect events before acting.

**Pilot idea.** An operations consultancy could offer a read-only alert audit with customer-specific dictionaries. First compare false merges, missed incidents and handover time with engineers on permissioned historical shifts. No revenue, deployment or time savings are claimed.

Original synthetic fixtures and AI-assisted implementation with OpenAI Codex. Screenshots show the running app on generated data. No third-party alert data is bundled. MIT license covers project files. Dependencies retain their own licenses.
