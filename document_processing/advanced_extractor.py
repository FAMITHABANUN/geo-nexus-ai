
"""Advanced, evidence-grounded geological information extraction.

Independent of the Phase 1 extractor. Extracts structured facts while
retaining source evidence for review.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any


MAX_INPUT_LENGTH = 2_000_000
MAX_FACTS = 500
MAX_SOURCE_LENGTH = 2_000
MAX_VALUE_LENGTH = 500

DEPTH_UNITS = {
    "m": ("m", 1.0),
    "meter": ("m", 1.0),
    "meters": ("m", 1.0),
    "metre": ("m", 1.0),
    "metres": ("m", 1.0),
    "ft": ("m", 0.3048),
    "foot": ("m", 0.3048),
    "feet": ("m", 0.3048),
    "km": ("m", 1000.0),
    "kilometer": ("m", 1000.0),
    "kilometers": ("m", 1000.0),
    "kilometre": ("m", 1000.0),
    "kilometres": ("m", 1000.0),
}

MASS_UNITS = {
    "g/t": ("g/t", 1.0),
    "gpt": ("g/t", 1.0),
    "ppm": ("ppm", 1.0),
    "%": ("%", 1.0),
    "percent": ("%", 1.0),
    "percentage": ("%", 1.0),
    "kg": ("kg", 1.0),
    "tonne": ("tonne", 1.0),
    "tonnes": ("tonne", 1.0),
    "ton": ("tonne", 1.0),
    "tons": ("tonne", 1.0),
}

MINERALS = (
    "gold", "silver", "copper", "iron ore", "bauxite",
    "limestone", "quartz", "feldspar", "mica", "gypsum",
    "coal", "manganese", "chromite", "nickel", "zinc",
    "lead", "graphite", "uranium",
)

ROCK_TYPES = (
    "limestone", "granite", "basalt", "sandstone",
    "shale", "marble", "gneiss", "schist",
    "quartzite", "slate", "dolomite", "conglomerate",
)

GEOLOGICAL_PROCESSES = (
    "weathering", "erosion", "sedimentation",
    "metamorphism", "volcanism", "mineralization",
    "deposition", "folding", "faulting",
)

GEOLOGICAL_STRUCTURES = (
    "fault", "fold", "fracture", "joint",
    "vein", "bedding", "foliation", "shear zone",
)


@dataclass
class GeologicalFact:
    category: str
    value: str
    original_unit: str | None
    normalized_value: str | None
    normalized_unit: str | None
    source_text: str
    page_number: int | None
    confidence: float
    status: str = "pending_review"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _normalize_number(value: str) -> float:
    return float(value.replace(",", ""))


def _format_number(value: float) -> str:
    if value == 0:
        return "0"
    return f"{value:.6f}".rstrip("0").rstrip(".")


def _validate_input(text: str) -> None:
    if not isinstance(text, str):
        raise ValueError("Input must be a text string.")

    if not text.strip():
        raise ValueError("No geological text was provided.")

    if len(text) > MAX_INPUT_LENGTH:
        raise ValueError("Input exceeds the maximum extraction size.")


def _add_fact(
    facts: list[GeologicalFact],
    category: str,
    value: str,
    source: str,
    original_unit: str | None = None,
    normalized_value: str | None = None,
    normalized_unit: str | None = None,
    page_number: int | None = None,
    confidence: float = 0.90,
) -> None:
    if len(facts) >= MAX_FACTS:
        return

    source = source.strip()[:MAX_SOURCE_LENGTH]
    value = value.strip()[:MAX_VALUE_LENGTH]

    if not source or not value:
        return

    # Avoid identical facts being inserted twice from the same source.
    for existing in facts:
        if (
            existing.category == category
            and existing.value == value
            and existing.source_text == source
        ):
            return

    facts.append(
        GeologicalFact(
            category=category,
            value=value,
            original_unit=original_unit,
            normalized_value=normalized_value,
            normalized_unit=normalized_unit,
            source_text=source,
            page_number=page_number,
            confidence=max(0.0, min(1.0, confidence)),
        )
    )


def _extract_measurements(
    lines: list[str],
    facts: list[GeologicalFact],
) -> None:
    number = r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)"

    depth_pattern = re.compile(
        rf"\b(?:depth|thickness|interval)\b[^.\n:]*?"
        rf"[:=]?\s*{number}\s*"
        rf"(kilometres?|kilometers?|km|metres?|meters?|m|"
        rf"feet|foot|ft)\b",
        re.IGNORECASE,
    )

    grade_pattern = re.compile(
        rf"\b(?:grade|assay|concentration|content)\b[^.\n:]*?"
        rf"[:=]?\s*{number}\s*(g/t|gpt|ppm|%|percent)\b",
        re.IGNORECASE,
    )

    quantity_pattern = re.compile(
        rf"\b(?:reserve|resource|quantity|production|tonnage)\b"
        rf"[^.\n:]*?[:=]?\s*{number}\s*"
        rf"(tonnes?|tons?|kg)\b",
        re.IGNORECASE,
    )

    for line in lines:
        for pattern, category, unit_map in (
            (depth_pattern, "depth", DEPTH_UNITS),
            (grade_pattern, "mineral_grade", MASS_UNITS),
            (quantity_pattern, "mineral_quantity", MASS_UNITS),
        ):
            for match in pattern.finditer(line):
                numeric_value = _normalize_number(match.group(1))
                original_unit = match.group(2)
                normalized_unit, factor = unit_map[original_unit.lower()]
                normalized = _format_number(numeric_value * factor)

                _add_fact(
                    facts=facts,
                    category=category,
                    value=match.group(0),
                    source=line,
                    original_unit=original_unit,
                    normalized_value=normalized,
                    normalized_unit=normalized_unit,
                    confidence=0.90,
                )


def _extract_coordinates(
    lines: list[str],
    facts: list[GeologicalFact],
) -> None:
    coordinate_pattern = re.compile(
        r"\b(latitude|longitude|lat|lon)\b\s*[:=]\s*"
        r"(-?\d+(?:\.\d+)?)",
        re.IGNORECASE,
    )

    for line in lines:
        for match in coordinate_pattern.finditer(line):
            label = match.group(1).lower()
            value = float(match.group(2))

            is_latitude = label in ("latitude", "lat")
            limit = 90 if is_latitude else 180

            if not -limit <= value <= limit:
                continue

            category = "latitude" if is_latitude else "longitude"

            _add_fact(
                facts=facts,
                category=category,
                value=match.group(2),
                source=line,
                normalized_value=match.group(2),
                normalized_unit="decimal_degrees",
                confidence=0.98,
            )


def _extract_named_entities(
    lines: list[str],
    facts: list[GeologicalFact],
) -> None:
    mineral_pattern = re.compile(
        r"\b(" + "|".join(map(re.escape, MINERALS)) + r")\b",
        re.IGNORECASE,
    )

    rock_pattern = re.compile(
        r"\b(" + "|".join(map(re.escape, ROCK_TYPES)) + r")\b",
        re.IGNORECASE,
    )

    for line in lines:
        explicit_mineral = re.match(
            r"\s*mineral(?: name)?\s*[:=]\s*(.+?)\s*$",
            line,
            re.IGNORECASE,
        )
        explicit_rock = re.match(
            r"\s*(?:rock type|lithology)\s*[:=]\s*(.+?)\s*$",
            line,
            re.IGNORECASE,
        )

        if explicit_mineral:
            _add_fact(
                facts, "mineral",
                explicit_mineral.group(1).strip().rstrip("."),
                line, confidence=0.98,
            )
        elif not explicit_rock:
            mineral_matches = mineral_pattern.findall(line)
            for mineral in dict.fromkeys(m.lower() for m in mineral_matches):
                _add_fact(
                    facts, "mineral", mineral, line, confidence=0.95
                )

        if explicit_rock:
            _add_fact(
                facts, "rock_type",
                explicit_rock.group(1).strip().rstrip("."),
                line, confidence=0.98,
            )
        elif not explicit_mineral:
            rock_matches = rock_pattern.findall(line)
            for rock in dict.fromkeys(r.lower() for r in rock_matches):
                _add_fact(
                    facts, "rock_type", rock, line, confidence=0.95
                )

        formation_matches = re.findall(
            r"\b([A-Z][A-Za-z-]*(?:\s+[A-Z][A-Za-z-]*){0,3}"
            r"\s+Formation)\b",
            line,
        )

        for formation in dict.fromkeys(formation_matches):
            _add_fact(
                facts, "formation", formation, line, confidence=0.90
            )

        boreholes = re.findall(
            r"\b(?:BH|Borehole)\s*[-:]?\s*"
            r"[A-Z]{1,5}[-_]?\d{1,6}\b",
            line,
            re.IGNORECASE,
        )

        for borehole in dict.fromkeys(boreholes):
            _add_fact(
                facts, "borehole_id",
                re.sub(r"\s+", "", borehole.upper()),
                line, confidence=0.98,
            )

        location_match = re.search(
            r"\bLocation\s*[:=]\s*([^\n.;]+)",
            line,
            re.IGNORECASE,
        )

        if location_match:
            _add_fact(
                facts, "location",
                location_match.group(1).strip(),
                line, confidence=0.95,
            )

        for process in GEOLOGICAL_PROCESSES:
            if re.search(rf"\b{re.escape(process)}\b", line, re.I):
                _add_fact(
                    facts, "geological_process",
                    process, line, confidence=0.85,
                )

        for structure in GEOLOGICAL_STRUCTURES:
            if re.search(rf"\b{re.escape(structure)}\b", line, re.I):
                _add_fact(
                    facts, "geological_structure",
                    structure, line, confidence=0.85,
                )

def extract_advanced_geological_facts(
    text: str,
    page_number: int | None = None,
) -> list[dict[str, Any]]:
    """Extract geological facts with evidence and normalized units.

    Confidence values are heuristic indicators, not calibrated
    probabilities or scientific certainty.
    """
    _validate_input(text)

    if page_number is not None:
        if isinstance(page_number, bool) or not isinstance(page_number, int):
            raise ValueError("Page number must be an integer.")
        if page_number < 1:
            raise ValueError("Page number must be at least 1.")

    normalized_text = text.replace("\r\n", "\n").replace("\r", "\n")

    lines = [
        line.strip()
        for line in normalized_text.splitlines()
        if line.strip()
    ]

    facts: list[GeologicalFact] = []

    _extract_measurements(lines, facts)
    _extract_coordinates(lines, facts)
    _extract_named_entities(lines, facts)

    return [
        {**fact.to_dict(), "page_number": page_number}
        for fact in facts
    ]


def summarize_extracted_facts(
    facts: list[dict[str, Any]],
) -> dict[str, Any]:
    """Return counts grouped by fact category."""
    category_counts: dict[str, int] = {}

    for fact in facts:
        category = str(fact.get("category", "unknown"))
        category_counts[category] = category_counts.get(category, 0) + 1

    return {
        "total_facts": len(facts),
        "category_counts": category_counts,
        "pending_review": sum(
            1 for fact in facts
            if fact.get("status") == "pending_review"
        ),
    }
