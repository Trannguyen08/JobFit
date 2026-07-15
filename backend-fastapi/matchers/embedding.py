"""
Embedding-based similarity scorer.
Uses sentence-transformers (multilingual model, runs locally, no API cost).
Model: paraphrase-multilingual-MiniLM-L12-v2
  — supports Vietnamese + English, fast inference, ~120MB download.
"""
from functools import lru_cache
from typing import Optional
import numpy as np


@lru_cache(maxsize=1)
def get_embedding_model():
    """Load and cache the sentence-transformers model (loaded once at startup)."""
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
        print("[Embedding] Model loaded: paraphrase-multilingual-MiniLM-L12-v2")
        return model
    except Exception as e:
        print(f"[Embedding] Failed to load model: {e}. Similarity will return 0.5")
        return None


def embed_text(text: str) -> Optional[np.ndarray]:
    """Get embedding vector for a text string."""
    model = get_embedding_model()
    if model is None:
        return None
    try:
        return model.encode(text, normalize_embeddings=True)
    except Exception as e:
        print(f"[Embedding] Encode error: {e}")
        return None


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """Compute cosine similarity between two normalized vectors."""
    return float(np.dot(vec_a, vec_b))


def compute_cv_jd_similarity(cv_profile: dict, jd_parsed: dict) -> float:
    """
    Compute semantic similarity between CV and JD using embeddings.
    Returns a score from 0.0 to 1.0.
    """
    # Build CV text representation
    cv_skills = " ".join(cv_profile.get("skills", []))
    cv_summary = cv_profile.get("summary", "")
    cv_experience = " ".join(
        f"{e.get('position', '')} {e.get('description', '')}"
        for e in cv_profile.get("work_experience", [])
    )
    cv_text = f"{cv_summary} {cv_skills} {cv_experience}".strip()

    # Build JD text representation
    jd_title = jd_parsed.get("job_title", "")
    jd_requirements = " ".join(jd_parsed.get("job_requirements", []))
    jd_candidate_req = " ".join(jd_parsed.get("candidate_requirements", []))
    jd_tech = " ".join(jd_parsed.get("tech_stack", []))
    jd_text = f"{jd_title} {jd_requirements} {jd_candidate_req} {jd_tech}".strip()

    if not cv_text or not jd_text:
        return 0.5  # Default similarity when data is missing

    cv_vec = embed_text(cv_text)
    jd_vec = embed_text(jd_text)

    if cv_vec is None or jd_vec is None:
        return 0.5  # Fallback when model unavailable

    similarity = cosine_similarity(cv_vec, jd_vec)
    # Convert from [-1, 1] to [0, 1]
    return max(0.0, min(1.0, (similarity + 1) / 2))
