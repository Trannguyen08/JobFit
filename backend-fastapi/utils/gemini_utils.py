import re
import json
from functools import lru_cache
from config import get_settings

settings = get_settings()

_cached_working_model = None
_model_checked = False


def select_working_gemini_model():
    """
    Return the name of a working Gemini model.
    Caches the result after first probe to avoid slow repeated network calls.
    """
    global _cached_working_model, _model_checked
    if _model_checked:
        return _cached_working_model

    if not settings.gemini_api_key or len(settings.gemini_api_key) < 10:
        print("[Gemini Probe] Invalid or empty GEMINI_API_KEY")
        _model_checked = True
        _cached_working_model = None
        return None

    try:
        import google.generativeai as genai
        genai.configure(api_key=settings.gemini_api_key)

        # Standard models to try first (avoiding slow list_models call if possible)
        priority_models = [
            "gemini-1.5-flash",
            "gemini-1.5-pro",
            "gemini-2.0-flash-exp",
            "gemini-1.0-pro",
        ]

        for name in priority_models:
            try:
                model = genai.GenerativeModel(name)
                model.generate_content("Ping", generation_config={"max_output_tokens": 1, "temperature": 0})
                print(f"[Gemini Probe] Successfully verified model: {name}")
                _cached_working_model = name
                _model_checked = True
                return name
            except Exception as e:
                print(f"[Gemini Probe] Probe failed for {name}: {e}")

        # Fallback to listing models if priority list failed
        models = list(genai.list_models())
        for m in models:
            if hasattr(m, "supported_generation_methods") and "generateContent" in m.supported_generation_methods:
                name = getattr(m, "name", None) or getattr(m, "display_name", None)
                if not name or name in priority_models:
                    continue
                try:
                    model = genai.GenerativeModel(name)
                    model.generate_content("Ping", generation_config={"max_output_tokens": 1, "temperature": 0})
                    print(f"[Gemini Probe] Successfully verified listed model: {name}")
                    _cached_working_model = name
                    _model_checked = True
                    return name
                except Exception:
                    continue

        print("[Gemini Probe] No usable Gemini model found")
    except Exception as e:
        print(f"[Gemini Probe] Error in select_working_gemini_model: {e}")

    _cached_working_model = None
    _model_checked = True
    return None


def parse_json_from_llm(response_text: str) -> dict:
    """
    Safely clean and parse JSON from LLM output, removing markdown code fences.
    """
    text = response_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    # Extract JSON object substring if extra text surrounds it
    match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
    if match:
        text = match.group(1)
    return json.loads(text.strip())
