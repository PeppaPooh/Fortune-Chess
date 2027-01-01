"""Regression checks for asset references, decoded artwork and distribution."""
from base64 import b64decode
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from build_assets import check_references, standalone
from game_version import GAME
from graphics import MIME, REGISTRY, registered_files, registry


class AssetTests(unittest.TestCase):
    def test_offline_download(self):
        html = GAME.with_name('fortune-chess.html').read_text(encoding='utf-8')
        self.assertEqual(html, standalone())
        self.assertNotIn('assets/', html)
        registry_data = REGISTRY.search(html).group(1)
        urls = json.loads(registry_data)
        files = registered_files(GAME)
        self.assertEqual(urls.keys(), files.keys())
        for key, path in files.items():
            prefix, encoded = urls[key].split(',', 1)
            self.assertEqual(prefix, 'data:' + MIME[path.suffix] + ';base64')
            self.assertEqual(b64decode(encoded, validate=True), path.read_bytes())

    def test_bad_registry(self):
        source = GAME.read_text(encoding='utf-8')
        name = 'assets/icons/favicon.png'
        for invalid in ('/tmp/icon.png', 'assets/../icon.png', 'https://example.org/icon.png'):
            with self.assertRaises(ValueError):
                registry(source.replace(name, invalid))
        with self.assertRaises(ValueError):
            registry(source.replace('ui.crown', 'ui.castle'))
        with self.assertRaises(ValueError):
            check_references(source, registry(source).keys() - {'skill.swift'})
        for extra in ('<img src="https://example.org/icon.png">', 'a{background:url(x.png)}'):
            with self.assertRaises(ValueError):
                check_references(extra + source, registry(source).keys())

    def test_missing_case_and_corruption(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / GAME.name
            source.write_text('const RULES={};\nconst GRAPHICS = {\n"ui.icon": "assets/icons/icon.png"\n};')
            icon = source.parent / 'assets/icons/icon.png'
            icon.parent.mkdir(parents=True)
            with self.assertRaises(ValueError):
                registered_files(source)
            wrong = icon.with_name('Icon.png')
            wrong.write_bytes(b'corrupt')
            with self.assertRaises(ValueError):
                registered_files(source)
            wrong.unlink()
            icon.write_bytes(b'corrupt')
            with self.assertRaises(OSError):
                standalone(source)


if __name__ == '__main__':
    unittest.main()
