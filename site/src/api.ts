import {MAX_BYTES,parseBytes,isObject} from './contract.ts';
import type {Destination,Preview,Receipt} from './contract.ts';
export type Message={op:'demo';pillar:Destination}|{op:'preview';pillar:Preview;params:Record<string,unknown>}|{op:'replay';record:Receipt};
export async function local(endpoint:'/api/experience'|'/api/inventory',payload?:Message){
 const response=await fetch(endpoint,{method:payload?'POST':'GET',credentials:'omit',redirect:'error',cache:'no-store',signal:AbortSignal.timeout(25_000),
 ...(payload?{headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}:{})});
 if(!response.headers.get('content-type')?.includes('application/json')||!response.body) throw Error('Open this observatory from the local Python server.');
 const reader=response.body.getReader();let size=0;const parts:Uint8Array[]=[];
 try{
  for(;;){
   const chunk=await reader.read();if(chunk.done)break;size+=chunk.value.length;
   if(size>MAX_BYTES)throw Error('The response exceeds the local display limit.');
   parts.push(chunk.value);
  }
 }catch(e){await reader.cancel().catch(()=>undefined);throw e}finally{reader.releaseLock()}
 const bytes=new Uint8Array(size);let offset=0;
 for(const chunk of parts){bytes.set(chunk,offset);offset+=chunk.length}
 const reply=parseBytes(bytes);
 if(!response.ok){
  const reason=isObject(reply)?reply.code??reply.error??reply.reason:undefined;
  throw Error('Local runner refused (HTTP '+response.status+').'+(typeof reason==='string'?' '+reason.slice(0,350):''));
 }
 return {reply,bytes};
}
