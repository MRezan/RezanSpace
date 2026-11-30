"""Real detector regression cases for run 46355900442 (travel, id)."""
import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import blog
import langid

INDONESIAN=('Perjalanan ke kota bersejarah: panduan untuk wisatawan. '
 'Pelajari sejarah, budaya, dan kehidupan masyarakat setempat sebelum merencanakan perjalanan Anda.')
MALAY=('Maklumat ini membantu pelancong merancang perjalanan mereka. Kerana jadual boleh berubah, '
 'pengunjung perlu menyemak maklumat terkini sebelum bertolak.')
ENGLISH='The museum preserves local history and culture. Visitors should check opening times before planning a journey.'


class LanguageAdjudicationTests(unittest.TestCase):
 def test_real_indonesian_false_positive_is_resolved_without_changing_text(self):
  self.assertEqual(langid.classify(INDONESIAN)[0],'ms')
  with contextlib.redirect_stdout(io.StringIO()) as output:
   blog.validate_prose_language(INDONESIAN,'id')
  self.assertIn('article_language_adjudication',output.getvalue())
  self.assertNotIn(INDONESIAN,output.getvalue())

 def test_actual_malay_body_is_still_rejected(self):
  self.assertEqual(langid.classify(MALAY)[0],'ms')
  with self.assertRaises(blog.SectionLanguageError):blog.validate_prose_language(MALAY,'id')

 def test_english_source_cannot_pass_as_indonesian(self):
  with self.assertRaises(blog.SectionLanguageError):blog.validate_prose_language(ENGLISH,'id')
  # Even if the first detector is mistaken, the second must retain English.
  with patch('langid.classify',return_value=('ms',0)),self.assertRaises(blog.SectionLanguageError):
   blog.validate_prose_language(ENGLISH,'id')

 def test_related_language_outline_deferral_does_not_disable_body_validation(self):
  blog.validate_prose_language(MALAY,'id',metadata=True)
  with self.assertRaises(blog.SectionLanguageError):blog.validate_prose_language(MALAY,'id')

 def test_other_wrong_outline_languages_are_not_deferred(self):
  with self.assertRaises(blog.SectionLanguageError):blog.validate_prose_language(ENGLISH,'id',metadata=True)

 def test_unrelated_locale_never_accepts_indonesian_or_malay(self):
  for text in [INDONESIAN,MALAY]:
   with self.assertRaises(blog.SectionLanguageError):blog.validate_prose_language(text,'fr',metadata=True)


if __name__=='__main__':unittest.main()
