"""
JD Parser — normalizes raw job text into standard JSON schema via Claude API.
Falls back to mock response if ANTHROPIC_API_KEY is not set.
"""
import json
from config import get_settings
from crawlers.base import RawJob

settings = get_settings()

JD_PARSE_PROMPT = """Bạn là chuyên gia phân tích tin tuyển dụng. Hãy trích xuất thông tin từ tin tuyển dụng sau và trả về JSON theo schema này (không thêm text ngoài JSON):

{
  "source_platform": "string — tên platform (TopCV/ITviec/CareerViet/VietnamWorks/...)",
  "source_url": "string",
  "company_name": "string",
  "company_industry": "string — ngành nghề của công ty",
  "job_title": "string — tiêu đề công việc",
  "level": "intern | fresher | junior | middle | senior | tech_lead",
  "candidate_requirements": ["string — yêu cầu về ứng viên (học vấn, kinh nghiệm, kỹ năng mềm)"],
  "job_requirements": ["string — yêu cầu kỹ thuật cụ thể (ngôn ngữ, framework, tools)"],
  "salary_range": "string | null — mức lương (ghi rõ 'Thỏa thuận' nếu không cố định)",
  "applicants_count": null,
  "posted_at": "string | null — ngày đăng (định dạng YYYY-MM-DD nếu biết)",
  "location": "string | null",
  "benefits": ["string — phúc lợi"],
  "tech_stack": ["string — công nghệ chính được nhắc đến"]
}

Tin tuyển dụng:
Source Platform: {platform}
Source URL: {url}
Title: {title}
Company: {company}

Content:
{content}
"""


async def parse_jd(raw_job: RawJob) -> dict:
    """Parse a RawJob into structured JD JSON via Gemini or Claude."""
    prompt = JD_PARSE_PROMPT.format(
        platform=raw_job.source_platform,
        url=raw_job.source_url,
        title=raw_job.title,
        company=raw_job.company,
        content=raw_job.raw_text[:6000],
    )

    # ─── Option 1: Google Gemini (Free tier) ─────────────────────────
    if settings.gemini_api_key:
        print("[JD Parser] Using Gemini API for parsing...")
        try:
            import google.generativeai as genai
            genai.configure(api_key=settings.gemini_api_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            response = model.generate_content(
                prompt,
                generation_config={"response_mime_type": "application/json"}
            )
            response_text = response.text.strip()
            return json.loads(response_text)
        except Exception as e:
            print(f"[JD Parser] Gemini API error: {e} — trying Claude or fallback")

    # ─── Option 2: Anthropic Claude (Paid) ───────────────────────────
    if settings.anthropic_api_key:
        print("[JD Parser] Using Claude API for parsing...")
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
            message = client.messages.create(
                model="claude-sonnet-4-5",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}],
            )
            response_text = message.content[0].text.strip()

            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()

            return json.loads(response_text)
        except Exception as e:
            print(f"[JD Parser] Claude error: {e} — falling back to mock")

    print("[JD Parser] No API keys configured or errors occurred — using mock response")
    return _mock_jd_from_raw(raw_job)


def _mock_jd_from_raw(raw_job: RawJob) -> dict:
    """Generate a mock parsed JD from raw data."""
    return {
        "source_platform": raw_job.source_platform,
        "source_url": raw_job.source_url,
        "company_name": raw_job.company,
        "company_industry": "Công nghệ thông tin",
        "job_title": raw_job.title,
        "level": "junior",
        "candidate_requirements": [
            "Có ít nhất 1-2 năm kinh nghiệm liên quan",
            "Tốt nghiệp Đại học chuyên ngành CNTT hoặc liên quan",
            "Có khả năng làm việc nhóm tốt",
        ],
        "job_requirements": [
            "Python / JavaScript",
            "React hoặc Vue.js",
            "RESTful API",
            "Git",
        ],
        "salary_range": raw_job.salary or "Thỏa thuận",
        "applicants_count": None,
        "posted_at": raw_job.posted_at,
        "location": raw_job.location,
        "benefits": ["BHXH đầy đủ", "Review lương 2 lần/năm", "Thưởng KPI"],
        "tech_stack": ["Python", "JavaScript", "React"],
        "_mock": True,
    }
