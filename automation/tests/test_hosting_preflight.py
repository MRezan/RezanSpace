import contextlib
import ftplib
import io
import ssl
import unittest
from unittest.mock import MagicMock,patch
from test_blog import deploy


class HostingPreflightTests(unittest.TestCase):
 def test_timeout_retries_with_a_fresh_verified_session(self):
  with patch.object(deploy,'config',return_value={}),patch.object(deploy,'ftp_session',side_effect=[TimeoutError(),MagicMock()]) as session,patch.object(deploy.time,'sleep') as sleep,contextlib.redirect_stdout(io.StringIO()):
   deploy.check_hosting()
  self.assertEqual(session.call_count,2);sleep.assert_called_once_with(5)

 def test_persistent_network_failure_is_bounded(self):
  with patch.object(deploy,'config',return_value={}),patch.object(deploy,'ftp_session',side_effect=TimeoutError()) as session,patch.object(deploy.time,'sleep') as sleep,contextlib.redirect_stdout(io.StringIO()),self.assertRaises(TimeoutError):
   deploy.check_hosting()
  self.assertEqual(session.call_count,3);self.assertEqual(sleep.call_count,2)

 def test_authentication_and_certificate_errors_are_not_retried(self):
  for error in [ftplib.error_perm('530 Login incorrect'),ssl.SSLCertVerificationError('certificate verification failed')]:
   with patch.object(deploy,'config',return_value={}),patch.object(deploy,'ftp_session',side_effect=error) as session,patch.object(deploy.time,'sleep') as sleep,self.assertRaises(type(error)):
    deploy.check_hosting()
   self.assertEqual(session.call_count,1);sleep.assert_not_called()


if __name__=='__main__':unittest.main()

class TransferRecoveryTests(unittest.TestCase):
 def test_transfer_reconnects_after_a_timeout(self):
  operation=MagicMock(side_effect=[TimeoutError(),42])
  with patch.object(deploy.time,'sleep'),contextlib.redirect_stdout(io.StringIO()):
   self.assertEqual(deploy.retry_transfer(operation,'upload'),42)
  self.assertEqual(operation.call_count,2)
 def test_transfer_retry_is_bounded(self):
  operation=MagicMock(side_effect=ConnectionResetError())
  with patch.object(deploy.time,'sleep'),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(ConnectionResetError):
   deploy.retry_transfer(operation,'upload')
  self.assertEqual(operation.call_count,4)
 def test_tls_and_authentication_never_retry_during_transfer(self):
  for error in [ssl.SSLCertVerificationError(),ftplib.error_perm('530 Login incorrect')]:
   operation=MagicMock(side_effect=error)
   with patch.object(deploy.time,'sleep') as sleep,self.assertRaises(type(error)):
    deploy.retry_transfer(operation,'upload')
   self.assertEqual(operation.call_count,1);sleep.assert_not_called()

class InterruptedDeploymentTests(unittest.TestCase):
 def test_reconnect_skips_successful_files_and_commits_manifest_last(self):
  import tempfile
  from pathlib import Path
  with tempfile.TemporaryDirectory() as directory:
   files=[]
   for name in ['a.js','b.js','sitemap.xml']:
    path=Path(directory)/name;path.write_text(name);files.append((path,name))
   calls=[];failed=False
   def upload(ftp,path,destination,directories):
    nonlocal failed
    calls.append(destination)
    if destination=='b.js' and not failed:failed=True;raise TimeoutError()
   events=[]
   with patch.object(deploy,'config',return_value={}),patch.object(deploy,'managed_files',return_value=files),patch.object(deploy,'ftp_session',return_value=MagicMock()),patch.object(deploy,'previous_hashes',return_value={}),patch.object(deploy,'progress_hashes',return_value={}),patch.object(deploy,'upload_file',side_effect=upload),patch.object(deploy,'write_json',side_effect=lambda ftp,name,value:events.append(name)),patch.object(deploy.time,'sleep'),contextlib.redirect_stdout(io.StringIO()):
    deploy.deploy()
   self.assertEqual(calls.count('a.js'),1);self.assertEqual(calls.count('b.js'),2)
   self.assertEqual(calls[-1],'sitemap.xml');self.assertEqual(events[-1],deploy.MANIFEST)
