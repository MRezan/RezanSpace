/** Bounded retries for transient transport/hosting failures; never retry auth or TLS errors. */
export function transientRequestError(error){
 const text=String(error?.message||'');
 if(/certificate|ERR_CERT|SSL|TLS|self.signed/i.test(text))return false;
 return error?.name==='TimeoutError'||/ETIMEDOUT|ECONNRESET|ECONNREFUSED|EAI_AGAIN|ENETUNREACH|EPIPE|socket hang up|Timeout .*exceeded|Request timed out/i.test(text);
}
export async function requestWithRetry(fetch,{attempts=4,sleep=ms=>new Promise(r=>setTimeout(r,ms)),report=console.warn}={}){
 for(let attempt=0;attempt<attempts;attempt++){
  let response;
  try{response=await fetch();}
  catch(error){
   if(!transientRequestError(error)||attempt===attempts-1)throw error;
   report(`Publishing transport retry ${attempt+2}/${attempts} (${error.name||'Error'})`);
   await sleep(2000*(attempt+1));continue;
  }
  if(response.status()!==429&&response.status()<500)return response;
  if(attempt===attempts-1)return response;
  const seconds=Number(response.headers()['retry-after']);
  const delay=Number.isFinite(seconds)&&seconds>0?Math.min(seconds*1000,30000):2000*(attempt+1);
  report(`Publishing HTTP retry ${attempt+2}/${attempts} (${response.status()})`);
  await response.dispose?.();await sleep(delay);
 }
}
export async function navigationWithRetry(navigate,{attempts=3,sleep=ms=>new Promise(r=>setTimeout(r,ms)),report=console.warn}={}){
 for(let attempt=0;attempt<attempts;attempt++){
  try{return await navigate();}
  catch(error){
   if(!transientRequestError(error)||attempt===attempts-1)throw error;
   report(`Hosting navigation retry ${attempt+2}/${attempts} (${error.name||'Error'})`);
   await sleep(2000*(attempt+1));
  }
 }
}
