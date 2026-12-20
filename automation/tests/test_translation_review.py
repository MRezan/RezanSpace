"""Regression coverage for false fidelity rejections in hourly run 46358150239."""
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import blog
from test_blog import article

APPROVAL={'approved':True,'issues':'','findings':[]}


class TranslationReviewTests(unittest.TestCase):
 def setUp(self):
  self.original=article();self.translated=copy.deepcopy(self.original)
  self.translated['sections'][1]['paragraphs']=['অনুবাদে মূল তথ্যটি বাদ পড়েছে।']
  self.manifest={'sources':[{'id':1,'text':'PRIVATE RAW SOURCE THAT MUST NOT ENTER A TRANSLATION REVIEW'}]}

 def test_review_uses_six_small_aligned_packets_without_raw_sources(self):
  with patch.object(blog,'request',return_value=APPROVAL) as request:
   self.assertTrue(blog.review_article(self.translated,self.manifest,self.original)['approved'])
  self.assertEqual(request.call_count,6)
  for call in request.call_args_list:
   packet=json.loads(call.args[0][1]['content'])
   self.assertEqual(set(packet),{'scope','original','translation'})
   self.assertNotIn('PRIVATE RAW SOURCE',json.dumps(call.args[0]))
   self.assertIn('Do not fact-check the original',call.args[0][0]['content'])
  self.assertEqual(json.loads(request.call_args_list[2].args[0][1]['content'])['original']['paragraphs'],self.original['sections'][1]['paragraphs'])

 def test_invented_original_quote_cannot_reject_a_translation(self):
  bad={'approved':False,'issues':'Invented allegation','findings':[{'kind':'changed_fact',
   'original_quote':'This text never existed in the original','translation_quote':self.translated['title']}]}
  with patch.object(blog,'request',side_effect=[bad]+[APPROVAL]*6) as request,patch('sys.stdout',new_callable=io.StringIO) as output:
   result=blog.review_article(self.translated,self.manifest,self.original)
  self.assertTrue(result['approved']);self.assertEqual(request.call_count,7)
  self.assertIn('original_quote_not_found',output.getvalue())
  self.assertNotIn('Invented allegation',output.getvalue())

 def test_retry_receives_rejected_verdict_and_exact_validation_location(self):
  bad={'approved':False,'issues':'Too long','findings':[{'kind':'omission',
   'original_quote':'x'*241,'translation_quote':''}]}
  with patch.object(blog,'request',side_effect=[bad]+[APPROVAL]*6) as request,patch('sys.stdout',new_callable=io.StringIO):
   self.assertTrue(blog.review_article(self.translated,self.manifest,self.original)['approved'])
  retry=request.call_args_list[1].args[0]
  self.assertEqual(retry[2]['role'],'assistant')
  self.assertEqual(json.loads(retry[2]['content']),bad)
  self.assertIn('findings/0/original_quote',retry[3]['content'])
  self.assertIn('240 characters',retry[3]['content'])

 def test_retry_grammar_only_allows_bounded_source_quotes(self):
  bad={'approved':False,'issues':'Invented','findings':[{'kind':'omission',
   'original_quote':'This never appeared','translation_quote':''}]}
  with patch.object(blog,'request',side_effect=[bad]+[APPROVAL]*6) as request,patch('sys.stdout',new_callable=io.StringIO):
   self.assertTrue(blog.review_article(self.translated,self.manifest,self.original)['approved'])
  schema=request.call_args_list[1].args[1]
  variants=schema['properties']['findings']['items']['oneOf']
  properties=next(v['properties'] for v in variants if v['properties']['kind']['const']=='changed_fact')
  for key,packet in [('original_quote',self.original),('translation_quote',self.translated)]:
   text=' '.join(packet[k] for k in ['title','excerpt','image_alt'])
   choices=properties[key+'_id']['enum']
   options=blog.review_quote_options(text)
   self.assertNotIn(0,choices)
   self.assertTrue(all(isinstance(i,int) and 0<i<len(options) for i in choices))
   self.assertTrue(all(len(options[i])<=240 and options[i] in text for i in choices))
  self.assertLess(len(json.dumps(schema)),3000)

 def test_retry_schema_requires_quotes_for_each_finding_kind(self):
  from jsonschema import validate,ValidationError
  bad={'approved':False,'issues':'Missing evidence','findings':[{'kind':'changed_fact',
   'original_quote':'Invented text','translation_quote':''}]}
  with patch.object(blog,'request',side_effect=[bad]+[APPROVAL]*6) as request,patch('sys.stdout',new_callable=io.StringIO):
   blog.review_article(self.translated,self.manifest,self.original)
  schema=request.call_args_list[1].args[1]
  invalid={'approved':False,'issues':'Missing evidence','findings':[{'kind':'changed_fact',
   'original_quote_id':0,'translation_quote_id':0}]}
  with self.assertRaises(ValidationError):validate(invalid,schema)
  self.assertIn('3.5',blog.review_quote_options('The recipe uses 3.5 cups of water.')[1])

 def test_constrained_retry_still_rejects_a_grounded_omission(self):
  bad={'approved':False,'issues':'Invented','findings':[{'kind':'omission',
   'original_quote':'This never appeared','translation_quote':''}]}
  quote=blog.review_quote_options(' '.join(self.original[k] for k in ['title','excerpt','image_alt']))[1]
  grounded={'approved':False,'issues':'A material fact was omitted','findings':[{'kind':'omission',
   'original_quote_id':1,'translation_quote_id':0}]}
  with patch.object(blog,'request',side_effect=[bad,grounded]+[APPROVAL]*5),patch('sys.stdout',new_callable=io.StringIO):
   result=blog.review_article(self.translated,self.manifest,self.original)
  self.assertFalse(result['approved']);self.assertEqual(result['failed_scopes'],['metadata'])
  self.assertIn(quote,result['issues'])

 def test_invalid_reference_id_cannot_escape_grounding_validation(self):
  bad={'approved':False,'issues':'Invented','findings':[{'kind':'omission',
   'original_quote':'Absent quote','translation_quote':''}]}
  invalid={'approved':False,'issues':'Out of bounds','findings':[{'kind':'omission',
   'original_quote_id':99999,'translation_quote_id':0}]}
  with patch.object(blog,'request',side_effect=[bad,invalid]+[APPROVAL]*6),patch('sys.stdout',new_callable=io.StringIO):
   self.assertTrue(blog.review_article(self.translated,self.manifest,self.original)['approved'])

 def test_equivalent_referenced_quotes_still_cannot_establish_a_changed_fact(self):
  bad={'approved':False,'issues':'Invented','findings':[{'kind':'omission',
   'original_quote':'Absent quote','translation_quote':''}]}
  identical={'approved':False,'issues':'Same text','findings':[{'kind':'changed_fact',
   'original_quote_id':1,'translation_quote_id':1}]}
  with patch.object(blog,'request',side_effect=[bad,identical]+[APPROVAL]*6),patch('sys.stdout',new_callable=io.StringIO) as output:
   self.assertTrue(blog.review_article(self.translated,self.manifest,self.original)['approved'])
  self.assertIn('unsupported_difference',output.getvalue())

 def test_long_quote_options_cover_text_without_inventing_words(self):
  text='A factual sentence. '+(' '.join('Grounded passage '+str(i) for i in range(40)))+'終わり。'
  choices=blog.review_quote_options(text)
  self.assertTrue(all(len(q)<=200 and q in text for q in choices))
  self.assertEqual(''.join(''.join(choices).split()),''.join(text.split()))

 def test_food_review_receives_trusted_ingredient_equivalences(self):
  manifest={**self.manifest,'category':'Food & Recipes'}
  with patch.object(blog,'request',return_value=APPROVAL) as request:
   self.assertTrue(blog.review_article(self.translated,manifest,self.original)['approved'])
  packet=json.loads(request.call_args_list[0].args[0][1]['content'])
  self.assertEqual(packet['terminology']['vi']['turkey (poultry)'],'thịt gà tây')
  self.assertEqual(packet['terminology']['ja']['turkey (poultry)'],'七面鳥の肉')
  self.assertEqual(packet['terminology']['it']['chicken (poultry)'],'pollo')

 def test_identical_quoted_values_are_not_a_changed_fact(self):
  bad={'approved':False,'issues':'Same title is different','findings':[{'kind':'changed_fact',
   'original_quote':self.original['title'],'translation_quote':self.translated['title']}]}
  with patch.object(blog,'request',side_effect=[bad]+[APPROVAL]*6),patch('sys.stdout',new_callable=io.StringIO):
   self.assertTrue(blog.review_article(self.translated,self.manifest,self.original)['approved'])

 def test_grounded_omission_still_rejects_and_identifies_its_section(self):
  rejection={'approved':False,'issues':'The original explanation was omitted.','findings':[{'kind':'omission',
   'original_quote':self.original['sections'][1]['paragraphs'][0][:120],'translation_quote':''}]}
  with patch.object(blog,'request',side_effect=[APPROVAL,APPROVAL,rejection,APPROVAL,APPROVAL,APPROVAL]):
   result=blog.review_article(self.translated,self.manifest,self.original)
  self.assertFalse(result['approved']);self.assertEqual(result['failed_scopes'],['section 2'])

 def test_repeated_invalid_review_keeps_draft_blocked(self):
  bad={'approved':False,'issues':'No anchored evidence','findings':[]}
  with patch.object(blog,'request',return_value=bad) as request,patch('sys.stdout',new_callable=io.StringIO),self.assertRaises(blog.ReviewResponseError):
   blog.review_article(self.translated,self.manifest,self.original)
  self.assertEqual(request.call_count,3)

 def test_rejected_section_recovery_preserves_other_four_sections(self):
  original=article();outline=copy.deepcopy(original)
  outline['sections']=[{'heading':s['heading']} for s in original['sections']]
  def respond(messages,schema,budget):
   if budget==300:return {'heading':'Corrected source heading'}
   if budget==1800:return copy.deepcopy(outline)
   return {'paragraphs':copy.deepcopy(original['sections'][0]['paragraphs'])}
  manifest={'key':'grounded','category':'Science','sources':[{'id':1,'text':'Evidence'}]}
  rejection={'approved':False,'issues':'Section 2 changed a fact.','failed_scopes':['section 2']}
  with tempfile.TemporaryDirectory() as directory:
   checkpoint=Path(directory)/'bn.progress.json'
   with patch.object(blog,'request',side_effect=respond),patch.object(blog,'review_article',return_value=rejection),patch('langid.classify',return_value=('bn',1)),patch('sys.stdout',new_callable=io.StringIO),self.assertRaises(blog.BlogError):
    blog.generate(manifest,'bn',original,checkpoint)
   saved=json.loads(checkpoint.read_text())
   self.assertTrue(all('paragraphs' in s for s in saved['rejected_article']['sections']))
   self.assertEqual([i for i,s in enumerate(saved['article']['sections']) if 'paragraphs' not in s],[1])
   with patch.object(blog,'request',side_effect=respond) as request,patch.object(blog,'review_article',return_value={'approved':True,'issues':''}),patch('langid.classify',return_value=('bn',1)):
    blog.generate(manifest,'bn',original,checkpoint)
   self.assertEqual([c.args[2] for c in request.call_args_list],[300,2000])


if __name__=='__main__':unittest.main()
