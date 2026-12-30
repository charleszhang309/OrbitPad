from pathlib import Path
import json,sys,tempfile,time,unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import kine_service as k,kine_event as e,hid
class Checks(unittest.TestCase):
 def test_private(self):
  r=e.clean(dict(session_id='secret',turn_id='priv',hook_event_name='Stop',prompt='secret',last_assistant_message='secret'))
  self.assertNotIn('secret',json.dumps(r))
  self.assertIsNone(e.clean(dict(agent_id='sub',session_id='a',hook_event_name='Stop')))
 def test_session(self):
  s=k.Sessions()
  def go(event,state,sid='a',t='1',failed=False):
   s.accept(dict(event=event,session=sid,turn=t,at=100,failed=failed),100)
   self.assertEqual(s.state(100),state)
  go('UserPromptSubmit','running')
  go('PermissionRequest','waiting')
  go('UserPromptSubmit','waiting','b')
  go('Stop','waiting','b')
  go('PostToolUse','running')
  go('Stop','done')
  go('PreToolUse','done')
  self.assertEqual(s.state(106),'idle')
  go('UserPromptSubmit','running',t='2')
  go('Stop','running',t='1')
  go('Interrupt','idle',t='2')
  go('UserPromptSubmit','running',t='3')
  go('Stop','error',t='3',failed=True)
 def test_device(self):
  class D:
   def open_path(self,path):self.v=k.BASELINE.copy()
   def close(self):pass
  def exchange(d,p):
   if p==[1]:return bytes([1,0,12])
   self.assertEqual(p[1],2)
   if p[0]==7:
    self.assertIn(p[2],(4,1,2))
    d.v[p[2]]=tuple(p[3:])
    return bytes(p)
   self.assertEqual(p[0],8)
   return bytes(p)+bytes(d.v[p[2]])
  with patch.object(hid,'device',D),patch.object(k,'audit'),patch.object(k,'check_controller'),patch.object(k.hw,'exchange',exchange):
   for name in ['idle','running','done','waiting','error','restore']:
    self.assertEqual(k.apply(b'x',name,None)[3],(2,))
   with patch.object(k,'snapshot',return_value={}):
    with self.assertRaises(ValueError):k.apply(b'x','done',None)
 def test_stale(self):
  s=k.Sessions()
  s.accept(dict(event='UserPromptSubmit',session='a',turn='1',at=100),145)
  self.assertEqual(s.state(145),'idle')
 def test_question(self):
  s=k.Sessions()
  for name,tool,state in [('PostToolUse','request_user_input_async','waiting'),('PreToolUse','Bash','waiting'),('UserPromptSubmit','','running')]:
   r=e.clean(dict(session_id='a',turn_id='t',hook_event_name=name,tool_name=tool))
   s.accept(r,time.time())
   self.assertEqual(s.state(time.time()),state)
if __name__=='__main__':unittest.main(verbosity=2)
