
from ai_engine.geological_nlp import (
    identify_geological_keywords
)
from ai_engine.entity_recognition import recognize_entities


def generate_geological_insights(text: str) -> dict:
    """
    Generate rule-based geological observations
    using identified keywords and entities.
    """

    keywords = identify_geological_keywords(text)
    entities = recognize_entities(text)

    insights = []

    minerals = keywords["minerals"]
    rock_types = keywords["rock_types"]
    processes = keywords["geological_processes"]
    structures = keywords["geological_structures"]

    if minerals:
        insights.append(
            "Mineral identification: "
            + ", ".join(minerals)
            + " detected in the document."
        )

    if rock_types:
        insights.append(
            "Rock classification: "
            + ", ".join(rock_types)
            + " mentioned in the document."
        )

    if processes:
        insights.append(
            "Geological processes: "
            + ", ".join(processes)
            + " identified in the document."
        )

    if structures:
        insights.append(
            "Geological structures: "
            + ", ".join(structures)
            + " mentioned in the document."
        )

    if entities["borehole_ids"]:
        insights.append(
            f"{len(entities['borehole_ids'])} borehole "
            "identifier(s) detected."
        )

    if entities["depths"]:
        insights.append(
            "Depth measurements found: "
            + ", ".join(entities["depths"])
            + "."
        )

    if entities["locations"]:
        insights.append(
            "Survey location identified: "
            + ", ".join(entities["locations"])
            + "."
        )

    if entities["formations"]:
        insights.append(
            "Geological formation identified: "
            + ", ".join(entities["formations"])
            + "."
        )

    if not insights:
        insights.append(
            "No predefined geological indicators "
            "were identified in the document."
        )

    return {
        "insights": insights,
        "total_insights": len(insights),
        "message": "Geological insights generated successfully."
    }
