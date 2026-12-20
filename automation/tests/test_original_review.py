import copy
import io
import json
import unittest
from unittest.mock import patch
from test_blog import blog,article

APPROVAL={'approved':True,'issues':'','findings':[]}
class OriginalReviewTests(unittest.TestCase):
 def setUp(self):
  self.article=article()
  self.manifest={'sources':[{'id':1,'title':'Contemporary source','text':'The lab reported a measured 15% improvement.'}]}
 def test_scoped_review_uses_current_sources_as_authority(self):
  with patch.object(blog,'request',return_value=APPROVAL) as request:
   self.assertTrue(blog.review_article(self.article,self.manifest,None)['approved'])
  self.assertEqual(request.call_count,6)
  for call in request.call_args_list:
   self.assertIn('Sources are authoritative',call.args[0][0]['content'])
   packet=json.loads(call.args[0][1]['content']);self.assertIn('sources',packet)
   self.assertNotIn('sections',packet['draft'])
 def test_nonexistent_claim_cannot_poison_revision_feedback(self):
  invalid={'approved':False,'issues':'Invented denial','findings':[{'kind':'unsupported','claim_quote':'Absent claim','source_quote':''}]}
  with patch.object(blog,'request',side_effect=[invalid]+[APPROVAL]*6),patch('sys.stdout',new_callable=io.StringIO):
   self.assertTrue(blog.review_article(self.article,self.manifest,None)['approved'])
 def test_explicit_source_fact_cannot_be_called_absent(self):
  claim=self.manifest['sources'][0]['text'];self.article['sections'][0]['paragraphs']=[claim]
  invalid={'approved':False,'issues':'This was not reported','findings':[{'kind':'unsupported','claim_quote':claim,'source_quote':''}]}
  with patch.object(blog,'request',side_effect=[APPROVAL,invalid]+[APPROVAL]*5),patch('sys.stdout',new_callable=io.StringIO) as output:
   self.assertTrue(blog.review_article(self.article,self.manifest,None)['approved'])
  self.assertIn('claim_present_in_source',output.getvalue())
 def test_real_unsupported_claim_still_blocks_only_its_scope(self):
  claim='The lab guarantees a 99% improvement.';self.article['sections'][2]['paragraphs']=[claim]
  bad={'approved':False,'issues':'Invented guarantee','findings':[{'kind':'unsupported','claim_quote':claim,'source_quote':''}]}
  with patch.object(blog,'request',side_effect=[APPROVAL]*3+[bad]+[APPROVAL]*2):
   result=blog.review_article(self.article,self.manifest,None)
  self.assertFalse(result['approved']);self.assertEqual(result['failed_scopes'],['section 3'])
 def test_invented_source_quote_does_not_reject(self):
  bad={'approved':False,'issues':'Changed fact','findings':[{'kind':'contradiction','claim_quote':self.article['title'],'source_quote':'Never reported this'}]}
  with patch.object(blog,'request',side_effect=[bad]+[APPROVAL]*6),patch('sys.stdout',new_callable=io.StringIO):
   self.assertTrue(blog.review_article(self.article,self.manifest,None)['approved'])
 def test_invalid_reviewer_output_retains_blocked_draft(self):
  with patch.object(blog,'request',return_value={'approved':False,'issues':'Unanchored','findings':[]}),patch('sys.stdout',new_callable=io.StringIO),self.assertRaises(blog.ReviewResponseError):
   blog.review_article(self.article,self.manifest,None)

class ScopedOriginalRepairTests(unittest.TestCase):
 def test_only_rejected_original_section_is_regenerated(self):
  original=article();outline=copy.deepcopy(original);outline['sections']=[{'heading':s['heading']} for s in original['sections']]
  manifest={'key':'original-repair','category':'Science','sources':[{'id':1,'text':'Current evidence'}]}
  def response(messages,schema,budget):
   if budget==300:return {'heading':'Corrected source heading'}
   return copy.deepcopy(outline) if budget==1800 else {'paragraphs':original['sections'][0]['paragraphs']}
  reviews=[{'approved':False,'issues':'section 3 changed a fact','failed_scopes':['section 3'],'scope_findings':{'section 3':'Recheck the source fact.'}}, {'approved':True,'issues':''}]
  with patch.object(blog,'request',side_effect=response) as request,patch.object(blog,'review_article',side_effect=reviews),patch('langid.classify',return_value=('en',1)),patch('sys.stdout',new_callable=io.StringIO):
   result=blog.generate(manifest,'en')
  self.assertEqual(result['sections'][2]['heading'],'Corrected source heading')
  self.assertEqual(sum(c.args[2]==1800 for c in request.call_args_list),1)
  self.assertEqual(sum(c.args[2]==2000 for c in request.call_args_list),6)
  body=[c.args[0][-1]['content'] for c in request.call_args_list if c.args[2]==2000]
  self.assertNotIn('Recheck the source fact.',body[0]);self.assertIn('Recheck the source fact.',body[-1])
