import copy
from datetime import datetime,timezone
import unittest
from recovery_source import choose_source

class ScheduledRecoveryTests(unittest.TestCase):
 def setUp(self):
  self.repo='MRezan/RezanSpace';self.now=datetime(2026,12,1,tzinfo=timezone.utc)
  self.run={'id':123,'status':'completed','conclusion':'failure','head_repository':{'full_name':self.repo},'head_branch':'main','path':'.github/workflows/hourly-blog.yml','event':'schedule','created_at':'2026-11-30T00:00:00Z'}
 def select(self,runs):return choose_source(runs,self.repo,'999',self.now)
 def test_failed_batch_reuses_evidence(self):self.assertEqual(self.select([self.run]),'123')
 def test_success_stops_older_recovery(self):
  success={**self.run,'id':124,'conclusion':'success'};self.assertEqual(self.select([success,self.run]),'')
 def test_current_run_and_untrusted_sources_are_ignored(self):
  for fields in [{'id':999},{'head_branch':'fork'},{'event':'pull_request'},{'path':'.github/workflows/deploy.yml'},{'head_repository':{'full_name':'other/repo'}}]:
   self.assertEqual(self.select([{**self.run,**fields}]),'')
 def test_expired_evidence_starts_fresh(self):
  self.assertEqual(self.select([{**self.run,'created_at':'2026-11-01T00:00:00Z'}]),'')
