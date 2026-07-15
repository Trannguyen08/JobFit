import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import asyncio


def run_async(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


class TestCvParser:
    def test_extract_text_empty_pdf(self):
        """Extracting from empty bytes should not crash."""
        from parsers.cv_parser import extract_text_from_pdf
        result = run_async(extract_text_from_pdf(b""))
        assert isinstance(result, str)

    def test_mock_cv_profile(self):
        """Mock CV profile should have required fields."""
        from parsers.cv_parser import _mock_cv_profile
        profile = _mock_cv_profile("test text")
        assert "full_name" in profile
        assert "skills" in profile
        assert isinstance(profile["skills"], list)
        assert "_mock" in profile


class TestJdParser:
    def test_mock_jd_from_raw(self):
        """Mock JD should conform to schema."""
        from parsers.jd_parser import _mock_jd_from_raw
        from crawlers.base import RawJob

        raw = RawJob(
            source_platform="TopCV",
            source_url="https://topcv.vn/jobs/1",
            title="Software Engineer",
            company="ACME Corp",
            raw_text="Python, FastAPI, PostgreSQL required",
        )
        jd = _mock_jd_from_raw(raw)
        assert jd["source_platform"] == "TopCV"
        assert jd["company_name"] == "ACME Corp"
        assert "job_requirements" in jd
        assert isinstance(jd["job_requirements"], list)


class TestEmbedding:
    def test_similarity_returns_float(self):
        """compute_cv_jd_similarity should return a float in [0, 1]."""
        from matchers.embedding import compute_cv_jd_similarity
        cv = {"skills": ["Python", "React"], "summary": "Developer", "work_experience": []}
        jd = {
            "job_requirements": ["Python", "Django"],
            "candidate_requirements": ["2 years experience"],
            "job_title": "Backend Developer",
            "tech_stack": ["Python", "PostgreSQL"],
        }
        score = compute_cv_jd_similarity(cv, jd)
        assert 0.0 <= score <= 1.0

    def test_similarity_empty_inputs(self):
        """Empty CV and JD should not crash."""
        from matchers.embedding import compute_cv_jd_similarity
        score = compute_cv_jd_similarity({}, {})
        assert 0.0 <= score <= 1.0


class TestCrawlerBase:
    def test_level_mapping(self):
        """All level strings should map to search terms."""
        from crawlers.base import BaseCrawler

        class DummyCrawler(BaseCrawler):
            PLATFORM = "dummy"
            async def fetch_jobs(self, keyword, level):
                return []

        crawler = DummyCrawler()
        for level in ["intern", "fresher", "junior", "middle", "senior", "tech_lead"]:
            result = crawler._level_to_query(level)
            assert isinstance(result, str)
            assert len(result) > 0

    def test_disabled_adapters(self):
        """LinkedIn, Facebook, Zalo, Telegram should be disabled."""
        from crawlers.linkedin import LinkedInCrawler
        from crawlers.facebook import FacebookCrawler
        from crawlers.zalo import ZaloCrawler
        from crawlers.telegram import TelegramCrawler

        assert not LinkedInCrawler.ENABLED
        assert not FacebookCrawler.ENABLED
        assert not ZaloCrawler.ENABLED
        assert not TelegramCrawler.ENABLED

    def test_enabled_adapters(self):
        """Core adapters should be enabled."""
        from crawlers.topcv import TopCVCrawler
        from crawlers.itviec import ITviecCrawler
        from crawlers.careerviet import CareerVietCrawler
        from crawlers.vietnamworks import VietnamWorksCrawler

        assert TopCVCrawler.ENABLED
        assert ITviecCrawler.ENABLED
        assert CareerVietCrawler.ENABLED
        assert VietnamWorksCrawler.ENABLED


class TestMockScorer:
    def test_mock_score_is_valid(self):
        """Mock scorer should return valid score."""
        from matchers.llm_scorer import _mock_score_and_feedback
        cv = {"skills": ["Python", "React", "PostgreSQL"], "work_experience": []}
        jd = {
            "job_title": "Backend Dev",
            "job_requirements": ["Python", "Django", "PostgreSQL"],
            "tech_stack": ["Python"],
            "candidate_requirements": [],
            "company_name": "Test Corp",
        }
        result = _mock_score_and_feedback(cv, jd, 0.7)
        assert 0 <= result["match_score"] <= 100
        assert "cv_feedback" in result
        assert "missing_skills" in result
