import unittest

from jsondiff.core import diff, render_path, summarize, type_label


class DiffScalarTest(unittest.TestCase):
    def test_equal_scalars_produce_no_changes(self):
        self.assertEqual(diff(1, 1), [])

    def test_scalar_change_reports_root_path(self):
        changes = diff("a", "b")
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0].path, "$")
        self.assertEqual(changes[0].kind, "changed")

    def test_type_change_is_labelled(self):
        changes = diff({"a": 1}, {"a": "1"})
        self.assertEqual(changes[0].kind, "type_changed")
        self.assertEqual(changes[0].path, "$.a")

    def test_bool_and_number_are_distinct(self):
        changes = diff(True, 1)
        self.assertEqual(changes[0].kind, "type_changed")


class DiffObjectTest(unittest.TestCase):
    def test_added_and_removed_keys(self):
        changes = diff({"a": 1, "b": 2}, {"a": 1, "c": 3})
        self.assertEqual([change.kind for change in changes], ["removed", "added"])
        self.assertEqual([change.path for change in changes], ["$.b", "$.c"])

    def test_ignore_keys_skips_every_depth(self):
        left = {"ts": 1, "outer": {"ts": 2, "value": 1}}
        right = {"ts": 9, "outer": {"ts": 8, "value": 1}}
        self.assertEqual(diff(left, right, ["ts"]), [])

    def test_nested_change_path(self):
        changes = diff({"outer": {"inner": 1}}, {"outer": {"inner": 2}})
        self.assertEqual(changes[0].path, "$.outer.inner")


class DiffArrayTest(unittest.TestCase):
    def test_index_paths(self):
        changes = diff([1, 2, 3], [1, 5, 3])
        self.assertEqual(changes[0].path, "$[1]")

    def test_trailing_items_are_added(self):
        changes = diff([1], [1, 2, 3])
        self.assertEqual([change.kind for change in changes], ["added", "added"])

    def test_ignore_keys_inside_array_items(self):
        left = [{"ts": 1, "v": 1}, {"ts": 2, "v": 2}]
        right = [{"ts": 5, "v": 1}, {"ts": 6, "v": 2}]
        self.assertEqual(diff(left, right, ["ts"]), [])

    def test_ignored_key_does_not_hide_value_change(self):
        left = [{"ts": 1, "v": 1}]
        right = [{"ts": 5, "v": 2}]
        changes = diff(left, right, ["ts"])
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0].path, "$[0].v")


class HelperTest(unittest.TestCase):
    def test_render_path_quotes_odd_keys(self):
        self.assertEqual(render_path(("a b", 0)), '$["a b"][0]')

    def test_summarize_counts(self):
        counts = summarize(diff({"a": 1}, {"b": 2}))
        self.assertEqual(counts["total"], 2)
        self.assertEqual(counts["added"], 1)
        self.assertEqual(counts["removed"], 1)

    def test_type_label(self):
        self.assertEqual(type_label(None), "null")
        self.assertEqual(type_label(True), "boolean")
        self.assertEqual(type_label(1.5), "number")


if __name__ == "__main__":
    unittest.main()
