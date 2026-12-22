from unittest import TestCase
from unittest.mock import Mock

from procurescope.ted import TedSearchClient


def response(n, total=3, token="next"):
    result = Mock()
    result.json.return_value = {
        "notices": [{}] * n,
        "totalNoticeCount": total,
        "iterationNextToken": token,
    }
    return result


class Pagination(TestCase):
    def pages(self, *responses):
        session = Mock()
        session.post.side_effect = responses
        return list(TedSearchClient("https://example.test", session=session).iter_pages("q", []))

    def test_terminal_token_does_not_trigger_extra_request(self):
        pages = self.pages(response(2), response(1, token="another"))
        self.assertEqual(len(pages), 2)
        self.assertIsNone(pages[-1].iteration_next_token)
        self.assertIsNone(self.pages(response(0, 0))[0].iteration_next_token)

    def test_partial_or_inconsistent_window_fails(self):
        for last in [
            response(0),
            response(1, token=None),
            response(1, total=4),
            response(1),
            response(3),
        ]:
            with self.subTest(page=last), self.assertRaises(RuntimeError):
                self.pages(response(1), last)
