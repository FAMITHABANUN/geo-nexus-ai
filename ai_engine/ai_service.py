
from ai_engine.geological_nlp import analyze_geological_text
from ai_engine.entity_recognition import recognize_entities
from ai_engine.relationship_extractor import build_geological_graph_data
from ai_engine.document_summarizer import summarize_geological_document
from ai_engine.insight_generator import generate_geological_insights


def analyze_geological_document_with_ai(text: str) -> dict:
    """
    Run all GEO NEXUS AI analysis modules
    on the supplied geological document text.
    """

    if not isinstance(text, str) or not text.strip():
        return {
            "success": False,
            "message": "No geological document text provided."
        }

    nlp_result = analyze_geological_text(text)

    entities = recognize_entities(text)

    graph_data = build_geological_graph_data(text)

    summary = summarize_geological_document(
        text,
        max_sentences=5
    )

    insights = generate_geological_insights(text)

    return {
        "success": True,
        "message": "GEO NEXUS AI analysis completed successfully.",
        "nlp_analysis": nlp_result,
        "entities": entities,
        "knowledge_graph": graph_data,
        "summary": summary,
        "insights": insights
    }
