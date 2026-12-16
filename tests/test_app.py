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
