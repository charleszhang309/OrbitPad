"""Check the two public download tables against the installed About page."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'development'/'source'))
import pad_updates


class ReleaseDocs(unittest.TestCase):
    def test_release_notes_and_downloads(self):
        mac = []
        for lang, filename in [('en','README.md'), ('zh','README.zh-CN.md')]:
            with self.subTest(language=lang):
                text = (ROOT/filename).read_text('utf8')
                version = pad_updates.VERSION
                row = next(line for line in text.splitlines() if line.startswith('| Windows '))
                self.assertIn('Windows '+version+' ', row)
                self.assertIn(pad_updates.HOME+'/releases/tag/v'+version+')', row)
                asset = f'{pad_updates.HOME}/releases/download/v{version}/{pad_updates.ASSET}'
                self.assertIn(f']({asset})', row)
                self.assertIn(f']({asset}.sha256)', row)
                for image in re.findall(r'!\[[^\]]*\]\((docs/images/[^)]+)\)', text):
                    self.assertTrue((ROOT/image).is_file(), image)
                self.assertIn('](CHANGELOG.md)', text)
                self.assertIn(f']({pad_updates.HOME}/releases)', text)
                changelog = (ROOT/'CHANGELOG.md').read_text('utf8')
                self.assertIn(f'[Windows {version}]({pad_updates.HOME}/releases/tag/v{version})', changelog)
                self.assertTrue(pad_updates.NOTES)
                row = next(line for line in text.splitlines() if line.startswith('| macOS '))
                label, build = re.search(r'macOS ([\d.]+) .*? · (\d+)', row).groups()
                self.assertIn(f'[macOS {label} · Build {build}]', changelog)
                urls = re.findall(r'\((https://[^)]+\.dmg(?:\.sha256)?)\)',row)
                self.assertEqual(len(urls),2)
                self.assertIn('OrbitPad-'+label+'-',urls[0])
                self.assertEqual(urls[0]+'.sha256', urls[1])
                mac.append((label,build,urls))
        self.assertEqual(mac[0], mac[1])

if __name__=='__main__':
    unittest.main()
