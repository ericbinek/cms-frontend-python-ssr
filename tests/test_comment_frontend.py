import re
import unittest

from tests._helpers import (
    ensure_entity,
    frontend_get,
    get_stack,
    reset_seed_cache,
    seed_with,
)

ENTITY = "Comment"
BASE = "/comments"


class CommentFrontendTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = get_stack()

    def setUp(self):
        reset_seed_cache()

    def test_get_list_renders_semantic_page(self):
        ensure_entity(self.stack, ENTITY)
        r = frontend_get(self.stack, BASE)
        self.assertEqual(r["status"], 200)
        self.assertRegex(r["body"], r"<table\b")
        self.assertRegex(r["body"], r"<caption>")
        self.assertIn(ENTITY, r["body"])

    def test_get_detail_returns_200_with_article_markup(self):
        item_id = ensure_entity(self.stack, ENTITY)
        r = frontend_get(self.stack, BASE + "/" + item_id)
        self.assertEqual(r["status"], 200)
        self.assertRegex(r["body"], r"<article\b")
        self.assertRegex(r["body"], r"<dl>")
        self.assertIn(item_id, r["body"])

    def test_write_routes_are_not_exposed(self):
        # create/edit/delete live in the admin layer; the public frontend has no forms.
        item_id = ensure_entity(self.stack, ENTITY)
        for path in (BASE + "/new", BASE + "/" + item_id + "/edit", BASE + "/" + item_id + "/delete"):
            r = frontend_get(self.stack, path)
            self.assertNotEqual(r["status"], 200, f"{path} should not be a live page")
            self.assertNotRegex(r["body"], r"<form", f"{path} should not render a form")

    def test_get_detail_with_non_uuid_id_returns_400_with_alert(self):
        r = frontend_get(self.stack, BASE + "/not-a-uuid")
        self.assertEqual(r["status"], 400)
        self.assertRegex(r["body"], r'role="alert"')

    def test_get_detail_of_missing_id_renders_404_page(self):
        r = frontend_get(self.stack, BASE + "/00000000-0000-0000-0000-000000000000")
        self.assertEqual(r["status"], 404)
        self.assertRegex(r["body"], r'role="alert"')

    def test_navigation_includes_self_link_with_aria_current(self):
        ensure_entity(self.stack, ENTITY)
        r = frontend_get(self.stack, BASE)
        self.assertRegex(r["body"], r'aria-current="page"')

    def test_list_view_paginates_with_previous_and_next_navigation(self):
        seed_with(self.stack, ENTITY, {})
        seed_with(self.stack, ENTITY, {})
        seed_with(self.stack, ENTITY, {})
        first = frontend_get(self.stack, BASE + "?limit=2&offset=0")
        self.assertEqual(first["status"], 200)
        self.assertIn('rel="next"', first["body"])
        self.assertIn("offset=2", first["body"])
        self.assertNotIn('rel="prev"', first["body"])
        second = frontend_get(self.stack, BASE + "?limit=2&offset=2")
        self.assertEqual(second["status"], 200)
        self.assertIn('rel="prev"', second["body"])


if __name__ == "__main__":
    unittest.main()
