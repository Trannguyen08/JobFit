"""
LLM-based deep scorer and CV feedback generator.
Uses Claude to:
1. Compute a detailed match score (0-100) between CV and JD
2. Generate specific CV improvement suggestions for this JD
Falls back to score calculation from embedding if no API key.
"""
import json
from config import get_settings

settings = get_settings()

SCORING_PROMPT = """Bạn là chuyên gia tuyển dụng và phân tích CV. Hãy so sánh CV và JD sau, trả về JSON (không thêm text ngoài JSON):

{
  "match_score": number (0-100),
  "score_breakdown": {
    "skills_match": number (0-100, % kỹ năng kỹ thuật khớp),
    "experience_match": number (0-100, % kinh nghiệm phù hợp),
    "education_match": number (0-100, % học vấn phù hợp),
    "level_match": number (0-100, % level phù hợp)
  },
  "matching_skills": ["string — kỹ năng CV có và JD yêu cầu"],
  "missing_skills": ["string — kỹ năng JD yêu cầu nhưng CV thiếu"],
  "strengths": ["string — điểm mạnh của ứng viên với JD này"],
  "cv_feedback": "string — hướng dẫn cụ thể để cải thiện CV cho JD này, bao gồm: kỹ năng nên thêm/highlight, cách diễn đạt lại kinh nghiệm, từ khóa ATS quan trọng cần có. Viết bằng tiếng Việt, chi tiết và thực tế.",
  "application_advice": "string — lời khuyên cụ thể về cách apply vị trí này"
}

CV:
{cv_json}

JD:
{jd_json}
"""


async def score_and_feedback(
    cv_profile: dict,
    jd_parsed: dict,
    embedding_score: float,
) -> dict:
    """
    Deep scoring and feedback generation using Gemini or Claude.
    Falls back to embedding score if no API key.
    """
    prompt = SCORING_PROMPT.format(
        cv_json=json.dumps(cv_profile, ensure_ascii=False, indent=2)[:3000],
        jd_json=json.dumps(jd_parsed, ensure_ascii=False, indent=2)[:3000],
    )

    # ─── Option 1: Google Gemini (Free tier) ─────────────────────────
    if settings.gemini_api_key:
        print("[LLM Scorer] Using Gemini API for matching & feedback...")
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.gemini_api_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(
                prompt,
                generation_config={"response_mime_type": "application/json"}
            )
            response_text = response.text.strip()
            result = json.loads(response_text)
            result["embedding_score"] = round(embedding_score * 100, 1)
            return result
        except Exception as e:
            print(f"[LLM Scorer] Gemini API error: {e} — trying Claude or fallback")

    # ─── Option 2: Anthropic Claude (Paid) ───────────────────────────
    if settings.anthropic_api_key:
        print("[LLM Scorer] Using Claude API for matching & feedback...")
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
            message = client.messages.create(
                model="claude-sonnet-4-5",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}],
            )
            response_text = message.content[0].text.strip()

            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()

            result = json.loads(response_text)
            result["embedding_score"] = round(embedding_score * 100, 1)
            return result
        except Exception as e:
            print(f"[LLM Scorer] Claude error: {e} — using mock")

    print("[LLM Scorer] No API keys configured or errors occurred — using mock fallback")
    return _mock_score_and_feedback(cv_profile, jd_parsed, embedding_score)


def compute_final_score(embedding_score: float, llm_score: float) -> float:
    """
    Blend embedding similarity and LLM score.
    Weights: 30% embedding (fast filter) + 70% LLM (deep analysis).
    """
    return round(0.3 * (embedding_score * 100) + 0.7 * llm_score, 1)


def _mock_score_and_feedback(cv_profile: dict, jd_parsed: dict, embedding_score: float) -> dict:
    """Generate mock score/feedback based on simple skill overlap."""
    cv_skills = set(s.lower() for s in cv_profile.get("skills", []))
    jd_skills = set(s.lower() for s in jd_parsed.get("job_requirements", []))
    jd_tech = set(s.lower() for s in jd_parsed.get("tech_stack", []))
    all_jd_skills = jd_skills | jd_tech

    matching = list(cv_skills & all_jd_skills)
    missing = list(all_jd_skills - cv_skills)

    overlap_ratio = len(matching) / max(len(all_jd_skills), 1)
    base_score = min(90, max(20, int(overlap_ratio * 100)))
    embedding_bonus = embedding_score * 20

    score = min(100, base_score + embedding_bonus)

    return {
        "match_score": round(score, 1),
        "embedding_score": round(embedding_score * 100, 1),
        "score_breakdown": {
            "skills_match": base_score,
            "experience_match": 60,
            "education_match": 70,
            "level_match": 75,
        },
        "matching_skills": matching[:8],
        "missing_skills": missing[:6],
        "strengths": [
            f"Có kinh nghiệm với {', '.join(matching[:3]) if matching else 'các công nghệ liên quan'}",
            "Đã từng làm việc tại môi trường chuyên nghiệp",
        ],
        "cv_feedback": (
            f"**Kỹ năng cần bổ sung:** {', '.join(missing[:5]) if missing else 'CV khá phù hợp với JD này'}. "
            f"**Từ khóa ATS nên thêm:** {', '.join(list(all_jd_skills)[:5])}. "
            f"**Lời khuyên:** Highlight những dự án liên quan đến {jd_parsed.get('job_title', 'vị trí này')} "
            f"và thêm metric cụ thể vào phần kinh nghiệm (ví dụ: tăng performance X%, giảm bug Y%)."
        ),
        "application_advice": (
            f"Hãy nhấn mạnh kinh nghiệm với {', '.join(matching[:3]) if matching else 'các công nghệ tương tự'} "
            f"trong cover letter. Tìm hiểu về {jd_parsed.get('company_name', 'công ty')} trước khi phỏng vấn."
        ),
        "_mock": True,
    }
