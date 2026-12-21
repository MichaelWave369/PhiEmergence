import {useEffect,useRef,useState} from 'react';
import type {ChangeEvent,FormEvent,KeyboardEvent,ReactNode} from 'react';
import {createRoot} from 'react-dom/client';
import {pillars,edges,isObject,label,validateRecord,parseBytes,MAX_BYTES,safeName} from './contract.ts';
import type {Destination,Preview,Receipt} from './contract.ts';
import {local} from './api.ts';
import type {Message} from './api.ts';
import './style.css';

type Evidence={receipt:Receipt;bytes:Uint8Array<ArrayBuffer>};
type Event={when:string;op:Message['op'];description:string};
const selectable=new Set<string>(['concordia','possibility','sanctuary','cycle']);
const seedParams:Record<Preview,Record<string,unknown>>={
 concordia:{choice:'accept'},possibility:{max_depth:3,max_candidates:12},sanctuary:{action:'run'},cycle:{seed:0}
};
const errorText=(e:unknown)=>e instanceof Error?e.message:'The local runner did not return a usable result.';
function Data({value,depth=0}:{value:unknown;depth?:number}):ReactNode{
 if(value===null||value===undefined)return <span className="quiet">Not supplied</span>;
 if(typeof value==='boolean')return <span className="tag">{String(value)}</span>;
 if(typeof value==='number'||typeof value==='string')return String(value);
 if(depth>=7)return <span className="quiet">See exact export for this nested value.</span>;
 if(Array.isArray(value)) {
  if(!value.length)return <span className="quiet">None reported</span>;
  return <><ol className="data-list">{value.slice(0,100).map((entry,i)=><li key={i}><Data depth={depth+1} value={entry}/></li>)}</ol>{value.length>100&&<p>Showing 100 of {value.length}. The exact export retains all entries.</p>}</>;
 }
 if(isObject(value)){
  const fields=Object.entries(value).slice(0,100);
  return fields.length?<dl className="facts">{fields.map(([k,v])=><div key={k}><dt>{label(k)}</dt><dd>{
   (depth>=1 || k==='archive') && v!==null && typeof v==='object'
    ? <details><summary>{Array.isArray(v)?v.length+' records':'Show fields'}</summary><Data value={v} depth={depth+1}/></details>
    : <Data value={v} depth={depth+1}/>
  }</dd></div>)}</dl>:<span className="quiet">No fields reported</span>;
 }
 return <span className="quiet">Unsupported value</span>;
}
function Graph({data}:{data:unknown}){
 const links=edges(data);
 return links.length?<section className="graph" aria-labelledby="edge-caption"><h3 id="edge-caption">Computed capability links</h3>
 <ul aria-label="Directed capability edges">{links.map((link,i)=><li key={i}><span>{link.from}</span><span><span aria-hidden="true">→ </span>{link.kind}</span><span>{link.to}</span></li>)}</ul></section>:null;
}
function Inventory({value}:{value:unknown}){
 if(!isObject(value)||!Array.isArray(value.repositories))return <Data value={value}/>;
 const repositories=value.repositories.filter(isObject);
 return <><p>Coverage: <strong>{isObject(value.coverage)?String(value.coverage.observed??'unknown')+' / '+String(value.coverage.requested??'unknown'):'Not supplied'}</strong> · Authority: <strong>{String(value.authority??'not supplied')}</strong></p>
 <div className="table-wrap" tabIndex={0} aria-label="Repository inventory table"><table><thead><tr><th scope="col">Repository</th><th scope="col">Observed status</th><th scope="col">Commit</th><th scope="col">License</th><th scope="col">Interface</th></tr></thead>
 <tbody>{repositories.slice(0,120).map((row,i)=><tr key={i}><th scope="row"><Data value={row.name}/></th><td><Data value={row.status}/></td><td><code><Data value={row.sha}/></code></td><td><Data value={row.license}/></td><td><Data value={row.interface}/></td></tr>)}</tbody></table></div>
 {!repositories.length&&<p>No repository records returned.</p>}</>;
}
function extractCounters(value:unknown, prefix='', depth=0):Record<string,unknown>{
 if(depth>=5||!isObject(value))return {};
 const out:Record<string,unknown>=Object.create(null);
 for(const [k,v] of Object.entries(value).slice(0,60)){
  const where=prefix?prefix+' / '+k:k;
  if(/budget|resource|consum|running_time|elapsed|cpu|memory|usage|steps|verification/i.test(k)&&(v!==null&&typeof v!=='object'||isObject(v)))out[where]=v;
  else if(Array.isArray(v)&&depth<4){
   for(let i=0;i<Math.min(v.length,12);i++)Object.assign(out,extractCounters(v[i],where+' '+(i+1),depth+1));
  }else Object.assign(out,extractCounters(v,where,depth+1));
  if(Object.keys(out).length>=30)break;
 }
 return out;
}
const domains:Record<string,string>={continuum:'3 · Existence',legacy:'3 · Existence',sanctuary:'3 · Existence',concordia:'6 · Connection',symbiosis:'6 · Connection',unison:'6 · Connection',emergence:'9 · Becoming',possibility:'9 · Becoming',wonder:'9 · Becoming'};
const visiblePillars=(n:number)=>pillars.filter(([k])=>Number(domains[k][0])<=n);
function CyclePanel({value}:{value:unknown}){
 if(!isObject(value)||!Array.isArray(value.lifecycle))return <Data value={value}/>;
 return <section aria-label="Nine-stage reference timeline"><h4>Executed stages</h4>
 <ol className="data-list">{value.lifecycle.filter(isObject).map((step,i)=><li key={i}><details><summary>{String(step.stage)} · {String(step.verification_status)}</summary><Data value={step}/></details></li>)}</ol>
 <h4>Resource and settlement summary</h4><Data value={value.metrics}/>
 <details><summary>Portable journal and next questions</summary><Data value={{archive:value.archive,questions:value.discovery_queue,archive_sha256:value.journal_export_sha256}}/></details></section>;
}
function App(){
 const [station,setStation]=useState<Destination>('concordia');
 const [ceiling,setCeiling]=useState(9);
 const [inventory,setInventory]=useState<unknown>();
 const [inventoryError,setInventoryError]=useState('');
 const [evidence,setEvidence]=useState<Partial<Record<Destination,Evidence>>>({});
 const [imported,setImported]=useState<Receipt>();
 const [params,setParams]=useState<Record<string,unknown>>(seedParams.concordia);
 const [status,setStatus]=useState('');
 const [error,setError]=useState('');
 const [waiting,setWaiting]=useState(false);
 const [events,setEvents]=useState<Event[]>([]);
 const lock=useRef(false);
 const tabs=useRef<Array<HTMLButtonElement|null>>([]);
 const refresh=()=>local('/api/inventory').then(r=>{setInventory(r.reply);setInventoryError('')}).catch(e=>setInventoryError(errorText(e)));
 useEffect(()=>{void refresh()},[]);
 const index=pillars.findIndex(x=>x[0]===station);
 const pillar=pillars[index];
 const visible=visiblePillars(ceiling);
 const current=evidence[station];
 const counters=current?extractCounters(current.receipt.body.result):{};
 function move(next:Destination){
  setStation(next);setError('');setStatus('');
  setParams(seedParams[next as Preview]??{});
 }
 function navigate(e:KeyboardEvent<HTMLButtonElement>,i:number){
  const next=e.key==='ArrowRight'?(i+1)%ceiling:e.key==='ArrowLeft'?(i+ceiling-1)%ceiling:e.key==='Home'?0:e.key==='End'?ceiling-1:-1;
  if(next<0)return;
  e.preventDefault();move(visible[next][0]);tabs.current[next]?.focus();
 }
 function changeCeiling(n:number){
  setCeiling(n);
  const shown=visiblePillars(n);
  if(station!=='cycle'&&!shown.some(([k])=>k===station))move(shown[0][0]);
 }
 function noted(op:Message['op'],description:string){
  setEvents(old=>[{when:new Date().toISOString(),op,description},...old].slice(0,60));
 }
 async function run(payload:Message){
  if(lock.current)return;
  lock.current=true;setWaiting(true);setError('');setStatus('');
  try{
   const response=await local('/api/experience',payload);
   if(payload.op==='replay'){
    setStatus('Local replay returned a verification result. Read the details before interpreting the outcome.');
    noted('replay','Replay returned');
    setReplayResult(response.reply);
   }else{
    const receipt=validateRecord(response.reply);
    if(receipt.body.pillar!==payload.pillar)throw Error('Response pillar does not match the requested station.');
    setEvidence(old=>({...old,[receipt.body.pillar]:{receipt,bytes:response.bytes}}));
    setStatus('Computed local evidence received.');
    noted(payload.op,receipt.body.pillar+' · '+receipt.sha256.slice(0,12));
   }
  }catch(e){const detail=errorText(e);setError(detail);noted(payload.op,detail)}
  finally{lock.current=false;setWaiting(false)}
 }
 const [replayResult,setReplayResult]=useState<unknown>();
 function preview(e:FormEvent){
  e.preventDefault();
  if(!selectable.has(station))return;
  try{
   for(const [key,max] of [['max_depth',6],['max_candidates',24],['seed',9999]] as const){
    const n=params[key];
    if(Object.hasOwn(params,key)&&(typeof n!=='number'||!Number.isSafeInteger(n)||n<(key==='seed'?0:1)||n>max))throw Error('Preview parameter out of range: '+label(key)+'.');
   }
   void run({op:'preview',pillar:station as Preview,params});
  }catch(e){setError(errorText(e))}
 }
 async function importFile(e:ChangeEvent<HTMLInputElement>){
  const file=e.target.files?.[0];e.target.value='';
  if(!file||lock.current)return;
  setError('');setReplayResult(undefined);
  try{
   if(file.size>Math.min(MAX_BYTES,239000))throw Error('Evidence exceeds the 239 KB local replay-file limit.');
   setImported(validateRecord(parseBytes(new Uint8Array(await file.arrayBuffer()))));
   setStatus('Receipt loaded locally. Replay has not run.');
  }catch(e){setImported(undefined);setError(errorText(e))}
 }
 function exportFile(){
  if(!current)return;
  const url=URL.createObjectURL(new Blob([current.bytes],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download=safeName(station);a.click();
  window.setTimeout(()=>URL.revokeObjectURL(url),30_000);
 }
 return <main>
  <header><div className="pill">PHI369 LABS <span> / </span> LOCAL RESEARCH</div>
  <h1>Infinite Becoming<span>ΦEmergence Observatory</span></h1>
  <p>Explore how independently governed systems can discover, preserve and verify new possibilities together.</p></header>
  <aside className="boundary"><strong>Authority stays local and explicit.</strong> These are bounded computational references, not external dispatch, real ANC settlement, public discovery claims, or permission to modify anything. An evidence digest is not authentication.</aside>
  <section className="workspace" aria-labelledby="station-heading">
   <div className="title"><h2 id="station-heading">Pillar stations</h2><div className="range" aria-label="3–6–9 architectural navigation">
    {[3,6,9].map(k=><button key={k} aria-pressed={ceiling===k} onClick={()=>changeCeiling(k)}>{k}<span className="sr-only"> pillars</span></button>)}
   </div></div>
   <p className="quiet">3 Existence · 6 add Connection · 9 add Becoming. Or run the complete emergence cycle.</p>
   <div role="tablist" aria-label="Pillar stations" className="tabs">
    {visible.map(([id,name,domain],i)=><button key={id} ref={e=>{tabs.current[i]=e}} role="tab" type="button"
     id={'tab-'+id} aria-controls="pillar-panel" aria-selected={station===id} tabIndex={station===id||(station==='cycle'&&i===0)?0:-1}
     onKeyDown={e=>navigate(e,i)} onClick={()=>move(id)}><span className="number">Φ0{pillars.findIndex(([k])=>k===id)+1} · {domain} · {domains[id]}</span>{name}</button>)}
   </div>
   <button className="cycle" type="button" aria-pressed={station==='cycle'} onClick={()=>move('cycle')}>Nine-stage emergence cycle</button>
   <div role={pillar?'tabpanel':undefined} aria-labelledby={pillar?'tab-'+pillar[0]:'cycle-heading'} id="pillar-panel" tabIndex={0} className="panel">
    <h3 id="cycle-heading">{pillar?pillar[1]+' · '+pillar[2]:'Complete emergence cycle'}</h3>
    <p>{pillar?pillar[3]:'Run the composed local reference components and inspect each stage and its evidence.'}</p>
    <div className="actions">
     <button type="button" className="primary" disabled={waiting} onClick={()=>void run({op:'demo',pillar:station})}>{waiting?'Running locally…':station==='cycle'?'Run reference cycle':'Run station demonstration'}</button>
     <button onClick={exportFile} disabled={!current}>Export exact evidence JSON</button>
    </div>
    {selectable.has(station)&&<details><summary>{station==='concordia'?'Preview collaboration proposal':station==='sanctuary'?'Preview protected workspace policy':station==='possibility'?'Explore candidate preview':'Preview a bounded cycle'}</summary>
     <p>Preview only. No agreement, workspace mutation, payment, or external execution is authorized here.</p>
     <form onSubmit={preview} className="preview">
      {station==='concordia'&&<label>Simulated consent decision<select value={String(params.choice)} disabled={waiting} onChange={e=>setParams({choice:e.target.value})}><option>accept</option><option>reject</option><option>expire</option></select></label>}
      {station==='sanctuary'&&<label>Workspace scenario<select value={String(params.action)} disabled={waiting} onChange={e=>setParams({action:e.target.value})}><option>run</option><option>cancel</option><option>exhaust</option></select></label>}
      {Object.entries(params).filter(([,value])=>typeof value==='number').map(([key,value])=><label key={key}>{label(key)}<input
       type="number" min={key==='seed'?0:1} max={key==='max_depth'?6:key==='max_candidates'?24:9999}
       step={1} required disabled={waiting} value={Number.isFinite(value)?Number(value):''}
       onChange={e=>setParams({...params,[key]:e.target.valueAsNumber})}/></label>)}
      <button disabled={waiting} type="submit">Compute preview</button></form></details>}
    <p role="status" aria-live="polite">{waiting?'Waiting for the localhost API…':status}</p>
    {error&&<p role="alert">{error}</p>}
    {current?<><p className="digest"><strong>Receipt SHA-256</strong> <code>{current.receipt.sha256}</code></p>
     {station==='emergence'&&<Graph data={current.receipt.body.result}/>}
     <div data-testid="station-evidence">{station==='cycle'?<CyclePanel value={current.receipt.body.result}/>:<Data value={current.receipt.body.result}/>}</div>
     <details><summary>Reported resource and verification counters</summary><p className="quiet">Only values emitted by this reference result. Configured budgets and model counters are not independently measured physical consumption.</p>
     {Object.keys(counters).length?<Data value={counters}/>:<p>No resource or verification counters supplied for this run.</p>}</details>
    </>:<p>No computed evidence for this station in this session.</p>}
   </div>
  </section>
  <section className="workspace" aria-labelledby="inventory"><div className="title"><h2 id="inventory">Repository inventory</h2>
  <button type="button" onClick={()=>void refresh()}>Refresh local inventory</button></div>
  <p className="quiet">Read-only backend evidence. A referenced repository or contract does not imply a working integration.</p>
  {inventoryError?<p role="status">{inventoryError}</p>:inventory===undefined?<p>Waiting for local inventory.</p>:<Inventory value={inventory}/>}</section>
  <section className="workspace" aria-labelledby="replay"><h2 id="replay">Evidence and replay</h2>
   <p>Import an evidence JSON to inspect its claimed identity without executing it. Replay is a separate, explicit local request.</p>
   <div className="actions"><label>Import result JSON <input type="file" accept=".json,application/json" onChange={importFile} disabled={waiting}/></label>
   <button type="button" disabled={!imported||waiting} onClick={()=>{if(imported)void run({op:'replay',record:imported})}}>Verify imported receipt</button></div>
   {imported&&<p className="digest">Imported: {imported.body.pillar} · <code>{imported.sha256}</code></p>}
   {replayResult!==undefined&&<div aria-label="Replay result"><Data value={replayResult}/></div>}
  </section>
  <section className="workspace" aria-labelledby="history"><h2 id="history">Session evidence and refusal history</h2>
   <p className="quiet">Local browser session only; exact exports preserve the backend response. Client timestamps are not backend provenance.</p>
   {events.length?<ol className="events">{events.map((e,i)=><li key={i}><time>{e.when}</time><b>{e.op}</b><span>{e.description}</span></li>)}</ol>:<p>No station requests made this session.</p>}
  </section>
  <footer>PHI369 LABS · Agreement without coercion. Discovery without fabrication.</footer>
 </main>
}
createRoot(document.getElementById('root')!).render(<App/>)
