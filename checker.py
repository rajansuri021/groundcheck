"""Small, conservative evidence checker for short English policies."""
import re

# Normalize common support vocabulary before comparing content words.
ALIASES = {
    "buyers": "customer", "customers": "customer", "buyer": "customer",
    "products": "item", "product": "item", "items": "item",
    "returns": "return", "returned": "return", "refunds": "refund",
    "receipts": "receipt", "mandatory": "required", "needed": "required",
    "days": "day", "hours": "hour", "weeks": "week", "months": "month",
    "takes": "take", "allowed": "permitted", "must": "required",
}
IGNORE = set("a an the is are be was were you your we our it they this that for of to in with can may".split())
NEGATIONS = {"not", "never", "no", "without"}
UNITS = {"day", "hour", "week", "month", "year", "%", "$", "€", "£", "₹"}
SUPPORT_TERMS = {"return", "refund", "receipt", "shipping", "delivery", "customer", "purchase", "order", "warranty", "discount"}
PRIORITY = {"Supported": 3, "Contradicted": 2, "Unsupported": 1, "Off topic": 0}


def split_claims(text):
    # Keep decimal points and split simple independent clauses.
    boundary = (r"(?<=[.!?])\s+|[;\n]+"
                r"|,?\s+(?:and|but)\s+(?=[^,.!?;]*\b(?:is|are|can|must|take|takes|will|has|have)\b)")
    parts = re.split(boundary, text.strip(), flags=re.I)
    return [part.strip(" \t•-") for part in parts if part.strip(" \t•-")]


def features(text):
    text = text.lower().replace("’", "'").replace("cannot", "can not").replace("n't", " not")
    text = re.sub(r"\bsend (.*?) back\b", r"return \1", text)
    tokens = re.findall(r"\d+(?:\.\d+)?|[a-z]+|[%$€£₹]", text)
    words = {ALIASES.get(t, t) for t in tokens if t.isalpha()} - IGNORE
    numbers = [t for t in tokens if t[0].isdigit()]
    units = (words | set(tokens)) & UNITS
    return words - NEGATIONS, numbers, units, bool(words & NEGATIONS)


def compare(claim, fact, similarity):
    words, nums, units, negative = claim
    source, values, measures, denied = fact
    common = words & source
    topic = common - UNITS - {"within", "take", "required", "permitted", "business"}
    coverage = len(common) / max(len(words), 1)
    rank = 0.7 * coverage + 0.3 * similarity

    related = (words & SUPPORT_TERMS) and (source & SUPPORT_TERMS)
    if not common and not related and similarity < 0.45:
        return "Off topic", "No topic overlap found.", rank
    if not topic or words - source:
        return "Unsupported", "The policy does not establish all parts of this claim.", rank
    if units != measures or bool(nums) != bool(values):
        return "Unsupported", "A quantity or unit is missing or different.", rank
    if source - words - {"customer", "item", "take", "permitted"}:
        return "Unsupported", "The policy contains additional details or conditions.", rank
    if negative != denied:
        return "Contradicted", "The claim reverses the policy's wording.", rank
    if nums != values:
        return "Contradicted", f"Policy gives {', '.join(values)}. Claim gives {', '.join(nums)}.", rank
    return "Supported", "Content words, quantities and polarity match.", rank


def check(reference, answer, required=(), embed=None):
    """Required facts must be selected from split_claims(reference)."""
    facts, claims = split_claims(reference), split_claims(answer)
    if not facts or not claims:
        raise ValueError("Enter both a policy and an answer.")
    if not set(required).issubset(facts):
        raise ValueError("Choose required facts from the policy.")
    vectors = list(embed(facts + claims)) if embed else None
    sources = [features(fact) for fact in facts]
    results, covered = [], set()

    for i, claim in enumerate(claims):
        parsed = features(claim)
        candidates = []
        for j, source in enumerate(sources):
            # MiniLM outputs normalized vectors, so their dot product is cosine similarity.
            similarity = float(vectors[len(facts) + i] @ vectors[j]) if vectors is not None else 0
            verdict, reason, rank = compare(parsed, source, similarity)
            candidates.append((verdict, reason, rank, facts[j]))

        # Prefer direct evidence over a similar sentence with a conflicting number.
        verdict, reason, _, evidence = max(candidates, key=lambda c: (PRIORITY[c[0]], c[2]))
        if verdict == "Supported":
            covered.add(evidence)
        results.append(dict(claim=claim, verdict=verdict, reason=reason,
                            evidence=None if verdict == "Off topic" else evidence))

    supported = sum(row["verdict"] == "Supported" for row in results)
    return {"claims": results, "score": round(100 * supported / len(results), 1),
            "missing": [fact for fact in required if fact not in covered]}
