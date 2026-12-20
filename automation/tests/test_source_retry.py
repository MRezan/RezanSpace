"""Source outages retry; TLS failures and disallowed redirects stay blocked."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock,patch
import requests
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import blog

class SourceRetryTests(unittest.TestCase):
 def test_transient_server_failure_closes_response_before_retry(self):
  unavailable=Mock(status_code=503);success=Mock(status_code=200)
  with patch('requests.get',side_effect=[unavailable,success]) as get,patch('time.sleep'):
   self.assertIs(blog.source_response('https://example.com'),success)
  unavailable.close.assert_called_once();self.assertEqual(get.call_count,2)
 def test_timeout_retries_are_bounded(self):
  with patch('requests.get',side_effect=requests.exceptions.Timeout) as get,patch('time.sleep'):
   with self.assertRaises(requests.exceptions.Timeout):blog.source_response('https://example.com')
  self.assertEqual(get.call_count,3)
 def test_tls_failure_is_never_retried(self):
  with patch('requests.get',side_effect=requests.exceptions.SSLError) as get,patch('time.sleep') as sleep:
   with self.assertRaises(requests.exceptions.SSLError):blog.source_response('https://example.com')
  get.assert_called_once();sleep.assert_not_called()
 def test_retry_does_not_allow_redirect_to_unapproved_host(self):
  redirect=Mock(status_code=302,is_redirect=True,headers={'Location':'https://unapproved.test/article'})
  with patch('requests.get',return_value=redirect) as get:
   with self.assertRaises(blog.BlogError):blog.fetch_source('https://example.com/feed',['example.com'])
  get.assert_called_once();redirect.close.assert_called_once()
