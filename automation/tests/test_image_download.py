"""Hub throttling retries without retrying authentication or loading errors."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock,patch
import requests
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'))
import image_cpu

class ImageDownloadTests(unittest.TestCase):
 def test_wrapped_rate_limit_retries(self):
  root=requests.HTTPError(response=Mock(status_code=429))
  wrapped=OSError('Hub unavailable');wrapped.__cause__=root
  pipeline=object();factory=Mock(side_effect=[wrapped,pipeline])
  with patch('time.sleep'):
   self.assertIs(image_cpu.load_pipeline(factory,'model','pinned','float32'),pipeline)
  self.assertEqual(factory.call_count,2)
  self.assertFalse(factory.call_args.kwargs['trust_remote_code'])
 def test_authentication_failure_is_not_retried(self):
  factory=Mock(side_effect=requests.HTTPError(response=Mock(status_code=403)))
  with self.assertRaises(requests.HTTPError):image_cpu.load_pipeline(factory,'model','pinned','float32')
  factory.assert_called_once()
 def test_persistent_outage_still_fails(self):
  factory=Mock(side_effect=requests.exceptions.Timeout)
  with patch('time.sleep'),self.assertRaises(requests.exceptions.Timeout):
   image_cpu.load_pipeline(factory,'model','pinned','float32')
  self.assertEqual(factory.call_count,3)
