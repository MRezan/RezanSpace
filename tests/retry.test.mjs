import test from 'node:test';
import assert from 'node:assert/strict';
import {requestWithRetry} from '../automation/retry.mjs';
const ok={status:()=>200,headers:()=>({})};
const options={sleep:async()=>{},report:()=>{}};
test('network timeout reconnects and returns the successful response',async()=>{
 let calls=0;assert.equal(await requestWithRetry(async()=>{if(++calls===1)throw Object.assign(new Error('timeout'),{name:'TimeoutError'});return ok;},options),ok);assert.equal(calls,2);
});
test('429 and 503 retry with bounded Retry-After and dispose responses',async()=>{
 const delays=[];let calls=0,disposed=0;
 await requestWithRetry(async()=>++calls<3?{status:()=>calls===1?429:503,headers:()=>({'retry-after':'900'}),dispose:async()=>{disposed++;}}:ok,{...options,sleep:async ms=>delays.push(ms)});
 assert.equal(calls,3);assert.equal(disposed,2);assert.deepEqual(delays,[30000,30000]);
});
test('authentication failures are returned immediately',async()=>{
 for(const status of [401,403,422]){let calls=0;const r=await requestWithRetry(async()=>{calls++;return {status:()=>status};},options);assert.equal(r.status(),status);assert.equal(calls,1);}
});
test('TLS failures and unknown application bugs are never retried',async()=>{
 for(const error of [new Error('SSL certificate verification failed'),new TypeError('invalid payload')]){
  let calls=0;await assert.rejects(requestWithRetry(async()=>{calls++;throw error;},options),e=>e===error);assert.equal(calls,1);
 }
});
test('persistent failure stops after four attempts',async()=>{
 let calls=0;await assert.rejects(requestWithRetry(async()=>{calls++;throw new Error('ECONNRESET');},options),/ECONNRESET/);assert.equal(calls,4);
});
test('initial hosting navigation retries transient network failure but not TLS',async()=>{
 const {navigationWithRetry}=await import('../automation/retry.mjs');let calls=0;
 assert.equal(await navigationWithRetry(async()=>{if(++calls===1)throw new Error('ECONNRESET');return 'ready';},options),'ready');
 assert.equal(calls,2);calls=0;
 await assert.rejects(navigationWithRetry(async()=>{calls++;throw new Error('ERR_CERT_AUTHORITY_INVALID');},options),/ERR_CERT/);assert.equal(calls,1);
});
