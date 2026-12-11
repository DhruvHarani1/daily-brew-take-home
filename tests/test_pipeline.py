# End-to-end checks with no API key: a fake Gemini server on localhost, and a fake LLM
# for the whole eval pipeline. These test our plumbing; they produce no real numbers.
import json, os, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import baseline, brew_buddy, llm, run_eval

RESPONSES = []  # (status, body) the fake server sends, in order


class FakeGemini(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        status, body = RESPONSES.pop(0)
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, *args):
        pass


class TestCallLLM(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), FakeGemini)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.old = (llm.URL, os.environ.get("GEMINI_API_KEY"), llm.time.sleep)
        llm.URL = f"http://127.0.0.1:{cls.server.server_port}/{{model}}"
        os.environ["GEMINI_API_KEY"] = "test-key"
        llm.time.sleep = lambda s: None          # don't really wait 30 s in tests

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        llm.URL, key, llm.time.sleep = cls.old
        if key is None:
            os.environ.pop("GEMINI_API_KEY")

    def ok(self, text="hi", tin=120, tout=30, thoughts=0):
        return 200, {"candidates": [{"content": {"parts": [{"text": text}]}}],
                     "usageMetadata": {"promptTokenCount": tin, "candidatesTokenCount": tout,
                                       "thoughtsTokenCount": thoughts}}

    def test_token_counts_come_from_the_provider(self):
        RESPONSES[:] = [self.ok("hello", 120, 30, 5)]
        self.assertEqual(llm.call_llm("sys", "q"), ("hello", 120, 35))  # thinking tokens are billed as output

    def test_retries_after_rate_limit_and_counts_the_wait(self):
        before = llm.waits
        RESPONSES[:] = [(429, {}), (503, {}), self.ok()]
        self.assertEqual(llm.call_llm("sys", "q")[0], "hi")
        self.assertEqual(llm.waits - before, 2)

    def test_thinking_setting_fits_the_model(self):
        self.assertEqual(llm.thinking_config("gemini-2.5-flash"), {"thinkingBudget": 0})
        self.assertEqual(llm.thinking_config("gemini-3.5-flash-lite"), {"thinkingLevel": "minimal"})

    def test_bad_key_stops_without_retrying(self):
        RESPONSES[:] = [(403, {"error": "bad key"}), self.ok()]
        with self.assertRaises(SystemExit):
            llm.call_llm("sys", "q")
        RESPONSES.clear()


class TestEvalPipeline(unittest.TestCase):
    def test_run_both_versions_and_build_table(self):
        real, real_results = llm.call_llm, run_eval.RESULTS
        llm.call_llm = lambda system, user, model: ("fake", len(system) // 4, 10)
        run_eval.RESULTS = tempfile.mkdtemp()
        run_eval.PAUSE_S = 0
        try:
            qs = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
            base = run_eval.run_version("baseline", baseline.answer, qs)
            mine = run_eval.run_version("mine", brew_buddy.answer, qs)
            run_eval.write_grading_sheet(qs, base, mine)
            run_eval.write_table()
            table = open(f"{run_eval.RESULTS}/results_table.md", encoding="utf-8").read()
            self.assertIn("not graded yet", table)            # nobody graded: no made-up score
            self.assertIn("| Baseline |", table)
            self.assertIn("15 of 15", table)                  # baseline calls the LLM every time
            self.assertLess(sum(r["input_tokens"] for r in mine), sum(r["input_tokens"] for r in base))
        finally:
            llm.call_llm, run_eval.RESULTS = real, real_results


if __name__ == "__main__":
    unittest.main()
