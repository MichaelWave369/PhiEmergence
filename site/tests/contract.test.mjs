import {test} from 'node:test';
import assert from 'node:assert/strict';
import {MAX_BYTES,edges,parseBytes,pillars,validateRecord} from '../src/contract.ts';
import {local} from '../src/api.ts';
const sha256='a'.repeat(64), specimen={body:{pillar:'concordia',result:{decision:'synthetic'}},sha256};
test('nine unique pillar stations and strict receipt shape',()=>{
 assert.equal(new Set(pillars.map(x=>x[0])).size,9);
 assert.equal(validateRecord(specimen),specimen);
 for(const invalid of [null,{...specimen,sha256:'short'},{...specimen,body:{pillar:'foreign',result:0}},{...specimen,body:{pillar:'cycle'}}])assert.throws(()=>validateRecord(invalid));
});
test('input is bounded, rejects malformed JSON and UTF-8',()=>{
 assert.deepEqual(parseBytes(new TextEncoder().encode(' {"x":3} ')),{x:3});
 for(const invalid of [new Uint8Array(MAX_BYTES+1),Uint8Array.of(0xff),Uint8Array.of(0)])assert.throws(()=>parseBytes(invalid));
});
test('graph draws only explicit links with safe identities',()=>{
 assert.deepEqual(edges({graph:{edges:[{from:'A',to:'B',kind:'capability'},{from:'A'},{from:'B',to:42}]}}),[{from:'A',to:'B',kind:'capability'}]);
 assert.deepEqual(edges({graph:{nodes:[{id:'A'},{id:'B'}]}}),[]);
});
test('same-origin API posts the exact preview payload and preserves wire bytes',async t=>{
 const text='  '+JSON.stringify(specimen)+'\n', calls=[];
 t.mock.method(globalThis,'fetch',async(url,params)=>{calls.push([url,params]);return new Response(text,{headers:{'content-type':'application/json'}})});
 const request={op:'preview',pillar:'concordia',params:{choice:'reject'}};
 const {reply,bytes}=await local('/api/experience',request);
 assert.deepEqual(reply,specimen);
 assert.equal(new TextDecoder().decode(bytes),text);
 assert.equal(calls[0][0],'/api/experience');
 assert.equal(calls[0][1].credentials,'omit');
 assert.equal(calls[0][1].redirect,'error');
 assert.deepEqual(JSON.parse(calls[0][1].body),request);
});
test('non-JSON or refusal is not evidence',async t=>{
 const spy=t.mock.method(globalThis,'fetch',async()=>new Response('<html>Oops</html>'));
 await assert.rejects(local('/api/inventory'),/local Python server/);
 spy.mock.mockImplementation(async()=>new Response('{"code":"invalid_preview"}',{status:422,headers:{'content-type':'application/json'}}));
 await assert.rejects(local('/api/experience',{op:'demo',pillar:'wonder'}),/422.*invalid_preview/);
});
