
import re


def normalize_geological_text(text: str) -> str:
    """
    Clean geological document text for further processing.
    """

    if not isinstance(text, str):
        return ""

    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove unnecessary spaces
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def split_into_sentences(text: str) -> list:
    """
    Divide geological document text into sentences.
    """

    text = normalize_geological_text(text)

    if not text:
        return []

    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)

    return [
        sentence.strip()
        for sentence in sentences
        if sentence.strip()
    ]


def identify_geological_keywords(text: str) -> dict:
    """
    Identify geological terms using a predefined vocabulary.
    This is a rule-based NLP component, not a trained AI model.
    """

    text = normalize_geological_text(text).lower()

    vocabulary = {
        "minerals": [
            "limestone",
            "granite",
            "quartz",
            "feldspar",
            "mica",
            "bauxite",
            "iron ore",
            "coal",
            "copper",
            "gypsum"
        ],
        "rock_types": [
            "sedimentary rock",
            "igneous rock",
            "metamorphic rock",
            "volcanic rock"
        ],
        "geological_processes": [
            "weathering",
            "erosion",
            "sedimentation",
            "metamorphism",
            "volcanism",
            "mineralization"
        ],
        "geological_structures": [
            "fault",
            "fold",
            "fracture",
            "bedding",
            "stratification",
            "vein"
        ]
    }

    identified_terms = {}

    for category, keywords in vocabulary.items():

        identified_terms[category] = [
            keyword
            for keyword in keywords
            if re.search(
                rf"\b{re.escape(keyword)}\b",
                text
            )
        ]

    return identified_terms


def analyze_geological_text(text: str) -> dict:
    """
    Process geological text and return structured NLP results.
    """

    cleaned_text = normalize_geological_text(text)

    sentences = split_into_sentences(cleaned_text)

    keywords = identify_geological_keywords(cleaned_text)

    return {
        "cleaned_text": cleaned_text,
        "sentence_count": len(sentences),
        "sentences": sentences,
        "identified_keywords": keywords
    }
