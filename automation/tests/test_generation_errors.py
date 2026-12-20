"""Trusted runtime diagnostics survive the CLI's public error boundary."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'))
import blog
import qwen_cpu

class GenerationErrorTests(unittest.TestCase):
 def test_static_runtime_reason_is_preserved(self):
  with patch.object(qwen_cpu,'request_story',side_effect=qwen_cpu.StoryGenerationError('Qwen context budget exceeded; reduce recent-story context')):
   with self.assertRaisesRegex(blog.BlogError,'context budget exceeded'):
    blog.request([])
 def test_untrusted_exception_is_not_reclassified_as_public_diagnostic(self):
  with patch.object(qwen_cpu,'request_story',side_effect=RuntimeError('PRIVATE DRAFT')):
   with self.assertRaises(RuntimeError) as caught:blog.request([])
  self.assertNotIsInstance(caught.exception,blog.BlogError)
