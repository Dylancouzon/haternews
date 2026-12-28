import unittest, json
from unittest.mock import patch, Mock
import requests
from selector import refine
from discovery import views, branches


def result(n):
    return dict(
        hits=[dict(id=n, quote="archived " + str(n))], trace=dict(total_ms=80), ms=12
    )


def completion(content):
    m = Mock()
    m.json.return_value = dict(choices=[dict(message=dict(content=content))])
    return m


def response(picks):
    return completion(json.dumps(dict(quality="direct", picks=picks, search="")))


class TestSelector(unittest.TestCase):
    @patch("selector.requests.post")
    def test_search(self, post):
        post.side_effect = [completion("rental market"), response([2, 2, 1])]
        run = Mock(return_value=result(2))
        r = refine("rent stuff", 2014, result(1), run, "test")
        run.assert_called_once_with("rental market", 2014)
        self.assertEqual([x["id"] for x in r["hits"]], [2, 1])
        self.assertEqual(post.call_count, 2)
        self.assertEqual(r["ms"], 24)
        self.assertEqual(r["hits"][0]["quote"], "archived 2")

    @patch("selector.requests.post")
    def test_invalid(self, post):
        for x in [
            response([-1]),
            response([17]),
            response([True]),
            response(["arbitrary text"]),
            requests.Timeout(),
        ]:
            post.side_effect = [completion("idea"), x]
            r = refine("idea", 2022, result(9), Mock(), "test")
            self.assertEqual(r["hits"], result(9)["hits"])
            self.assertTrue(r["trace"]["fallback"])

    @patch("selector.requests.post")
    def test_plan_failure(self, post):
        post.side_effect = [requests.Timeout(), response([1])]
        r = refine("idea", 2020, result(1), Mock(), "test")
        self.assertEqual(post.call_count, 2)
        self.assertEqual(r["hits"], result(1)["hits"])
        self.assertTrue(r["trace"]["plan_failed"])

    def test_audience(self):
        self.assertIn("social network for bots", views("social media for agents"))
        self.assertNotIn("bots", " ".join(views("social media for real estate agents")))
        self.assertTrue(
            all(
                x["filter"]["must"][0]["range"]["lte"] == 2014
                for x in branches(views("social media for agents"), 2014)
            )
        )
