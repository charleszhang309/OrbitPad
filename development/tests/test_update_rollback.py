"""Only temporary files, fake network responses and simulated process boundaries."""
import hashlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock,patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import pad_updates as updates
import pad_studio as studio
import pad_profiles as pf


class UpdateRollback(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'KINEBridge03'
        self.enterContext(patch.object(pf,'ROOT',self.root))
        self.marker=self.root/'data/active-version'
        self.marker.parent.mkdir(parents=True)
        self.marker.write_text('8.1.0','ascii')
        self.v='8.2.0'
        self.program=updates.exe(self.root,self.v)
        self.program.parent.mkdir(parents=True)
        self.program.write_bytes(b'previous')
        self.spawn=self.enterContext(patch.object(updates.subprocess,'Popen'))
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:z.writestr('OrbitPad/OrbitPad.exe',b'candidate')
        payload=buf.getvalue()
        url=updates.HOME+'/releases/download/v'+self.v+'/'+updates.ASSET
        self.info=self.v,url,hashlib.sha256(payload).hexdigest(),len(payload)
        response=io.BytesIO(payload)
        response.geturl=lambda:url
        self.enterContext(patch.object(updates,'urlopen',return_value=response))

    def trial(self):
        self.assertTrue(updates.launch(self.root,self.v,trial=True))
        args=self.spawn.call_args.args[0]
        self.assertIn('--legacy-data',args)
        self.enterContext(patch.object(sys,'argv',args.copy()))
        self.enterContext(patch.object(sys,'executable',str(self.program)))
        self.enterContext(patch.object(sys,'frozen',True,create=True))
        self.enterContext(patch.object(updates,'VERSION',self.v))

    def tick(self,done,shown=False):
        link=studio.Link.__new__(studio.Link)
        link.host=Mock()
        link.host.editor=link
        link.ready=False
        link.trial=True
        link.deadline=float('inf')
        link.dir=self.marker.parent/'editor-test'
        link.dir.mkdir()
        (link.dir/'ready').write_text('2345','ascii')
        if shown:(link.dir/'shown').touch()
        link.temp=Mock()
        link.child=Mock()
        link.child.poll.return_value=1 if done else None
        link.pid=2345
        link.quit_when_closed=False
        link.tick()
        return link

    def test_closed_editor_never_promotes(self):
        self.trial()
        self.assertEqual(self.marker.read_text(),'8.1.0')
        link=self.tick(True)
        self.assertFalse(link.ready)
        self.assertEqual(self.marker.read_text(),'8.1.0')
        link.host.quit.assert_called_once()
        self.assertFalse(updates.confirm_startup(self.root))

    def test_promotion_requires_host_and_editor(self):
        self.marker.unlink()
        self.trial()
        self.assertFalse(self.marker.exists())
        link=self.tick(False)
        self.assertTrue(link.ready)
        self.assertFalse(self.marker.exists())
        self.assertTrue((link.dir/'attached').is_file())
        (link.dir/'shown').touch()
        link.tick()
        self.assertEqual(self.marker.read_text(),self.v)
        self.assertFalse(updates.confirm_startup(self.root))
        link.host.quit.assert_not_called()

    def test_trial_times_out_without_first_paint_and_releases_host(self):
        self.trial()
        link=self.tick(False)
        link.deadline=0
        link.tick()
        self.assertEqual(self.marker.read_text(),'8.1.0')
        self.assertFalse(updates.confirm_startup(self.root))
        link.host.quit.assert_called_once()
        self.assertIsNone(link.host.editor)

    def test_trial_failure_releases_host_and_does_not_retry(self):
        self.trial()
        with patch.object(Path,'replace',side_effect=OSError('busy')):
            link=self.tick(False,shown=True)
        self.assertEqual(self.marker.read_text(),'8.1.0')
        self.assertFalse(updates.confirm_startup(self.root))
        link.host.quit.assert_called_once()

    def test_trial_quit_between_ready_and_shown(self):
        self.trial()
        link=self.tick(False)
        link.child.poll.return_value=1
        (link.dir/'shown').touch()
        link.tick()
        self.assertEqual(self.marker.read_text(),'8.1.0')
        self.assertFalse(updates.confirm_startup(self.root))
        link.host.quit.assert_called_once()

    def test_failed_process_start_retains_marker(self):
        self.spawn.side_effect=OSError('start failed')
        with self.assertRaises(OSError):updates.launch(self.root,self.v,trial=True)
        self.assertEqual(self.marker.read_text(),'8.1.0')

    def test_failed_promotion_preserves_marker(self):
        self.trial()
        with patch.object(Path,'replace',side_effect=OSError):
            with self.assertRaises(OSError):updates.confirm_startup(self.root)
        self.assertEqual(self.marker.read_text(),'8.1.0')
        self.assertFalse(list(self.marker.parent.glob('*.tmp')))

    def test_concurrent_change_not_overwritten(self):
        self.trial()
        self.marker.write_text('8.1.9','ascii')
        with self.assertRaises(ValueError):updates.confirm_startup(self.root)
        self.assertEqual(self.marker.read_text(),'8.1.9')

    def test_active_install_cannot_be_replaced(self):
        self.marker.write_text(self.v,'ascii')
        with self.assertRaises(ValueError):updates.stage(self.root,self.info)
        self.assertEqual(self.program.read_bytes(),b'previous')

    def test_failed_rename_restores_previous_staged_directory(self):
        rename=Path.rename
        def fail(source,target):
            if source.name=='new':raise PermissionError('locked')
            return rename(source,target)
        with patch.object(Path,'rename',fail):
            with self.assertRaises(PermissionError):updates.stage(self.root,self.info)
        self.assertEqual(self.program.read_bytes(),b'previous')
        self.assertEqual(self.marker.read_text(),'8.1.0')

    def test_restage_preserves_active_until_ready(self):
        updates.stage(self.root,self.info)
        self.assertEqual(self.program.read_bytes(),b'candidate')
        self.assertEqual(self.marker.read_text(),'8.1.0')
        self.trial()
        self.assertTrue(updates.confirm_startup(self.root))
        self.assertEqual(self.marker.read_text(),self.v)


class FirstPaint(unittest.TestCase):
    def test_trial_requires_an_actual_successful_paint(self):
        # Start Qt offscreen in a separate process without the input host.
        # The failing child widget throws during paint, after the top-level
        # paint handler has queued a success notification.
        code="""
import os,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import pad_profiles as pf,studio_schema,studio_window as ui,pad_updates
pf.ROOT=Path(sys.argv[2])
pf.CONFIG=pf.ROOT/'data'/'pad.json'
pf.save(studio_schema.migrate(pf.first_run(),True))
ipc=pf.CONFIG.parent/'editor-probe'
ipc.mkdir()
(ipc/'attached').touch()
bad=sys.argv[3]=='bad'
class Broken(ui.QWidget):
    def paintEvent(self,event):
        raise RuntimeError('test child paint')
class TestWindow(ui.Studio):
    def __init__(self,*a,**kw):
        super().__init__(*a,scan=False,**kw)
        if bad:self.setCentralWidget(Broken())
        ui.QTimer.singleShot(7000,lambda:ui.QApplication.instance().exit(3))
        ui.QTimer.singleShot(50,self.confirm)
    def confirm(self):
        if not (ipc/'shown').exists():
            ui.QTimer.singleShot(30,self.confirm)
            return
        (pf.CONFIG.parent/'active-version').write_text(pad_updates.VERSION,'ascii')
        ui.QTimer.singleShot(300,self.finish_test)
    def finish_test(self):
        ui.QApplication.instance().exit(0 if self.isEnabled() else 2)
ui.Studio=TestWindow
sys.argv=['studio','--studio',str(ipc),'__global__','--trial-editor']
sys.exit(ui.main())
"""
        for mode,expected in [('ok',0),('bad',1)]:
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as tmp:
                result=subprocess.run([sys.executable,'-E','-s','-X','utf8','-c',code,
                    str(Path(__file__).resolve().parents[1]/'source'),tmp,mode],
                    env=dict(os.environ,QT_QPA_PLATFORM='offscreen',LOCALAPPDATA=tmp),
                    timeout=30,capture_output=True)
                self.assertEqual(result.returncode,expected,result.stderr[-1000:])
                data=Path(tmp)/'data'
                self.assertTrue((data/'editor-probe'/'ready').exists())
                self.assertEqual((data/'editor-probe'/'shown').exists(),mode=='ok')
                if mode=='bad':
                    self.assertIn('test child paint',(data/'editor-errors.log').read_text('utf8'))
