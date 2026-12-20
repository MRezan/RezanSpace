"""Regression for the Italian recovery: stale headings and rejected quote reuse."""
import copy
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import blog
from test_blog import article

class ScopedHeadingRepairTests(unittest.TestCase):
 def test_rejected_heading_is_replaced_and_wrong_quotes_do_not_enter_translation(self):
  original=article();outline=copy.deepcopy(original)
  outline['sections']=[{'heading':s['heading']} for s in original['sections']]
  outline['sections'][1]['heading']='WRONG REJECTED HEADING'
  outline['title']='WRONG TRANSLATED TITLE'
  manifest={'key':'heading-regression','category':'Science','sources':[{'id':1,'text':'Source evidence'}]}
  def respond(messages,schema,budget):
   if budget==1800:return copy.deepcopy(outline)
   if budget==300:return {'heading':'Corrected translated heading'}
   return {'paragraphs':copy.deepcopy(original['sections'][0]['paragraphs'])}
  reviews=[{'approved':False,'issues':'Heading and ingredient changed','failed_scopes':['section 2'],
   'scope_findings':{'section 2':'PRIVATE WRONG TRANSLATION QUOTES'}},{'approved':True,'issues':''}]
  with patch.object(blog,'request',side_effect=respond) as request,patch.object(blog,'review_article',side_effect=reviews),patch('langid.classify',return_value=('it',1)),patch('sys.stdout',new_callable=io.StringIO):
   result=blog.generate(manifest,'it',original)
  self.assertEqual(result['sections'][1]['heading'],'Corrected translated heading')
  for index in [0,2,3,4]:self.assertEqual(result['sections'][index]['heading'],outline['sections'][index]['heading'])
  repair_body=[c.args[0][-1]['content'] for c in request.call_args_list if c.args[2]==2000][-1]
  self.assertNotIn('PRIVATE WRONG TRANSLATION QUOTES',repair_body)
  self.assertNotIn('WRONG TRANSLATED TITLE',repair_body)
  self.assertNotIn('WRONG REJECTED HEADING',repair_body)
  self.assertIn(original['sections'][1]['heading'],repair_body)
  self.assertNotIn('Corrected translated heading',repair_body)
  heading_prompt=[c.args[0][-1]['content'] for c in request.call_args_list if c.args[2]==300][0]
  self.assertIn(original['sections'][1]['heading'],heading_prompt)
  self.assertNotIn('WRONG REJECTED HEADING',heading_prompt)

class CulinaryTerminologyTests(unittest.TestCase):
 def test_food_false_friends_are_explicit_and_do_not_apply_to_other_topics(self):
  for language in ['ja','vi']:
   terms=blog.translation_terminology('Food & Recipes',language)
   self.assertNotEqual(terms['turkey (poultry)'],terms['chicken (poultry)'])
   self.assertNotEqual(terms['refrigeration'],terms['freezing'])
   self.assertEqual(blog.translation_terminology('Travel',language),{})

class SentenceRepairTests(unittest.TestCase):
 def test_repair_translates_every_original_sentence_in_order(self):
  original=['Use turkey with Brie cheese. Refrigerate the cooked meat promptly.','Keep chicken and turkey distinct.']
  evidence={'original_section':{'heading':'Storage and ingredients','paragraphs':original},'sentence_aligned_repair':True}
  supplied=[]
  def translate(instructions,packet,language,index,schema):
   piece=packet['original_section']['paragraphs'][0];supplied.append(piece)
   return ['Traduzione completa: '+piece]
  with patch.object(blog,'generate_section_body',side_effect=translate),patch.object(blog,'validate_prose_language'):
   result=blog.generate_section('Translate faithfully',evidence,'it',0)
  self.assertEqual(supplied,['Use turkey with Brie cheese.','Refrigerate the cooked meat promptly.','Keep chicken and turkey distinct.'])
  for sentence in supplied:self.assertIn(sentence,' '.join(result))
