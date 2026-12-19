import os
import tempfile
import unittest
from pathlib import Path

from linrar import backend, rarfetch


class RoundTrip(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        src = self.tmp / "src"
        (src / "sub").mkdir(parents=True)
        (src / "a.txt").write_text("merhaba")
        (src / "ödev çalışma ğüş.txt").write_text("ı")  # non-ASCII names broke rar under LC_ALL=C
        (src / "sub" / "b.txt").write_text("dünya" * 100)
        self.src = src

    def roundtrip(self, fmt, password=None):
        arc = self.tmp / ("out" + backend.default_ext(fmt))
        backend.add(arc, [self.src], fmt=fmt, password=password, encrypt_names=bool(password))
        if password:
            with self.assertRaises(backend.PasswordError):
                backend.list_archive(arc) if fmt in ("7z", "rar") else backend.test(arc)
        info = backend.list_archive(arc, password)
        paths = {e.path for e in info.entries}
        self.assertIn("src/a.txt", paths)
        self.assertIn("src/sub/b.txt", paths)
        self.assertIn("src/ödev çalışma ğüş.txt", paths)
        backend.test(arc, password)
        dest = self.tmp / "x"
        backend.extract(arc, dest, password=password)
        self.assertEqual((dest / "src/sub/b.txt").read_text(), "dünya" * 100)
        return arc, info

    def test_zip(self):
        arc, _ = self.roundtrip("zip")
        backend.rename(arc, "src/a.txt", "src/c.txt")
        backend.delete(arc, ["src/sub"])
        paths = {e.path for e in backend.list_archive(arc).entries}
        self.assertIn("src/c.txt", paths)
        self.assertFalse(any(p.startswith("src/sub") for p in paths))

    def test_7z_password(self):
        _, info = self.roundtrip("7z", password="gizli")
        self.assertTrue(info.encrypted)

    def test_zip_password(self):
        self.roundtrip("zip", password="gizli")

    def test_tar_zst(self):
        self.roundtrip("tar.zst")

    def test_tar_gz(self):
        self.roundtrip("tar.gz")

    @unittest.skipUnless(rarfetch.find_rar(), "rar not installed")
    def test_rar(self):
        arc, info = self.roundtrip("rar", password="gizli")
        self.assertTrue(info.is_rar)
        backend.set_comment(arc, "Linrar test", "gizli")
        self.assertIn("Linrar test", backend.list_archive(arc, "gizli").comment)

    @unittest.skipUnless(rarfetch.find_rar(), "rar not installed")
    def test_rar_options(self):
        (self.src / "skip.tmp").write_text("x")
        arc = self.tmp / "opt.rar"
        backend.add(arc, [self.src], "rar", level=5, recovery=3, solid=True, test_after=True, blake2=True,
                    dedup=True, exclude=["*.tmp"], store_masks=["*.txt"], archive_time="latest",
                    newer_than="1d", comment="yorum ş", store_ctime=True, quick_open="+", dictionary_mb=32)
        info = backend.list_archive(arc)
        self.assertTrue(info.solid)
        self.assertIn("yorum ş", info.comment)
        self.assertFalse(any(e.path.endswith(".tmp") for e in info.entries))
        backend.add(arc, [self.src], "rar", update_mode="fresh")  # nothing changed: not an error
        (self.src / "a.txt").write_text("değişti")
        backend.add(arc, [self.src], "rar", update_mode="fresh", lock=True)
        with self.assertRaises(backend.ArchiveError):  # locked
            backend.add(arc, [self.src / "skip.tmp"], "rar")
        sfx = self.tmp / "self.sfx"
        backend.add(sfx, [self.src / "a.txt"], "rar", sfx=True)
        self.assertTrue(os.access(sfx, os.X_OK))
        backend.test(sfx)

    def test_7z_options(self):
        (self.src / "skip.tmp").write_text("x")
        arc = self.tmp / "opt.7z"
        backend.add(arc, [self.src], "7z", solid=True, dictionary_mb=16, exclude=["*.tmp"], test_after=True,
                    store_ctime=True, symlinks=True)
        info = backend.list_archive(arc)
        self.assertTrue(info.solid)
        self.assertFalse(any(e.path.endswith(".tmp") for e in info.entries))
        (self.src / "a.txt").write_text("değişti")
        backend.add(arc, [self.src], "7z", update_mode="fresh")
        if backend.SFX_7Z:
            sfx = self.tmp / "self7.sfx"
            backend.add(sfx, [self.src / "a.txt"], "7z", sfx=True)
            self.assertTrue(os.access(sfx, os.X_OK))

    def test_tar_fallback_through_bsdtar(self):
        """Python's tarfile cannot read lz4 (nor zstd before 3.14): listing must go through bsdtar."""
        import subprocess
        arc = self.tmp / "x.tar.lz4"
        subprocess.run(["bsdtar", "--lz4", "-cf", str(arc), "-C", str(self.tmp), "src"], check=True)
        paths = {e.path for e in backend.list_archive(arc).entries}
        self.assertIn("src/ödev çalışma ğüş.txt", paths)
        backend.extract(arc, self.tmp / "lz4out")
        self.assertEqual((self.tmp / "lz4out/src/a.txt").read_text(), "merhaba")

    def test_tree(self):
        E = backend.Entry
        t = backend.tree([E("a/b/c.txt", False, 5, 2), E("a", True), E("a/d.txt", False, 1, 1), E("e.txt", False, 3)])
        self.assertEqual(sorted(x.name for x in t[""]), ["a", "e.txt"])
        a = next(x for x in t[""] if x.name == "a")
        self.assertEqual((a.is_dir, a.size), (True, 6))
        self.assertEqual(sorted(x.name for x in t["a"]), ["b", "d.txt"])
        self.assertEqual([x.name for x in t["a/b"]], ["c.txt"])

    def test_is_archive(self):
        for n in ("a.rar", "a.part2.rar", "a.r01", "a.tar.zst", "x.001", "A.ZIP"):
            self.assertTrue(backend.is_archive(n), n)
        self.assertFalse(backend.is_archive("a.txt"))


if __name__ == "__main__":
    unittest.main()
