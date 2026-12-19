import re
import string
import unittest
from datetime import datetime
from pathlib import Path

from linrar import i18n

SRC = Path(__file__).resolve().parent.parent / "linrar"


def fields(s):
    return {f for _, f, _, _ in string.Formatter().parse(s) if f}


class Translations(unittest.TestCase):
    def test_all_languages_have_every_key(self):
        en = set(i18n._["en"])
        for lang, d in i18n._.items():
            self.assertEqual(set(d) - en, set(), f"{lang}: unknown keys")
            self.assertEqual(en - set(d), set(), f"{lang}: missing keys")

    def test_placeholders_match_english(self):
        for key, en in i18n._["en"].items():
            for lang, d in i18n._.items():
                self.assertEqual(fields(d[key]), fields(en), f"{lang}.{key}")

    def test_no_empty_strings(self):
        for lang, d in i18n._.items():
            for key, v in d.items():
                self.assertTrue(v.strip(), f"{lang}.{key} is empty")

    def test_date_formats_work(self):
        for lang, d in i18n._.items():
            datetime(2026, 12, 20, 9, 5).strftime(d["date_fmt"])

    def test_keys_used_in_code_exist(self):
        used = set()
        for f in (p for p in SRC.glob("*.py") if p.name != "i18n.py"):
            used |= set(re.findall(r'\bt\(\s*"([a-z0-9_]+)"', f.read_text()))
            used |= {k for k in re.findall(r'\btn\(\s*"([a-z0-9_]+)"', f.read_text())} | \
                    {k + "_one" for k in re.findall(r'\btn\(\s*"([a-z0-9_]+)"', f.read_text())}
        self.assertTrue(used)
        self.assertEqual(used - set(i18n._["en"]), set())

    def test_translate_function_is_never_shadowed(self):
        """A local variable named t (or tn) would turn t("key") into a crash at runtime."""
        import ast
        for f in SRC.glob("*.py"):
            tree = ast.parse(f.read_text())
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.Lambda, ast.comprehension)):
                    targets = [n for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)]
                    targets += [a for a in ast.walk(node) if isinstance(a, ast.arg)]
                    names = {getattr(n, "id", None) or getattr(n, "arg", None) for n in targets}
                    self.assertFalse(names & {"t", "tn"}, f"{f.name}:{getattr(node, 'lineno', '?')} shadows t/tn")

    def test_no_hardcoded_ui_text(self):
        import ast
        ui_kw = {"title", "label", "subtitle", "description", "tooltip_text", "placeholder_text", "heading",
                 "body", "button_label", "comments", "application_name"}
        allowed = {"Linrar", "GitHub", ""}
        turkish = re.compile("[çğıöşüÇĞİÖŞÜ]")
        for f in SRC.glob("*.py"):
            if f.name in ("i18n.py", "__init__.py"):
                continue
            for node in ast.walk(ast.parse(f.read_text())):
                if isinstance(node, ast.Call):
                    for kw in node.keywords:
                        if kw.arg in ui_kw and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                            self.assertIn(kw.value.value, allowed, f"{f.name}:{node.lineno} {kw.arg}=")
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    self.assertIsNone(turkish.search(node.value), f"{f.name}:{node.lineno} {node.value!r}")

    def test_switching_back_to_auto_restores_system_language(self):
        import os
        saved = dict(os.environ)
        try:
            os.environ.update(LANGUAGE="", LC_ALL="", LC_MESSAGES="", LANG="de_DE.UTF-8")
            i18n._SYSTEM_LANGUAGE = ""
            i18n.set_language("ja")
            self.assertEqual(os.environ["LANGUAGE"], "ja")
            self.assertEqual(i18n.set_language("auto"), "de")
        finally:
            os.environ.clear(); os.environ.update(saved)
            i18n._SYSTEM_LANGUAGE = saved.get("LANGUAGE")
            i18n.set_language("en")

    def test_plural(self):
        i18n.set_language("en")
        self.assertEqual(i18n.tn("n_items", 1), "1 item")
        self.assertEqual(i18n.tn("n_items", 3), "3 items")
        i18n.set_language("fr")
        self.assertEqual(i18n.tn("n_items", 0), "0 élément")
        i18n.set_language("en")

    def test_detect(self):
        import os
        old = {k: os.environ.get(k) for k in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")}
        try:
            for k in old:
                os.environ.pop(k, None)
            os.environ["LANG"] = "de_DE.UTF-8"
            self.assertEqual(i18n.set_language("auto"), "de")
            os.environ["LANG"] = "xx_YY.UTF-8"
            self.assertEqual(i18n.set_language("auto"), "en")
            self.assertEqual(i18n.set_language("ja"), "ja")
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
            i18n.set_language("en")


if __name__ == "__main__":
    unittest.main()
