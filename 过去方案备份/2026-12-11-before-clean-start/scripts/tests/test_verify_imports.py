"""Isolated failure-path checks; no real project source files are changed."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('verify_imports', Path(__file__).parents[1] / 'verify_imports.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ImportChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = self.root / 'manifest.json'
        self.data = b'original\r\n'
        (self.root / 'source.bin').write_bytes(self.data)
        self.item = {'repository_path': 'source.bin', 'tracked': True,
                     'bytes': len(self.data), 'sha256': hashlib.sha256(self.data).hexdigest()}

    def check_items(self, items, include=False):
        self.manifest.write_text(json.dumps({'files': items}), encoding='utf-8')
        return module.verify(self.root, [self.manifest], include)

    def test_original_matches(self):
        self.assertEqual(self.check_items([self.item]), (1, 0, []))

    def test_same_length_corruption_fails(self):
        (self.root / 'source.bin').write_bytes(b'changed!\r\n')
        self.assertEqual(len(b'changed!\r\n'), len(self.data))
        self.assertIn('mismatch', self.check_items([self.item])[2][0])

    def test_size_difference_fails(self):
        (self.root / 'source.bin').write_bytes(b'x')
        self.assertIn('mismatch', self.check_items([self.item])[2][0])

    def test_missing_tracked_fails(self):
        (self.root / 'source.bin').unlink()
        self.assertIn('Missing', self.check_items([self.item])[2][0])

    def test_local_data_exclusion_and_strict_mode(self):
        item = dict(self.item, repository_path='absent-data.csv', tracked=False)
        self.assertEqual(self.check_items([self.item, item]), (1, 1, []))
        self.assertIn('Missing', self.check_items([self.item, item], True)[2][0])
        (self.root / 'absent-data.csv').write_bytes(self.data)
        self.assertEqual(self.check_items([self.item, item], True), (2, 0, []))

    def test_escaping_path_rejected(self):
        item = dict(self.item, repository_path='../outside.bin')
        self.assertIn('Unsafe', self.check_items([item])[2][0])


if __name__ == '__main__':
    unittest.main()
