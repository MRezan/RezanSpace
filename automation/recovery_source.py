"""Select the latest interrupted hourly batch instead of starting it over."""
import json
import os
import re
import time
from datetime import datetime,timezone
from urllib.error import HTTPError,URLError
from urllib.request import Request,urlopen


def choose_source(runs,repository,current_run,now=None):
 now=now or datetime.now(timezone.utc)
 for run in runs:
  if str(run['id'])==str(current_run) or run.get('status')!='completed':continue
  if run.get('head_repository',{}).get('full_name')!=repository or run.get('head_branch')!='main':continue
  if run.get('path','').split('@')[0]!='.github/workflows/hourly-blog.yml':continue
  if run.get('event') not in {'schedule','push','workflow_dispatch'}:continue
  # Stop at the most recent trustworthy completion: never revive older failures
  # once a later batch succeeded, or when its seven-day evidence has expired.
  if run.get('conclusion') not in {'failure','cancelled'}:return ''
  created=datetime.fromisoformat(run['created_at'].replace('Z','+00:00'))
  if (now-created).total_seconds()>6*86400:return ''
  return str(run['id'])
 return ''


def main():
 repository=os.environ['GITHUB_REPOSITORY']
 if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repository):raise ValueError('Invalid repository')
 def get(path):
  request=Request('https://api.github.com/repos/'+repository+path,headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json'})
  for attempt in range(3):
   try:
    with urlopen(request,timeout=30) as response:return json.load(response)
   except HTTPError as error:
    if error.code not in {429,500,502,503,504} or attempt==2:raise
   except (URLError,TimeoutError):
    if attempt==2:raise
   time.sleep(2*(attempt+1))
 runs=get('/actions/workflows/hourly-blog.yml/runs?branch=main&per_page=30')['workflow_runs']
 source=''
 while runs:
  candidate=choose_source(runs,repository,os.environ['GITHUB_RUN_ID'])
  if not candidate:break
  retained=False
  for page in range(1,11):
   artifacts=get('/actions/runs/'+candidate+'/artifacts?per_page=100&page='+str(page))['artifacts']
   if any(a['name']=='batch-plan' and not a.get('expired') for a in artifacts):retained=True;break
   if len(artifacts)<100:break
  if retained:source=candidate;break
  runs=[run for run in runs if str(run['id'])!=candidate]
 with open(os.environ['GITHUB_OUTPUT'],'a') as output:output.write('run_id='+source+'\n')
 print('Recovering retained work from run '+source if source else 'No retained interrupted batch; selecting fresh evidence.')

if __name__=='__main__':main()
