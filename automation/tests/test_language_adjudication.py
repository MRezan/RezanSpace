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
import resume_batch

INDONESIAN=('Perjalanan ke kota bersejarah: panduan untuk wisatawan. '
 'Pelajari sejarah, budaya, dan kehidupan masyarakat setempat sebelum merencanakan perjalanan Anda.')
MALAY=('Maklumat ini membantu pelancong merancang perjalanan mereka. Kerana jadual boleh berubah, '
 'pengunjung perlu menyemak maklumat terkini sebelum bertolak.')
ENGLISH='The museum preserves local history and culture. Visitors should check opening times before planning a journey.'


class LanguageAdjudicationTests(unittest.TestCase):
 def test_recovery_runs_failed_category_first_without_omitting_any_category(self):
  topics=[topic['slug'] for topic in resume_batch.TOPICS]
  actual=resume_batch.prioritize_failed_topics([
   {'name':'generation (travel, id)','conclusion':'failure'},
   {'name':'generation (travel, bn)','conclusion':'failure'},
   {'name':'generation (unknown, id)','conclusion':'failure'},
   {'name':'generation (technology, es)','conclusion':'success'}])
  self.assertEqual(actual[0],'travel')
  self.assertEqual(actual[1:],[topic for topic in topics if topic!='travel'])
  self.assertEqual(len(actual),len(set(actual)))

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

class TranslationContextTests(unittest.TestCase):
 def test_ambiguous_fragment_is_deferred_but_complete_section_must_pass(self):
  with patch('langid.classify',return_value=('ms',1)):
   blog.validate_prose_language(MALAY,'id',fragment=True)
   with self.assertRaises(blog.SectionLanguageError):blog.validate_prose_language(MALAY,'id')
 def test_english_fragment_is_never_deferred(self):
  with self.assertRaises(blog.SectionLanguageError):blog.validate_prose_language(ENGLISH,'id',fragment=True)
 def test_fragment_ambiguity_does_not_repeat_valid_translation(self):
  import copy
  from test_blog import article
  original=copy.deepcopy(article()['sections'][0]);original['paragraphs']=['first paragraph','second paragraph']
  with patch.object(blog,'request',return_value={'paragraphs':[INDONESIAN]} ) as request,patch('langid.classify',return_value=('ms',1)),contextlib.redirect_stdout(io.StringIO()):
   result=blog.generate_section('Translate faithfully',{'original_section':original},'id',0)
  self.assertEqual(result,[INDONESIAN]*2);self.assertEqual(request.call_count,2)
 def test_actual_wrong_complete_section_has_bounded_retries(self):
  from test_blog import article
  with patch.object(blog,'request',return_value={'paragraphs':[MALAY]} ) as request,patch('langid.classify',return_value=('ms',1)),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(blog.SectionLanguageError):
   blog.generate_section('Translate faithfully',{'original_section':article()['sections'][0]},'id',0)
  self.assertEqual(request.call_count,3)
