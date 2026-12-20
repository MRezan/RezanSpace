"""Regression cases from hourly run 46300522026; no model download required."""
import copy
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import blog


class TranslationLimitTests(unittest.TestCase):
 def test_each_original_paragraph_is_translated_exactly_once_in_order(self):
  original=['First evidence paragraph. '*15,'Second evidence paragraph. '*15]
  translated=['日本語の説明です。'*12,'二番目の説明です。'*12]
  with patch.object(blog,'request',side_effect=[{'paragraphs':[p]} for p in translated]) as request,patch('langid.classify',return_value=('ja',1)):
   result=blog.generate_section('Translate faithfully',{'original_section':{'heading':'Evidence','paragraphs':original}},'ja',0)
  self.assertEqual(result,translated)
  for index,call in enumerate(request.call_args_list):
   packet=json.loads(call.args[0][-1]['content'].split('\nWrite ONLY')[0])
   self.assertEqual(packet['original_section']['paragraphs'],[original[index]])
   self.assertEqual(packet['paragraph_position'],index+1)

 def test_expanded_translation_repartitions_without_dropping_text(self):
  paragraphs=['Eine belegte Aussage mit klaren Einschränkungen. '*40]*2
  schema=blog.translation_section_schema()
  result=blog.rebalance_paragraphs({'paragraphs':paragraphs},schema)
  from jsonschema import validate
  validate(result,schema)
  self.assertGreater(len(result['paragraphs']),3)
  self.assertEqual(' '.join(paragraphs).split(),' '.join(result['paragraphs']).split())

 def test_naturally_short_translation_does_not_need_padding(self):
  from jsonschema import validate,ValidationError
  body={'paragraphs':['これは根拠に基づく説明であり、研究の限界を示しています。'*3]}
  validate(body,blog.translation_section_schema())
  with self.assertRaises(ValidationError):validate(body,blog.SECTION_SCHEMA)

 def test_wrong_language_is_still_rejected(self):
  with patch('langid.classify',return_value=('en',1)),self.assertRaises(blog.SectionLanguageError):
   blog.validate_prose_language('An English paragraph remains English.','id')

 def test_outline_language_retry_does_not_consume_factual_revision(self):
  from test_blog import article
  original=article();outline=copy.deepcopy(original)
  outline['sections']=[{'heading':s['heading']} for s in original['sections']]
  reviews=0;checks=0
  def respond(messages,schema,budget):
   nonlocal reviews
   if budget==300:return {'heading':'Corrected source heading'}
   if budget==1800:return copy.deepcopy(outline)
   if budget==2000:return {'paragraphs':original['sections'][0]['paragraphs']}
   reviews+=1
   return {'approved':reviews>1,'issues':'Section 2 omitted the original caveat.' if reviews==1 else ''}
  def review(*args):
   nonlocal reviews
   reviews+=1
   return {'approved':reviews>1,'issues':'Section 2 omitted the original caveat.' if reviews==1 else '','failed_scopes':['section 2'] if reviews==1 else []}
  def language_check(text,language,**kwargs):
   nonlocal checks
   checks+=1
   if checks==1:raise blog.SectionLanguageError(language,'en')
  manifest={'key':'evidence','category':'Science','sources':[{'id':1,'text':'Evidence'}]}
  with patch.object(blog,'request',side_effect=respond),patch.object(blog,'review_article',side_effect=review),patch.object(blog,'validate_prose_language',side_effect=language_check),patch('sys.stdout',new_callable=io.StringIO):
   result=blog.generate(manifest,'fr',original)
  self.assertEqual(reviews,2)
  self.assertEqual(len(result['sections']),5)


class AdaptiveTokenTests(unittest.TestCase):
 def setUp(self):
  spec=importlib.util.spec_from_file_location('qwen_limits',ROOT/'vendor/qwen_cpu.py')
  self.adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.adapter)
  self.schema={'type':'object','properties':{'text':{'type':'string'}},'required':['text'],'additionalProperties':False}
  self.payload={'messages':[{'role':'user','content':'Private source evidence'}],'max_completion_tokens':2000,
   'response_format':{'json_schema':{'schema':self.schema}}}
 def response(self,finish,content):
  return {'choices':[{'finish_reason':finish,'message':{'content':content}}],'usage':{'completion_tokens':2000}}
 def test_truncation_expands_budget_and_never_logs_private_output(self):
  model=Mock();model.tokenize.return_value=[1]*10
  model.create_chat_completion.side_effect=[self.response('length','PRIVATE DRAFT'),self.response('length','PRIVATE DRAFT'),self.response('stop','{"text":"Complete translation"}')]
  with patch.object(self.adapter,'load_model',return_value=model),patch('sys.stdout',new_callable=io.StringIO) as output:
   self.adapter.request_story('chat/completions',copy.deepcopy(self.payload))
  self.assertEqual([c.kwargs['max_tokens'] for c in model.create_chat_completion.call_args_list],[2000,4000,6000])
  self.assertNotIn('PRIVATE DRAFT',output.getvalue());self.assertNotIn('Private source',output.getvalue())
 def test_invalid_complete_json_does_not_increase_budget(self):
  model=Mock();model.tokenize.return_value=[1]*10
  model.create_chat_completion.side_effect=[self.response('stop','invalid'),self.response('stop','{"text":"Valid"}')]
  with patch.object(self.adapter,'load_model',return_value=model),patch('sys.stdout',new_callable=io.StringIO):
   self.adapter.request_story('chat/completions',copy.deepcopy(self.payload))
  self.assertEqual([c.kwargs['max_tokens'] for c in model.create_chat_completion.call_args_list],[2000,2000])
 def test_expanded_budget_still_respects_context_limit(self):
  model=Mock();model.tokenize.return_value=[1]*10
  model.create_chat_completion.return_value=self.response('length','private')
  with patch.object(self.adapter,'load_model',return_value=model),patch.object(self.adapter,'CONTEXT_TOKENS',3000),patch('sys.stdout',new_callable=io.StringIO),self.assertRaisesRegex(self.adapter.StoryGenerationError,'context budget exceeded'):
   self.adapter.request_story('chat/completions',copy.deepcopy(self.payload))
  self.assertEqual(model.create_chat_completion.call_count,1)


if __name__=='__main__':unittest.main()
