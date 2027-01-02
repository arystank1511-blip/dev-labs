import json
import unittest

from retriage_view import render_brief
from slot_review import queue
from slot_review_form import render
from answer_queue import answer_queue
from answer_form import render as render_answer


class RetriageViewTest(unittest.TestCase):
    def setUp(self):
        self.raw=json.dumps({"original_request":"<script>тест</script>",
                             "explicit_user_responses":{"city":{"kind":"value","value":"<b>Астана</b>"},
                                                        "budget":{"kind":"delegated"},
                                                        "recipient":{"kind":"placeholder","value":"[аты]"}}},
                            ensure_ascii=False)

    def test_structured_brief_readable_and_escaped(self):
        html=render_brief(self.raw,"kk")
        self.assertIn("Бастапқы сұрау",html)
        self.assertIn("Таңдау берілді",html)
        self.assertIn("&lt;b&gt;Астана&lt;/b&gt;",html)
        self.assertIn("[аты]",html)
        self.assertIn("<details>",html)
        self.assertNotIn("<script>тест",html)

    def test_arbitrary_or_malformed_json_falls_back_raw(self):
        raw='{"original_request":"a","explicit_user_responses":{"bad":{}}}'
        self.assertNotIn("<details>",render_brief(raw,"ru"))
        self.assertEqual(render_brief("hello","ru"),"<pre>hello</pre>")

    def test_both_forms_render_context_without_rebinding(self):
        req={"x":{"brief":self.raw,"language":"ru"}}
        pred={"x":{"predicted":["city"]}}
        row=queue(req,pred)[0]
        decision={"x":{"id":"x","fingerprint":row["fingerprint"],"selected":["city"],"reason":""}}
        review_html=render({"x":row})
        question=answer_queue(req,pred,decision)[0][0]
        answer_html=render_answer({"x":question})
        self.assertIn("Уже полученные ответы",review_html)
        self.assertIn(row["fingerprint"],review_html)
        self.assertIn("Уже полученные ответы",answer_html)
        self.assertIn(question["fingerprint"],answer_html)
