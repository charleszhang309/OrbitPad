"""Check the two public download tables against the installed About page."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'development'/'source'))
import pad_updates
from studio_words import EN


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
                section = text.split('**Windows '+version+'**', 1)[1].split('**macOS ', 1)[0]
                self.assertTrue(pad_updates.NOTES)
                for note in pad_updates.NOTES:
                    self.assertIn('- '+(EN[note] if lang=='en' else note), section)
                for note in pad_updates.PENDING:
                    self.assertIn('- '+(EN[note] if lang=='en' else note), text)
                row = next(line for line in text.splitlines() if line.startswith('| macOS '))
                label, build = re.search(r'macOS ([\d.]+) .*? · (\d+)', row).groups()
                self.assertRegex(text, rf'\*\*macOS {re.escape(label)} [^\n]+ · {build}\*\*')
                urls = re.findall(r'\((https://[^)]+\.dmg(?:\.sha256)?)\)',row)
                self.assertEqual(len(urls),2)
                self.assertIn('OrbitPad-'+label+'-',urls[0])
                self.assertEqual(urls[0]+'.sha256', urls[1])
                mac.append((label,build,urls))
        self.assertEqual(mac[0], mac[1])

if __name__=='__main__':
    unittest.main()
