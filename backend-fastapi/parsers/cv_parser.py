"""
CV Parser — extracts text from PDF and structures it via Claude API.
Falls back to mock response if ANTHROPIC_API_KEY is not set.
"""
import io
import json
from typing import Optional

import pdfplumber

from config import get_settings

settings = get_settings()

CV_PARSE_PROMPT = """Bạn là chuyên gia phân tích CV. Hãy trích xuất thông tin từ CV sau và trả về JSON theo schema này (không thêm text ngoài JSON):

{
  "full_name": "string",
  "email": "string | null",
  "phone": "string | null",
  "location": "string | null",
  "summary": "string — tóm tắt ngắn về ứng viên",
  "skills": ["string — kỹ năng kỹ thuật và mềm"],
  "experience_years": "number — ước tính tổng số năm kinh nghiệm",
  "work_experience": [
    {
      "company": "string",
      "position": "string",
      "duration": "string",
      "description": "string — mô tả công việc và thành tích"
    }
  ],
  "education": [
    {
      "school": "string",
      "degree": "string",
      "major": "string",
      "year": "string"
    }
  ],
  "projects": [
    {
      "name": "string",
      "description": "string",
      "technologies": ["string"]
    }
  ],
  "certifications": ["string"],
  "languages": ["string"],
  "level_estimate": "intern | fresher | junior | middle | senior | tech_lead"
}

CV text:
"""


async def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract raw text from PDF bytes using pdfplumber."""
    text_parts = []
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
    except Exception as e:
        print(f"[CV Parser] pdfplumber failed: {e}, trying fallback")
        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(io.BytesIO(pdf_bytes))
            for page in reader.pages:
                text_parts.append(page.extract_text() or "")
        except Exception as e2:
            print(f"[CV Parser] PyPDF2 also failed: {e2}")
            return ""

    return "\n".join(text_parts)


async def parse_cv_with_llm(raw_text: str) -> dict:
    """Send CV text to Gemini or Claude and get structured JSON back."""
    # ─── Option 1: Google Gemini (Free tier) ─────────────────────────
    if settings.gemini_api_key:
        print("[CV Parser] Using Gemini API for parsing...")
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.gemini_api_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            
            # Request JSON structured output from Gemini
            response = model.generate_content(
                CV_PARSE_PROMPT + raw_text[:8000],
                generation_config={"response_mime_type": "application/json"}
            )
            response_text = response.text.strip()
            return json.loads(response_text)
        except Exception as e:
            print(f"[CV Parser] Gemini API error: {e} — trying Claude or fallback")

    # ─── Option 2: Anthropic Claude (Paid) ───────────────────────────
    if settings.anthropic_api_key:
        print("[CV Parser] Using Claude API for parsing...")
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
            message = client.messages.create(
                model="claude-sonnet-4-5",
                max_tokens=2048,
                messages=[
                    {
                        "role": "user",
                        "content": CV_PARSE_PROMPT + raw_text[:8000],
                    }
                ],
            )
            response_text = message.content[0].text.strip()

            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()

            return json.loads(response_text)
        except Exception as e:
            print(f"[CV Parser] Claude API error: {e} — falling back to mock")

    print("[CV Parser] No API keys configured or errors occurred — using mock response")
    return _mock_cv_profile(raw_text)


async def parse_cv_from_bytes(pdf_bytes: bytes, filename: str = "") -> dict:
    """Full pipeline: PDF bytes → text extraction → Claude structuring."""
    raw_text = await extract_text_from_pdf(pdf_bytes)

    if not raw_text.strip():
        return {
            "error": "Could not extract text from PDF",
            "raw_text": "",
            "parsed": _mock_cv_profile(""),
        }

    parsed = await parse_cv_with_llm(raw_text)
    return {
        "raw_text": raw_text,
        "parsed": parsed,
        "filename": filename,
    }


def _mock_cv_profile(raw_text: str) -> dict:
    """Mock CV profile for demo/testing without API key."""
    return {
        "full_name": "Nguyễn Văn A",
        "email": "nguyenvana@example.com",
        "phone": "0901234567",
        "location": "Hồ Chí Minh",
        "summary": "Software engineer với 3 năm kinh nghiệm phát triển web, chuyên về React và Python.",
        "skills": ["Python", "JavaScript", "React", "Node.js", "PostgreSQL", "Docker", "Git"],
        "experience_years": 3,
        "work_experience": [
            {
                "company": "Tech Company ABC",
                "position": "Software Engineer",
                "duration": "2022 - nay",
                "description": "Phát triển REST API với FastAPI, xây dựng UI với React.",
            }
        ],
        "education": [
            {
                "school": "Đại học Bách Khoa TP.HCM",
                "degree": "Cử nhân",
                "major": "Công nghệ thông tin",
                "year": "2022",
            }
        ],
        "projects": [],
        "certifications": [],
        "languages": ["Tiếng Việt", "Tiếng Anh (B2)"],
        "level_estimate": "junior",
        "_mock": True,
        "_note": "This is mock data. Set ANTHROPIC_API_KEY in .env for real parsing.",
    }
