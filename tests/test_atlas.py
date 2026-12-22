import json
import os
import unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from app.main import app
from app import data, agent

class DataTests(unittest.TestCase):
    def test_summary_matches_months(self):
        total = data.summary()
        rows = data.monthly()["rows"]
        self.assertEqual(total["revenue"], sum(r["revenue"] for r in rows))
        self.assertEqual(total["orders"], sum(r["orders"] for r in rows))
        self.assertEqual(len(rows), 6)
        self.assertEqual(total["average_order"], round(total["revenue"]/total["orders"]))

    def test_group_matches_total(self):
        for group in ("product","region","category"):
            self.assertEqual(sum(r["revenue"] for r in data.ranking(group)["rows"]), data.summary()["revenue"])

    def test_validation(self):
        for value in ("2025-06","2026-07","x' OR 1=1--"):
            with self.assertRaises(ValueError):
                data.summary(value)
        with self.assertRaises(ValueError):
            data.ranking("arbitrary_sql")
        with self.assertRaises(ValueError):
            data.ranking("product",limit=0)

    def test_routing(self):
        self.assertEqual(agent.plan("Show monthly sales growth")[0],"monthly_sales")
        self.assertEqual(agent.plan("выручка за июнь"),("sales_summary",{"month":"2026-06"}))
        self.assertEqual(agent.plan("top products")[0],"top_products")
        self.assertEqual(agent.plan("hello")[0],None)

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
    def tearDown(self):
        self.client.close()

    def test_home_overview(self):
        self.assertEqual(self.client.get("/").status_code,200)
        self.assertEqual(self.client.get("/api/health").json()["data"],"synthetic")
        result=self.client.get("/api/overview").json()
        self.assertEqual(result["summary"],data.summary())

    def test_real_mcp_call(self):
        response=self.client.post("/api/ask",json={"question":"June sales revenue"})
        self.assertEqual(response.status_code,200,response.text)
        body=response.json()
        self.assertEqual(body["trace"][0]["tool"],"sales_summary")
        self.assertEqual(body["trace"][0]["result"],data.summary("2026-06"))

    def test_unrecognized_and_invalid(self):
        response=self.client.post("/api/ask",json={"question":"Write SQL to delete orders"})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["trace"],[])
        self.assertEqual(self.client.post("/api/ask",json={"question":"revenue 2025-03"}).status_code,400)
        self.assertEqual(self.client.post("/api/ask",json={"question":" "}).status_code,422)
        self.assertEqual(self.client.post("/api/ask",json={"question":"sales","mode":"bad"}).status_code,422)

    def test_llm_unconfigured(self):
        with patch.dict(os.environ,{"LLM_BASE_URL":"","LLM_MODEL":""}):
            self.assertEqual(self.client.post("/api/ask",json={"question":"sales","mode":"llm"}).status_code,400)

class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def test_discovery_and_invalid_argument(self):
        async with agent.session_context() as session:
            tools = await session.list_tools()
            self.assertEqual({t.name for t in tools.tools},agent.TOOLS)
            with self.assertRaises(agent.AgentError):
                await agent.call(session,"sales_summary",{"month":"2025-01"})
            result=await agent.call(session,"top_products",{"month":"2026-02","limit":2})
            self.assertEqual(result,data.ranking("product","2026-02",2))

    async def test_llm_loop_with_mock_server(self):
        requests=[]
        def handler(request):
            payload=json.loads(request.content)
            requests.append(payload)
            if len(requests)==1:
                return httpx.Response(200,json={"choices":[{"message":{"role":"assistant","content":None,"tool_calls":[{"id":"call-1","type":"function","function":{"name":"sales_summary","arguments":"{}"}}]}}]})
            last=payload["messages"][-1]
            self.assertEqual(last["role"],"tool")
            self.assertEqual(json.loads(last["content"]),data.summary())
            return httpx.Response(200,json={"choices":[{"message":{"role":"assistant","content":"Completed sales were analyzed."}}]})
        with patch.dict(os.environ,{"LLM_BASE_URL":"https://example.invalid/v1","LLM_MODEL":"mock-model","LLM_API_KEY":""}):
            response=await agent.analyze("Summarize sales","llm",http_client=httpx.MockTransport(handler))
        self.assertEqual(len(requests),2)
        self.assertEqual(response["trace"][0]["tool"],"sales_summary")
        self.assertEqual(response["mode"],"llm")

if __name__=="__main__":
    unittest.main()
