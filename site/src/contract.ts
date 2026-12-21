export const pillars=[
 ['concordia','Concordia','Cooperation','Proposals, consent and agreement receipts'],
 ['emergence','Emergence','Discovery','Capability graph and candidate connections'],
 ['continuum','Continuum','Preservation','Knowledge bundles and provenance'],
 ['symbiosis','Symbiosis','Development','Contributions, verification and simulated ANC'],
 ['legacy','Legacy','History','Discoveries and corrections'],
 ['possibility','Possibility','Exploration','Bounded combinatorial candidates'],
 ['sanctuary','Sanctuary','Sovereignty','Protected workspace and refusals'],
 ['unison','Unison','Integration','Local contract and permission boundaries'],
 ['wonder','Wonder','Curiosity','Question queue and experiment evidence']
] as const;
export type Pillar=typeof pillars[number][0];
export type Destination=Pillar|'cycle';
export type Preview='concordia'|'possibility'|'sanctuary'|'cycle';
export type ObjectValue=Record<string,unknown>;
export type Receipt={body:{pillar:Destination;result:unknown};sha256:string};
export const MAX_BYTES=2_000_000;
export const isObject=(x:unknown):x is ObjectValue=>typeof x==='object'&&x!==null&&!Array.isArray(x);
export function validateRecord(x:unknown):Receipt{
 const body=isObject(x)?x.body:undefined;
 if(!isObject(x)||!isObject(body)||!Object.hasOwn(body,'result')||!(body.pillar==='cycle'||pillars.some(p=>p[0]===body.pillar))||
  typeof x.sha256!=='string'||!/^[a-f0-9]{64}$/i.test(x.sha256))throw Error('This is not a recognized observatory receipt.');
 return x as Receipt;
}
export function parseBytes(bytes:Uint8Array):unknown{
 if(bytes.length>MAX_BYTES)throw Error('Evidence exceeds the local display limit.');
 try{return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes))}catch{throw Error('Evidence is not valid UTF-8 JSON.')}
}
export function label(s:string){return s.replace(/[_-]/g,' ').replace(/^./,x=>x.toUpperCase())}
export function edges(x:unknown,depth=0):{from:string;to:string;kind:string}[]{
 if(depth>=6||!isObject(x))return [];
 for(const [key,v] of Object.entries(x)){
  if(/edges|connections|links/i.test(key)&&Array.isArray(v)){
   const found=v.slice(0,120).flatMap(item=>{
    if(!isObject(item))return [];
    const from=item.from??item.source??item.producer??item.left;
    const to=item.to??item.target??item.consumer??item.right;
    const kind=item.kind??item.relationship??item.schema??item.capability;
    return typeof from==='string'&&typeof to==='string'?[{from,to,kind:typeof kind==='string'?kind:'computed link'}]:[];
   });
   if(found.length)return found;
  }
  const nested=edges(v,depth+1);if(nested.length)return nested;
 }
 return [];
}
export function safeName(s:Destination){return 'phiemergence-'+s+'.json'}
