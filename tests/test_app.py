import os, unittest
from unittest.mock import patch, MagicMock
import fitz
from fastapi.testclient import TestClient
from app import app, parse_pdf, score_result, Analysis, Requirement, IndexedAnalysis, IndexedRequirement, ground_analysis, index_text, actual_quote, ai_analysis, DEMO_JD, DEMO_RESUME, calls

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
    def test_manual_only(self):
        html=self.client.get("/").text
        js=self.client.get("/static/app.js").text
        for field in ("jobUrl","urlFields","urlTab","manualTab","extractionStatus"):
            self.assertNotIn(field,html)
            self.assertNotIn(field,js)
        for field in ('name="job"','name="company"','name="jd"'):
            self.assertIn(field,html)
        self.assertIn("manualNote",html)
        with patch("app.httpx.Client") as http:
            self.assertEqual(self.client.post("/api/job",json={"url":"https://www.104.com.tw/job/abc"}).status_code,404)
            http.assert_not_called()
    def test_manual_empty_fields(self):
        with patch.dict(os.environ,{"OPENAI_API_KEY":"fake","CAREERFIT_ACCESS_CODE":"test"}),patch("app.ai_analysis") as ai:
            for job,jd in [("","Python"),("PM","  ")]:
                r=self.client.post("/api/analyze",files={"file":("resume.pdf",self.pdf(),"application/pdf")},data={"job":job,"jd":jd,"code":"test","consent":"yes"})
                self.assertIn(r.status_code,(400,422))
            ai.assert_not_called()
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
    def test_chinese_grounding_and_score(self):
        jd="工作內容：專案協作；中文書寫能力；政府委辦計畫經驗。"
        resume="曾參與四人專案團隊，管理時程。\n撰寫會議紀錄與中文文件。"
        a=IndexedAnalysis(summary="測試",requirements=[
            IndexedRequirement(category="competency",requirement="跨部門合作",jd_ref="J1",jd_evidence="模型改寫的原文",resume_ref="R1",resume_evidence="另一段改寫",status="matched",required=True,explanation="測試"),
            IndexedRequirement(category="technical",requirement="中文書寫",jd_ref="J2",jd_evidence="",resume_ref="R2",resume_evidence="",status="matched",required=True,explanation="測試"),
            IndexedRequirement(category="experience",requirement="政府委辦經驗",jd_ref="J3",jd_evidence="",resume_ref="",resume_evidence="",status="missing",required=True,explanation="無證據")
        ],recommendations=[],questions=[])
        r=score_result(ground_analysis(a,resume,jd),resume,jd)
        self.assertEqual(r["counts"],{"matched":2,"missing":1})
        self.assertEqual(r["score"],68.8)
        self.assertEqual(r["coverage"],100)
        self.assertEqual(r["requirements"][0]["jd_evidence"],"工作內容：專案協作；")
        self.assertEqual(r["requirements"][0]["resume_evidence"],"曾參與四人專案團隊，管理時程。")
    def test_invalid_ids_and_normalized_quote(self):
        jd="熟悉 Ｅｘｃｅｌ。\n需具備 SQL 技能。";resume="使用 Excel 整理資料。"
        self.assertEqual(actual_quote("熟悉 Excel｡",jd),"熟悉 Ｅｘｃｅｌ。")
        a=IndexedAnalysis(summary="Test",requirements=[
            IndexedRequirement(category="technical",requirement="Excel",jd_ref="J999",jd_evidence="熟悉 Excel｡",resume_ref="R999",resume_evidence="使用 Excel 整理資料。",status="matched",required=True,explanation="Test"),
            IndexedRequirement(category="technical",requirement="SQL",jd_ref="J999",jd_evidence="虛構要求",resume_ref="R999",resume_evidence="虛構證據",status="matched",required=True,explanation="Test")],recommendations=[],questions=[])
        r=score_result(ground_analysis(a,resume,jd),resume,jd)
        self.assertEqual(r["counts"],{"matched":1});self.assertEqual(r["unverified_count"],1)
        self.assertEqual(r["coverage"],50)
        self.assertEqual(r["requirements"][0]["jd_evidence"],"熟悉 Ｅｘｃｅｌ。")
    def test_openai_payload(self):
        a=IndexedAnalysis(summary="Test",requirements=[],recommendations=[],questions=[])
        response=MagicMock();response.json.return_value={"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":a.model_dump_json()}]}]}
        client=MagicMock();client.__enter__.return_value.post.return_value=response
        with patch.dict(os.environ,{"OPENAI_API_KEY":"fake"}),patch("app.httpx.Client",return_value=client):
            self.assertEqual(ai_analysis("resume","jd","job","en").summary,"Test")
            args=client.__enter__.return_value.post.call_args
            self.assertEqual(args.args[0],"https://api.openai.com/v1/responses")
            self.assertFalse(args.kwargs["json"]["store"])
            self.assertTrue(args.kwargs["json"]["text"]["format"]["strict"])
            import json
            self.assertEqual(json.loads(args.kwargs["json"]["input"])["jd"],{"J1":"jd"})
if __name__=="__main__":unittest.main()
