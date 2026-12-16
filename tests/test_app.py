import os, unittest
from unittest.mock import patch, MagicMock
import fitz
from fastapi.testclient import TestClient
from app import app, parse_pdf, score_result, Analysis, Requirement, endpoint, ai_analysis, DEMO_JD, DEMO_RESUME, calls

class CareerFitTests(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
        calls.clear()
    def pdf(self):
        d=fitz.open();p=d.new_page();p.insert_text((72,72),"Built a Python campus project. Managed project schedules.");b=d.tobytes();d.close();return b
    def test_home_health(self):
        self.assertEqual(self.client.get("/").status_code,200)
        self.assertEqual(self.client.get("/health").json()["status"],"ok")
        self.assertEqual(self.client.get("/static/app.js").status_code,200)
    def test_demo_bilingual(self):
        z=self.client.get("/api/demo").json();e=self.client.get("/api/demo?lang=en").json()
        self.assertEqual(z["score"],90);self.assertEqual(e["score"],90)
        self.assertNotEqual(z["summary"],e["summary"]);self.assertEqual(len(z["questions"]),5)
    def test_pdf(self):
        self.assertIn("Python",parse_pdf(self.pdf()))
        with self.assertRaises(Exception): parse_pdf(b"not pdf")
        d=fitz.open();d.new_page();b=d.tobytes();d.close()
        with self.assertRaises(Exception): parse_pdf(b)
    def test_url(self):
        self.assertIn("boards-api.greenhouse.io",endpoint("https://job-boards.greenhouse.io/example/jobs/123")[0])
        for url in ["http://localhost","https://127.0.0.1","https://jobs.lever.co@localhost/x","https://job-boards.greenhouse.io.evil.com/a/jobs/1","https://job-boards.greenhouse.io/a/../../x"]:
            self.assertEqual(self.client.post("/api/job",json={"url":url}).status_code,400)
    def test_search_urls_and_auth(self):
        from app import search_identity
        for url in ["https://www.104.com.tw/job/abc123?jobsource=foo","https://www.linkedin.com/jobs/view/product-intern-123456","https://www.cake.me/companies/demo/jobs/pm"]:
            self.assertIsNotNone(search_identity(url))
            with patch.dict(os.environ,{"OPENAI_API_KEY":"fake","CAREERFIT_ACCESS_CODE":"test"}),patch("app.search_job") as search:
                self.assertEqual(self.client.post("/api/job",json={"url":url,"code":"bad"}).status_code,403)
                search.assert_not_called()
        for url in ["https://www.104.com.tw.evil.com/job/test","https://www.104.com.tw@evil.com/job/test","https://www.linkedin.com/jobs/search","https://www.cake.me/companies/demo"]:
            self.assertIsNone(search_identity(url))
    def test_search_exact_source_and_quota(self):
        from app import search_job, search_identity
        url="https://www.104.com.tw/job/abc123?jobsource=tracking"
        target="https://www.104.com.tw/job/abc123"
        data={"job":"PM intern","company":"Example","jd":"Assist product planning and research; prepare product documentation and manage schedules."}
        import json
        response=MagicMock()
        payload={"status":"completed","output":[{"type":"web_search_call","action":{"sources":[{"url":target}]}},{"type":"message","content":[{"type":"output_text","text":json.dumps(data)}]}]}
        response.json.return_value=payload
        client=MagicMock();client.__enter__.return_value.post.return_value=response
        with patch.dict(os.environ,{"OPENAI_API_KEY":"fake","CAREERFIT_ACCESS_CODE":"test","HOURLY_LIMIT":"1"}),patch("app.httpx.Client",return_value=client):
            r=self.client.post("/api/job",json={"url":url,"code":"test"})
            self.assertEqual(r.status_code,200);self.assertEqual(r.json()["method"],"search")
            self.assertEqual(r.json()["source"],target)
            request=client.__enter__.return_value.post.call_args.kwargs["json"]
            self.assertEqual(request["max_tool_calls"],2)
            self.assertFalse(request["store"]);self.assertNotIn("tracking",request["input"])
            self.assertEqual(request["tools"][0]["filters"]["allowed_domains"],["104.com.tw"])
            self.assertEqual(self.client.post("/api/job",json={"url":url,"code":"test"}).status_code,429)
            calls.clear()
            payload["output"][0]["action"]["sources"]=[{"url":"https://www.104.com.tw/job/other"}]
            r=self.client.post("/api/job",json={"url":url,"code":"test"})
            self.assertEqual(r.status_code,502);self.assertEqual(r.json()["detail"],"job_not_found")
    def test_search_identity_linkedin(self):
        from app import search_identity
        self.assertEqual(search_identity("https://www.linkedin.com/jobs/view/intern-12345?trackingId=1"),search_identity("https://tw.linkedin.com/jobs/view/12345"))
    def test_search_result_url(self):
        from app import search_identity
        self.assertEqual(search_identity("https://www.linkedin.com/jobs/search-results/?currentJobId=4470262847&keywords=business"),("linkedin.com","4470262847"))
        self.assertIsNone(search_identity("https://www.linkedin.com/jobs/search-results/?currentJobId=1&currentJobId=2"))
        self.assertEqual(search_identity("https://www.104.com.tw/job/8liyi?jobsource=company_job"),("104.com.tw","8liyi"))
    def test_openai_error_classification(self):
        from app import openai_response
        from fastapi import HTTPException
        for status,code,expected in [(429,"insufficient_quota","api_quota"),(401,"invalid_api_key","api_auth"),(404,"model_not_found","api_model"),(400,"invalid_request_error","api_request"),(429,"rate_limit_exceeded","api_limit")]:
            r=MagicMock(status_code=status);r.json.return_value={"error":{"code":code}}
            with self.assertRaises(HTTPException) as e: openai_response(r,"test")
            self.assertEqual(e.exception.detail,expected)
    def test_missing_config(self):
        with patch.dict(os.environ,{"OPENAI_API_KEY":"","CAREERFIT_ACCESS_CODE":""}):
            r=self.client.post("/api/analyze",files={"file":("resume.pdf",self.pdf(),"application/pdf")},data={"job":"PM","jd":"Python","consent":"yes"})
            self.assertEqual(r.status_code,503)
    def test_live_mock(self):
        a=Analysis(summary="Test",requirements=[Requirement(category="technical",requirement="Python",jd_evidence="Python",resume_evidence="Built a Python campus project.",status="matched",required=True,explanation="Evidence")],recommendations=["Test"],questions=[])
        with patch.dict(os.environ,{"OPENAI_API_KEY":"fake","CAREERFIT_ACCESS_CODE":"test"}),patch("app.ai_analysis",return_value=a):
            r=self.client.post("/api/analyze",files={"file":("resume.pdf",self.pdf(),"application/pdf")},data={"job":"PM","jd":"Python","code":"test","consent":"yes"})
            self.assertEqual(r.status_code,200);self.assertEqual(r.json()["score"],100)
            r=self.client.post("/api/analyze",files={"file":("resume.pdf",self.pdf(),"application/pdf")},data={"job":"PM","jd":"Python","code":"bad","consent":"yes"})
            self.assertEqual(r.status_code,403)
    def test_bad_evidence(self):
        a=Analysis(summary="Test",requirements=[Requirement(category="technical",requirement="Python",jd_evidence="Python",resume_evidence="fake quote",status="matched",required=True,explanation="fake")],recommendations=[],questions=[])
        r=score_result(a,DEMO_RESUME,DEMO_JD);self.assertIsNone(r["score"]);self.assertEqual(r["counts"],{"unknown":1})
    def test_openai_payload(self):
        a=Analysis(summary="Test",requirements=[],recommendations=[],questions=[])
        response=MagicMock();response.json.return_value={"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":a.model_dump_json()}]}]}
        client=MagicMock();client.__enter__.return_value.post.return_value=response
        with patch.dict(os.environ,{"OPENAI_API_KEY":"fake"}),patch("app.httpx.Client",return_value=client):
            self.assertEqual(ai_analysis("resume","jd","job","en").summary,"Test")
            args=client.__enter__.return_value.post.call_args
            self.assertEqual(args.args[0],"https://api.openai.com/v1/responses")
            self.assertFalse(args.kwargs["json"]["store"])
            self.assertTrue(args.kwargs["json"]["text"]["format"]["strict"])
if __name__=="__main__":unittest.main()
