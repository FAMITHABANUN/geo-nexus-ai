
from ai_engine.entity_recognition import recognize_entities
from ai_engine.geological_nlp import identify_geological_keywords


def extract_geological_relationships(text: str) -> list:
    """
    Extract relationships between geological entities.

    Uses rule-based relationship extraction.
    """

    entities = recognize_entities(text)
    keywords = identify_geological_keywords(text)

    relationships = []

    def add_relationship(subject, relation, object_value):

        if not subject or not object_value:
            return

        relationship = {
            "subject": subject,
            "relation": relation,
            "object": object_value
        }

        if relationship not in relationships:
            relationships.append(relationship)

    boreholes = entities["borehole_ids"]
    locations = entities["locations"]
    depths = entities["depths"]
    formations = entities["formations"]

    minerals = keywords["minerals"]
    rock_types = keywords["rock_types"]

    # Connect boreholes with their locations
    for borehole in boreholes:

        for location in locations:

            add_relationship(
                borehole,
                "located_in",
                location
            )

    # Connect boreholes with identified minerals
    for borehole in boreholes:

        for mineral in minerals:

            add_relationship(
                borehole,
                "contains_mineral",
                mineral
            )

    # Connect boreholes with depth measurements
    for borehole in boreholes:

        for depth in depths:

            add_relationship(
                borehole,
                "has_depth",
                depth
            )

    # Connect boreholes with geological formations
    for borehole in boreholes:

        for formation in formations:

            add_relationship(
                borehole,
                "associated_with_formation",
                formation
            )

    # Connect minerals with rock types
    for mineral in minerals:

        for rock_type in rock_types:

            add_relationship(
                mineral,
                "associated_with_rock_type",
                rock_type
            )

    # Connect boreholes with rock types
    for borehole in boreholes:

        for rock_type in rock_types:

            add_relationship(
                borehole,
                "associated_with_rock_type",
                rock_type
            )

    return relationships


def build_geological_graph_data(text: str) -> dict:
    """
    Build structured node and relationship data
    for future knowledge graph integration.
    """

    entities = recognize_entities(text)

    relationships = extract_geological_relationships(text)

    nodes = []

    def add_node(node_id, node_type):

        if not any(node["id"] == node_id for node in nodes):

            nodes.append({
                "id": node_id,
                "type": node_type
            })

    for borehole in entities["borehole_ids"]:
        add_node(borehole, "Borehole")

    for location in entities["locations"]:
        add_node(location, "Location")

    for depth in entities["depths"]:
        add_node(depth, "Depth")

    for formation in entities["formations"]:
        add_node(formation, "Formation")

    keywords = identify_geological_keywords(text)

    for mineral in keywords["minerals"]:
        add_node(mineral, "Mineral")

    for rock_type in keywords["rock_types"]:
        add_node(rock_type, "Rock Type")

    return {
        "nodes": nodes,
        "relationships": relationships,
        "total_nodes": len(nodes),
        "total_relationships": len(relationships)
    }
