# GroundCheck

Check an AI support answer against a short English policy. Each claim gets a verdict, a reason and the closest policy sentence when relevant. No API key is needed.

## Run locally

On Windows with Python 3.13, run `.\run.bat` from the repository root. It creates a local virtual environment, installs dependencies and starts the app.

On macOS or Linux, run this command inside your Python environment.

```sh
python -m pip install -r requirements.txt && python -m streamlit run app.py
```

For manual setup in Windows PowerShell, the equivalent commands are

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

Open [localhost:8501](http://localhost:8501). Try **Mixed**, edit either input, and select any facts the answer must cover. The review updates automatically. Download the report as JSON if you want to keep it. Loading another example resets both inputs.

## Example

The sample policy allows returns within 30 days, gives a refund time of 5 business days and requires a receipt.

| Claim | Verdict | Why |
| --- | --- | --- |
| Buyers can send items back within 30 days. | Supported | Matches the return window after vocabulary normalization |
| Refunds take 10 business days. | Contradicted | The policy says 5 |
| Return shipping is free. | Unsupported | The policy makes no promise about shipping costs |

One of three claims is supported, so the score is **33.3%**. The required receipt is missing. Missing facts are listed separately because a correct answer can still be incomplete.

## Python API

The core checker uses only the standard library.

```python
from checker import check

report = check(
    reference="Trials last 14 days. A card is required.",
    answer="Trials last 7 days.",
    required=["A card is required."],
)
print(report)
```

Use exact policy sentences from `split_claims(reference)` for the optional required list. A contradicted fact stays on the missing list until the answer states it correctly.

## How it works

1. Split both inputs at sentence boundaries, line breaks, semicolons and some conjunctions. One fact per line works best.
2. Normalize common support synonyms and extract numbers, units and negations.
3. Compare every claim with every policy sentence. Check for matching content and qualifiers before checking polarity and values. A changed quantity with matching units or a reversed rule counts as a contradiction.
4. Prefer a supported match, then a contradiction, then related but insufficient evidence. With no detected connection, label the claim **Off topic**. A small support vocabulary helps distinguish unsupported benefits from unrelated topics.
5. Within each verdict, rank evidence by the fraction of claim words matched. With MiniLM enabled, the ranking uses 70% word coverage and 30% cosine similarity. A similarity of at least 0.45 also counts as a topic connection. These are heuristic settings. Similarity alone cannot prove support.

The optional MiniLM toggle uses FastEmbed to download `sentence-transformers/all-MiniLM-L6-v2` on first use. If it fails, the app warns you and continues with rules. Inference runs on the app host. On a public deployment, use sample text only.

## Tests

After installing dependencies, run `python -m unittest discover -s tests -v` with the same interpreter used for Streamlit. For just the dependency-free checker, run `python -m unittest discover -s tests -p test_checker.py`.

The examples cover supported, unsupported, mixed, contradictory and off-topic answers. Tests also check evidence selection, missing facts, decimals, changed units and the Streamlit workflow.

## Limitations and next improvement

- Word order is lost. “Customers pay sellers” and “Sellers pay customers” can look identical.
- Different numbers can describe compatible bounds. The checker treats “within 3 days” and “within 5 days” as conflicting values.
- Complex clauses, paraphrases, pronouns and facts spread across sentences can be missed. If two policy sentences conflict, a direct match wins.
- The score measures the share of supported claims. It does not measure model confidence.

With more time I would evaluate a natural language inference model on a labeled set of paraphrases, role reversals and conditional policies, measuring false positives against this baseline.

## Publish and deploy

1. Push this folder as the root of a public GitHub repository. Review the files before publishing. The ignore file excludes local environments, logs and Streamlit secrets.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), create an app from that repository, select the `main` branch and `app.py`, and choose Python 3.13 or 3.14.
3. Deploy, then open the public URL in a signed-out window and verify the Mixed example shows 33.3%. No secrets or additional services are needed.
