"""Evidence-grounded Q&A, discrepancy detection and comparison (Phase 2 Part 3).

Standard library only: no LLM, no network, no API keys. Answers are built
solely from stored evidence lines and facts, so nothing is generated that is
not present in the user's documents.

A "document" is a plain dict:
    {"id": int, "filename": str,
     "pages": [{"page_number": int, "text": str}],
     "facts": [serialized ExtractedFact dicts]}
"""

from __future__ import annotations

import re

MAX_EVIDENCE = 8
BOREHOLE = re.compile(r"\bBH(?:[-_ ]?[A-Z]{1,5})?[-_ ]?\d{1,6}\b", re.I)

INTENTS = {
    "depth": r"depth|deep|thick|interval",
    "mineral_grade": r"grade|assay|concentration|content|g/t|ppm",
    "mineral_quantity": r"reserve|resource|tonnage|quantity|production",
    "mineral": r"minerals?\b|\bore\b",
    "rock_type": r"rock|litholog",
    "formation": r"formations?\b",
    "location": r"where|location|located|district",
    "latitude": r"latitude|coordinate",
    "longitude": r"longitude|coordinate",
    "borehole_id": r"borehole|drill ?hole",
    "geological_structure": r"structure|fault|fold|fracture|joint|vein|shear",
    "geological_process": r"process|weathering|erosion|sedimentation|metamorph|volcan|mineraliz",
}

STOPWORDS = frozenset(
    "a an and are at be by can did do does document documents for from give has have how in is it "
    "list me of on or please report show tell that the there these this to was were what when where "
    "which who with any all about found mentioned geological".split()
)


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in words if w not in STOPWORDS}


def borehole_key(value: str) -> str:
    return re.sub(r"[-_ ]", "", value.upper())


def _boreholes(text: str) -> set[str]:
    return {borehole_key(m) for m in BOREHOLE.findall(text)}


def _lines(document: dict) -> list[tuple[int | None, str]]:
    """Unique evidence lines: stored page text, then any fact-only sources."""
    seen, lines = set(), []
    for page in document.get("pages", []):
        for raw in page.get("text", "").splitlines():
            line = raw.strip()
            if line and line not in seen and not re.fullmatch(r"--- Page \d+ ---", line):
                seen.add(line)
                lines.append((page.get("page_number"), line))
    for fact in _usable_facts(document):
        line = (fact.get("source_text") or "").strip()
        if line and line not in seen:
            seen.add(line)
            lines.append((fact.get("page_number"), line))
    return lines


def _usable_facts(document: dict) -> list[dict]:
    return [f for f in document.get("facts", []) if f.get("status") != "rejected"]


def _reference(document: dict, page: int | None, text: str) -> dict:
    return {"analysis_id": document["id"], "filename": document["filename"],
            "page_number": page, "source_text": text[:500]}


def answer_question(question: str, documents: list[dict]) -> dict:
    """Return the evidence lines that address the question, or say none do."""
    question = (question or "").strip()
    q_tokens = _tokens(question)
    intents = {name for name, pattern in INTENTS.items() if re.search(pattern, question, re.I)}
    wanted_holes = _boreholes(question)
    hole_tokens = set().union(*(_tokens(m) for m in BOREHOLE.findall(question)), set())

    scored = []
    for document in documents:
        lines = _lines(document)
        doc_holes = set().union(*(_boreholes(t) for _, t in lines), set())
        fact_sources = {}
        for fact in _usable_facts(document):
            fact_sources.setdefault((fact.get("source_text") or "").strip(), set()).add(fact["category"])
        for page, text in lines:
            if wanted_holes:
                here = _boreholes(text)
                # A line without an ID counts only if the whole document is about that hole.
                if here and not here & wanted_holes:
                    continue
                if not here and not (doc_holes and doc_holes <= wanted_holes):
                    continue
            matched = intents & fact_sources.get(text, set())
            overlap = (q_tokens - hole_tokens) & _tokens(text)
            # A specific intent must be met by a fact or by a shared word.
            if intents - {"borehole_id"}:
                if not matched - {"borehole_id"} and not (overlap and not wanted_holes):
                    continue
            elif not overlap and not (matched or (wanted_holes and _boreholes(text))):
                continue
            score = 3 * len(matched) + len(overlap)
            scored.append((score, document, page, text))

    if intents:
        # Prefer typed fact matches over loose word matches.
        typed = [s for s in scored if s[0] >= 3]
        scored = typed or scored
    scored.sort(key=lambda s: -s[0])
    evidence = [_reference(d, p, t) for _, d, p, t in scored[:MAX_EVIDENCE]]

    if not evidence:
        return {"grounded": False, "evidence": [], "total_matches": 0,
                "answer": "I could not find evidence for this in the selected documents."}

    parts = []
    for number, item in enumerate(evidence, 1):
        page = f", page {item['page_number']}" if item["page_number"] else ""
        parts.append(f"[{number}] \"{item['source_text']}\" ({item['filename']}{page})")
    return {"grounded": True, "evidence": evidence, "total_matches": len(scored),
            "answer": "The documents state:\n" + "\n".join(parts)}


# field -> (categories, numeric tolerance or None for text, severity)
CHECKS = {
    "depth": ("depth", 0.01, "high"),
    "latitude": ("latitude", 0.001, "high"),
    "longitude": ("longitude", 0.001, "high"),
    "location": ("location", None, "medium"),
    "formation": ("formation", None, "medium"),
    "rock_type": ("rock_type", None, "medium"),
}


def _number(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _observations(document: dict) -> list[tuple[str, str, object, dict]]:
    """(subject, field, comparable value, reference) tuples for one document."""
    facts = _usable_facts(document)
    all_holes = set().union(*(_boreholes(t) for _, t in _lines(document)), set())
    observations = []
    for fact in facts:
        source = (fact.get("source_text") or "").strip()
        for field, (category, tolerance, _) in CHECKS.items():
            if fact.get("category") != category:
                continue
            raw = fact.get("normalized_value") or fact.get("value")
            value = _number(raw) if tolerance is not None else " ".join(str(raw).lower().split())
            if value is None or value == "":
                continue
            name = field
            if field == "depth":
                # Depth, thickness and interval are different quantities.
                label = re.match(r"\s*(depth|thickness|interval)", str(fact.get("value")), re.I)
                name = label.group(1).lower() if label else "depth"
            here = _boreholes(source)
            holes = here if len(here) == 1 else (all_holes if len(all_holes) == 1 and not here else set())
            if holes:
                subject = f"borehole {next(iter(holes))}"
            elif not all_holes and field != "depth":
                subject = f"document {document['id']}"
            else:
                continue  # Cannot tell which borehole the value belongs to.
            observations.append((subject, name, value, _reference(document, fact.get("page_number"), source)))
    return observations


def _differs(a, b, field: str) -> bool:
    tolerance = CHECKS.get(field, ("", 0.01 if field in ("thickness", "interval") else None, ""))[1]
    if tolerance is None:
        return not (a in b or b in a)
    if field in ("latitude", "longitude"):
        return abs(a - b) > tolerance
    return abs(a - b) > tolerance * max(abs(a), abs(b))


def detect_discrepancies(documents: list[dict]) -> list[dict]:
    """Flag conflicting values for the same subject, within or across documents."""
    groups: dict[tuple[str, str], list] = {}
    for document in documents:
        for subject, field, value, reference in _observations(document):
            groups.setdefault((subject, field), []).append((value, reference))

    results = []
    for (subject, field), entries in sorted(groups.items()):
        distinct = []
        for value, reference in entries:
            if all(_differs(value, seen, field) for seen, _ in distinct):
                distinct.append((value, reference))
        if len(distinct) < 2:
            continue
        ids = {reference["analysis_id"] for _, reference in distinct}
        results.append({
            "subject": subject,
            "field": field,
            "severity": CHECKS.get(field, ("", None, "high"))[2],
            "scope": "across_documents" if len(ids) > 1 else "within_document",
            "values": [value for value, _ in distinct],
            "evidence": [reference for _, reference in distinct][:MAX_EVIDENCE],
            "note": "Potential discrepancy. A geologist should check the sources.",
        })
    return results


def compare_documents(documents: list[dict]) -> dict:
    """Per-category values for each document, with shared and unique values."""
    categories: dict[str, dict[int, dict[str, dict]]] = {}
    for document in documents:
        for fact in _usable_facts(document):
            if fact["category"] in ("depth", "mineral_grade", "mineral_quantity"):
                label = re.match(r"\s*([A-Za-z]+)", str(fact.get("value")))
                value = f"{label.group(1).lower() + ' ' if label else ''}" \
                        f"{fact.get('normalized_value')} {fact.get('normalized_unit')}"
            else:
                value = " ".join(str(fact.get("value")).lower().split())
            per_doc = categories.setdefault(fact["category"], {}).setdefault(document["id"], {})
            per_doc.setdefault(value, _reference(document, fact.get("page_number"), fact.get("source_text") or ""))

    rows = []
    for category, by_doc in sorted(categories.items()):
        sets = [set(by_doc.get(d["id"], {})) for d in documents]
        common = sorted(set.intersection(*sets))
        rows.append({
            "category": category,
            "common": common,
            "documents": [{
                "analysis_id": d["id"],
                "values": [{"value": v, "evidence": ref} for v, ref in sorted(by_doc.get(d["id"], {}).items())],
                "unique": sorted(s - set().union(*(o for j, o in enumerate(sets) if j != i), set())),
            } for i, (d, s) in enumerate(zip(documents, sets))],
        })
    return {"documents": [{"analysis_id": d["id"], "filename": d["filename"]} for d in documents],
            "categories": rows}
