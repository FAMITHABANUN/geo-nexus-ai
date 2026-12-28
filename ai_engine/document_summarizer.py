
import re

from ai_engine.geological_nlp import (
    normalize_geological_text,
    identify_geological_keywords
)

from ai_engine.entity_recognition import recognize_entities


def extract_summary_sentences(text: str) -> list:
    """
    Combine wrapped PDF text lines into complete sentences.
    Ignore page markers, headings and labelled metadata fields.
    """

    lines = text.splitlines()
    paragraphs = []
    current_paragraph = []

    metadata_pattern = re.compile(
        r"^(Location|Mineral|Survey Date|Borehole ID|Depth|"
        r"Rock Type|Formation|Latitude|Longitude)\s*:",
        re.IGNORECASE
    )

    for line in lines:
        line = line.strip()

        if not line:
            if current_paragraph:
                paragraphs.append(" ".join(current_paragraph))
                current_paragraph = []
            continue

        if re.match(r"^---\s*Page\s+\d+\s*---$", line, re.IGNORECASE):
            continue

        if metadata_pattern.match(line):
            continue

        if line.lower() in [
            "geo nexus ai",
            "geological survey report",
            "report summary:"
        ]:
            continue

        if (
            line.isupper()
            and len(line) < 80
            and not re.search(r"[.!?]", line)
        ):
            continue

        current_paragraph.append(line)

        if re.search(r"[.!?][\"')\]]?$", line):
            paragraphs.append(" ".join(current_paragraph))
            current_paragraph = []

    if current_paragraph:
        paragraphs.append(" ".join(current_paragraph))

    sentences = []

    for paragraph in paragraphs:
        parts = re.split(r"(?<=[.!?])\s+", paragraph)

        sentences.extend(
            part.strip()
            for part in parts
            if part.strip()
        )

    return sentences


def score_sentence(sentence: str, keywords: dict, entities: dict) -> int:
    """Calculate sentence importance using geological information."""

    sentence_lower = sentence.lower()
    score = 0

    for category, terms in keywords.items():
        for term in terms:
            if re.search(
                rf"\b{re.escape(term)}\b",
                sentence_lower
            ):
                score += 2

    entity_values = []

    for values in entities.values():
        if isinstance(values, list):
            entity_values.extend(values)

        elif isinstance(values, dict):
            entity_values.extend(
                value for value in values.values() if value
            )

    for entity in entity_values:
        if entity.lower() in sentence_lower:
            score += 3

    return score


def summarize_geological_document(
    text: str,
    max_sentences: int = 5
) -> dict:
    """
    Generate an extractive geological document summary.
    """

    cleaned_text = normalize_geological_text(text)

    if not cleaned_text:
        return {
            "summary": "",
            "summary_sentences": [],
            "total_sentences": 0,
            "summary_sentence_count": 0,
            "compression_ratio": 0.0,
            "message": "No text available for summarization."
        }

    if max_sentences < 1:
        raise ValueError("max_sentences must be at least 1.")

    sentences = extract_summary_sentences(cleaned_text)

    keywords = identify_geological_keywords(cleaned_text)
    entities = recognize_entities(cleaned_text)

    scored_sentences = []

    for index, sentence in enumerate(sentences):
        score = score_sentence(sentence, keywords, entities)

        scored_sentences.append({
            "index": index,
            "sentence": sentence,
            "score": score
        })

    selected = sorted(
        scored_sentences,
        key=lambda item: (-item["score"], item["index"])
    )[:max_sentences]

    selected.sort(key=lambda item: item["index"])

    summary_sentences = [
        item["sentence"]
        for item in selected
    ]

    summary = " ".join(summary_sentences)

    compression_ratio = (
        len(summary.split()) / len(cleaned_text.split())
        if cleaned_text.split()
        else 0.0
    )

    return {
        "summary": summary,
        "summary_sentences": summary_sentences,
        "total_sentences": len(sentences),
        "summary_sentence_count": len(summary_sentences),
        "compression_ratio": round(compression_ratio, 2),
        "message": "Geological document summarized successfully."
    }
