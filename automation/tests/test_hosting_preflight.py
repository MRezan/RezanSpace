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
