"""A mirror outage may recover; exhausted installs must still fail CI."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT=Path(__file__).resolve().parents[1]/'install-browser.sh'

class BrowserInstallTests(unittest.TestCase):
 def run_install(self, failures):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder)
   (root/'npx').write_text('#!/bin/sh\nn=0\n[ ! -f "$COUNT" ] || n=$(cat "$COUNT")\nn=$((n+1))\necho "$n" > "$COUNT"\n[ "$n" -gt "$FAILURES" ] || exit 42\n')
   (root/'sleep').write_text('#!/bin/sh\nexit 0\n')
   for name in ['npx','sleep']:(root/name).chmod(0o755)
   result=subprocess.run(['bash',str(SCRIPT)],env={**os.environ,'PATH':folder+os.pathsep+os.environ['PATH'],
    'COUNT':str(root/'count'),'FAILURES':str(failures)},capture_output=True,text=True)
   return result,int((root/'count').read_text())
 def test_recovers_from_temporary_install_failure(self):
  result,count=self.run_install(1)
  self.assertEqual(result.returncode,0);self.assertEqual(count,2)
 def test_exhaustion_preserves_failure_status(self):
  result,count=self.run_install(10)
  self.assertEqual(result.returncode,42);self.assertEqual(count,3)
  self.assertIn('::error::',result.stderr)
