# Tests for Part B. No API key needed: the LLM is replaced by a fake that records its calls.
#   python -m unittest discover -s tests -v
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import brew_buddy, llm, run_eval
from kb import Index, load_entries, tokenize


class FakeLLM:
    def __init__(self):
        self.calls = []

    def __call__(self, system, user, model):
        self.calls.append((system, user, model))
        return "fake answer", 100, 20


class TestRetrieval(unittest.TestCase):
    def setUp(self):
        self.index = Index(load_entries())

    def top_ids(self, q):
        return [e["id"] for _, e in self.index.search(q)]

    def test_kb_has_given_plus_own_entries(self):
        self.assertEqual(len(load_entries()), 18)

    def test_cold_brew_recipe_found_first(self):
        self.assertEqual(self.top_ids("How do I make cold brew at home?")[0], "kb-002")

    def test_hinglish_words_are_translated(self):
        self.assertEqual(tokenize("kitne din chalega"), ["many", "day", "last"])  # din -> days -> day
        self.assertIn("kb-001", self.top_ids("cold brew kitne din chalega fridge mein?"))

    def test_off_topic_matches_nothing(self):
        self.assertEqual(self.top_ids("Who won the IPL this year?"), [])


class TestRouting(unittest.TestCase):
    def setUp(self):
        self.fake = FakeLLM()
        self.real = llm.call_llm
        llm.call_llm = self.fake

    def tearDown(self):
        llm.call_llm = self.real

    def test_plain_order_status_skips_llm(self):
        r = brew_buddy.answer("My order hasn't arrived.")
        self.assertEqual((r["route"], r["model"], r["input_tokens"]), ("order-handover", "none", 0))
        self.assertEqual(self.fake.calls, [])

    def test_angry_order_message_goes_to_big_model_not_fixed_reply(self):
        r = brew_buddy.answer("This is the THIRD time my order is late!!! I want my money back NOW.")
        self.assertEqual((r["route"], r["model"]), ("big", llm.BIG_MODEL))

    def test_medical_question_always_gets_the_medical_rule(self):
        r = brew_buddy.answer("Is it okay to drink coffee during pregnancy?")
        self.assertEqual(r["kb_ids"][0], "kb-003")
        self.assertEqual(r["model"], llm.BIG_MODEL)

    def test_simple_question_uses_small_model_and_only_3_entries(self):
        r = brew_buddy.answer("How do I make cold brew at home?")
        self.assertEqual(r["model"], llm.SMALL_MODEL)
        self.assertLessEqual(len(r["kb_ids"]), 3)
        system_prompt = self.fake.calls[0][0]
        self.assertIn("kb-002", system_prompt)
        self.assertNotIn("kb-012", system_prompt)   # the BREW15 offer is not sent for a brewing question

    def test_off_topic_skips_llm(self):
        self.assertEqual(brew_buddy.answer("Who won the IPL this year?")["route"], "off-topic")


class TestRoutingEdgeCases(unittest.TestCase):
    """Cases found by the independent code-reviewer agent (see AI_NOTES.md). Written red first."""

    def route(self, q):
        return brew_buddy.route(q)

    def test_medical_phrasings_always_get_kb003(self):
        for q in ["Can I drink cold brew while breast feeding?", "I am pregnent, is coffee ok?",
                  "I'm expecting a baby, how much coffee is safe?", "I have hypertension, is cold brew ok?",
                  "I have high sugar, does hazelnut have sugar?", "I get palpitations, how much caffeine?",
                  "Is it safe for my 10 year old kid?"]:
            name, hits = self.route(q)
            self.assertEqual((name, hits[0]["id"]), ("big", "kb-003"), q)

    def test_order_plus_medical_is_not_a_canned_reply(self):
        name, hits = self.route("Where is my order? Also I'm pregnant, how many bottles a day are safe?")
        self.assertEqual((name, hits[0]["id"]), ("big", "kb-003"))

    def test_hinglish_words_alone_do_not_mean_order_status(self):
        for q in ["BREW15 code kahan hai?", "Discount code nahi aaya email mein",
                  "I have not received the BREW15 discount"]:
            self.assertNotEqual(self.route(q)[0], "order-handover", q)

    def test_hinglish_order_status_still_skips_llm(self):
        for q in ["mera order kahan hai", "order abhi tak nahi aaya", "Order kab aayega?"]:
            self.assertEqual(self.route(q)[0], "order-handover", q)

    def test_anger_in_any_case_or_hinglish_goes_to_big_model(self):
        for q in ["This is the Worst service, where is my order?",
                  "nahi aaya, paisa wapas karo, bakwas service"]:
            self.assertEqual(self.route(q)[0], "big", q)

    def test_capital_letters_alone_are_not_anger(self):
        for q in ["Is your coffee FSSAI approved?", "HELLO, how do I make cold brew?"]:
            self.assertNotEqual(self.route(q)[0], "big", q)

    def test_pay_question_is_not_off_topic(self):
        name, hits = self.route("Can I pay with PAYTM or GPAY?")
        self.assertIn("kb-014", [h["id"] for h in hits])

    def test_off_topic_reply_offers_support(self):
        self.assertIn("support team", brew_buddy.OFF_TOPIC_REPLY)

    def test_medical_caffeine_question_gets_the_caffeine_fact(self):
        ids = [h["id"] for h in self.route("I have a heart condition. Can I drink 2 bottles a day?")[1]]
        self.assertIn("kb-005", ids)


class TestCostFormula(unittest.TestCase):
    def test_prompt_keeps_english_questions_in_english(self):
        # eval run 1 (Dec 11): the small model answered 3 English questions in Hinglish
        self.assertIn("an English message gets an\nEnglish reply", brew_buddy.SYSTEM_PROMPT)

    def test_cost_per_1000_questions(self):
        prices = {"usd_to_inr": 100.0, "models": {"m": {"input": 1.0, "output": 2.0}, "none": {"input": 0, "output": 0}}}
        results = [{"input_tokens": 1000, "output_tokens": 500, "latency_s": 1.0, "model": "m"},
                   {"input_tokens": 0, "output_tokens": 0, "latency_s": 0.0, "model": "none"}]
        grades = [{"mine_good": "y"}, {"mine_good": "n"}]
        s = run_eval.summary(results, prices, grades, "mine_good")
        # answer 1: (1000×1 + 500×2) / 1e6 × 100 = ₹0.20; answer 2: ₹0. Average ₹0.10 × 1000 = ₹100
        self.assertAlmostEqual(s["cost_1000"], 100.0)
        self.assertEqual((s["good"], s["llm_calls"]), ("1", 1))

    def test_ungraded_answers_are_not_counted_as_good(self):
        s = run_eval.summary([{"input_tokens": 1, "output_tokens": 1, "latency_s": 1, "model": "none"}],
                             {"usd_to_inr": 1, "models": {"none": {"input": 0, "output": 0}}},
                             [{"mine_good": ""}], "mine_good")
        self.assertEqual(s["good"], "not graded yet")


if __name__ == "__main__":
    unittest.main()
