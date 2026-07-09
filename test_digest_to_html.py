import unittest

import digest_to_html as d


class TestRender(unittest.TestCase):
    def test_back_link_to_hub(self):
        page = d.render([], "digest")
        self.assertIn('href="/"', page)   # way back to the :8772 hub (in-app viewer has no back button)

    def test_no_js(self):
        page = d.render([], "digest")
        self.assertNotIn("<script", page.lower())


if __name__ == "__main__":
    unittest.main()
