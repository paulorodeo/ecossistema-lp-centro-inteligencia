import type { Database,Query,Row } from './database.ts';
import { evidenceSchema,validateEvent,requiredKinds,assertPublicText,dimensions } from './model.ts';
import {editorialModules,project,decisions,risks} from './project-catalog.ts';
import {novemberDeliveries} from './november-deliveries.ts';
import type { EventInput,EvidenceInput,Audience } from './model.ts';

export class DomainError extends Error {status:number;constructor(status:number,message:string){super(message);this.status=status;}}
const now=()=>new Date().toISOString();
export async function digest(value:unknown){const bytes=new TextEncoder().encode(JSON.stringify(value));return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');}
function audit(actor:string,action:string,subject:string,details:unknown):Query{return {sql:'INSERT INTO audit(id,occurred_at,actor,action,subject_id,details) VALUES(?,?,?,?,?,?)',params:[crypto.randomUUID(),now(),actor,action,subject,JSON.stringify(details)]};}
export class Store {
 db:Database;constructor(db:Database){this.db=db;}
 async addEvidence(raw:unknown,actor:string){
  const e=evidenceSchema.parse(raw),stamp=now();
  const pairs:Record<string,string>={document:'sha256_local',artifact:'sha256_local',test_report:'test_report',acceptance:'manual_acceptance',deployment_receipt:'deployment_receipt',validation_report:'validation_report'};
  if(pairs[e.kind]!==e.method)throw new DomainError(422,'Método de verificação incompatível');
  if(e.visibility==='public')assertPublicText(e.title);
  const old=await this.db.all('SELECT * FROM evidence WHERE id=?',[e.id]);
  if(old.length){if(old[0].sha256!==e.sha256||old[0].module_id!==e.moduleId||old[0].kind!==e.kind||old[0].dimension!==e.dimension||old[0].visibility!==e.visibility||old[0].locator!==e.locator||old[0].title!==e.title||old[0].method!==e.method)throw new DomainError(409,'ID de evidência já usado');return {id:e.id,replayed:true};}
  await this.db.batch([{sql:'INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',params:[e.id,e.moduleId,e.dimension,e.kind,e.title,e.locator,e.sha256,stamp,stamp,actor,e.method,e.visibility]},audit(actor,'evidence.verified',e.id,{sha256:e.sha256,method:e.method})]);
  return {id:e.id,replayed:false};
 }
 async append(raw:unknown,actor:string){
  const e=validateEvent(raw),hash=await digest(e),stamp=now();
  const found=await this.db.all('SELECT payload_hash FROM events WHERE id=?',[e.id]);
  if(found.length){if(found[0].payload_hash!==hash)throw new DomainError(409,'ID de evento já usado com conteúdo diferente');return {id:e.id,replayed:true};}
  if(e.supersedes){const [old]=await this.db.all('SELECT * FROM events WHERE id=?',[e.supersedes]);if(!old||old.module_id!==e.moduleId||old.dimension!==e.dimension||Date.parse(e.occurredAt)<Date.parse(String(old.occurred_at)))throw new DomainError(422,'Correção incompatível com evento original');}
  for(const id of e.evidenceIds){const [proof]=await this.db.all('SELECT * FROM evidence WHERE id=?',[id]);if(!proof||proof.module_id!==e.moduleId||proof.dimension!==e.dimension)throw new DomainError(422,'Evidência inexistente ou incompatível');}
  const queries:Query[]=[{sql:'INSERT INTO events(id,occurred_at,recorded_at,actor,source,module_id,dimension,state,summary,visibility,supersedes,payload_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',params:[e.id,e.occurredAt,stamp,actor,e.source,e.moduleId,e.dimension,e.state,e.summary,e.visibility,e.supersedes??null,hash]}];
  queries.push(...e.evidenceIds.map(id=>({sql:'INSERT INTO event_evidence VALUES(?,?)',params:[e.id,id]})),audit(actor,'event.recorded',e.id,{payloadHash:hash,supersedes:e.supersedes??null}));
  try{await this.db.batch(queries);}catch(err){const [same]=await this.db.all('SELECT payload_hash FROM events WHERE id=?',[e.id]);if(same?.payload_hash===hash)return {id:e.id,replayed:true};throw new DomainError(409,'Conflito de evento ou correção concorrente');}
  return {id:e.id,replayed:false};
 }
 async approve(id:string,actor:string){
  const [event]=await this.db.all('SELECT * FROM events WHERE id=?',[id]);if(!event)throw new DomainError(404,'Evento não encontrado');
  if(event.visibility==='public')assertPublicText(String(event.summary));
  const evidence=await this.db.all('SELECT p.* FROM evidence p JOIN event_evidence l ON l.evidence_id=p.id WHERE l.event_id=?',[id]);
  if(!this.verified(event,evidence))throw new DomainError(422,'Aprovação requer evidência verificada compatível; alegação textual não basta');
  if(event.visibility==='public'&&evidence.some(p=>p.visibility!=='public'))throw new DomainError(422,'Evidência não liberada para público');
  if(event.visibility==='client'&&evidence.some(p=>p.visibility==='development'))throw new DomainError(422,'Evidência restrita ao desenvolvimento');
  const existing=await this.db.all('SELECT event_id FROM approvals WHERE event_id=?',[id]);if(existing.length)return {id,replayed:true};
  await this.db.batch([{sql:'INSERT INTO approvals VALUES(?,?,?)',params:[id,now(),actor]},audit(actor,'event.approved',id,{visibility:event.visibility})]);return {id,replayed:false};
 }
 verified(event:Row,proof:Row[]){
  const compatible=proof.filter(p=>p.module_id===event.module_id&&p.dimension===event.dimension&&p.verified_at);
  const input={dimension:event.dimension,state:event.state} as EventInput;
  const kinds=requiredKinds(input);
  return compatible.length>0&&(kinds.length===0||compatible.some(p=>kinds.includes(String(p.kind))));
 }
 async view(audience:Audience){
  const rows=await this.db.all('SELECT e.*,a.approved_at FROM events e LEFT JOIN approvals a ON a.event_id=e.id ORDER BY e.occurred_at DESC,e.sequence DESC');
  const allProof=await this.db.all('SELECT p.*,l.event_id FROM evidence p JOIN event_evidence l ON p.id=l.evidence_id');
  const visible=rows.filter(e=>audience==='development'||(e.approved_at&&(e.visibility==='public'||audience==='client'&&e.visibility==='client')));
  const events=visible.map(e=>{
   const proof=allProof.filter(p=>p.event_id===e.id),verified=this.verified(e,proof);
   return {id:String(e.id),moduleId:String(e.module_id),dimension:String(e.dimension),state:String(e.state),summary:String(e.summary),occurredAt:String(e.occurred_at),recordedAt:String(e.recorded_at),verifiedAt:verified?String(proof.map(p=>p.verified_at).sort().at(-1)):null,verification:verified?'verificado':'nao_verificado',publicationApproval:e.approved_at?'aprovado':'pendente',evidenceIds:proof.map(p=>String(p.id)),supersedes:e.supersedes?String(e.supersedes):null,...(audience==='development'?{actor:String(e.actor),source:String(e.source),visibility:String(e.visibility)}:{source:'Registro de projeto com evidência'})};
  });
  const corrected=new Set(events.flatMap(e=>e.supersedes?[e.supersedes]:[]));
  const moduleStates=editorialModules.map(m=>({...m,states:Object.fromEntries(dimensions.map(dim=>{
   const e=events.find(e=>e.moduleId===m.id&&e.dimension===dim&&!corrected.has(e.id)&&e.verification==='verificado'&&e.publicationApproval==='aprovado');
   return [dim,e?{state:e.state,eventId:e.id,verifiedAt:e.verifiedAt,evidenceIds:e.evidenceIds}:{state:'nao_verificado',eventId:null,verifiedAt:null,evidenceIds:[]}];
  }))}));
  const proofVisible=await this.db.all('SELECT * FROM evidence ORDER BY recorded_at DESC');
  const referenced=new Set(events.flatMap(e=>e.evidenceIds));
  const evidence=proofVisible.filter(p=>audience==='development'||referenced.has(String(p.id))&&(p.visibility==='public'||audience==='client'&&p.visibility==='client')).map(p=>({id:String(p.id),title:String(p.title),kind:String(p.kind),moduleId:String(p.module_id),dimension:String(p.dimension),sha256:String(p.sha256),verifiedAt:String(p.verified_at),verification:'verificado',...(audience==='development'?{locator:String(p.locator),verifiedBy:String(p.verified_by)}:{source:'Artefato com hash conferido'})}));
  return {schemaVersion:'1.0.0',generatedAt:now(),lastVerifiedAt:events.filter(e=>e.verifiedAt).map(e=>e.verifiedAt!).sort().at(-1)??null,audience,project,novemberDeliveries:novemberDeliveries(audience),modules:moduleStates,events,evidence,decisions,risks};
 }
 async pendingApprovals(){
  const rows=await this.db.all('SELECT e.* FROM events e LEFT JOIN approvals a ON a.event_id=e.id WHERE a.event_id IS NULL ORDER BY e.occurred_at DESC,e.sequence DESC LIMIT 100');
  return Promise.all(rows.map(async event=>{
   const proof=await this.db.all('SELECT p.id,p.title,p.kind,p.sha256,p.verified_at,p.module_id,p.dimension FROM evidence p JOIN event_evidence l ON l.evidence_id=p.id WHERE l.event_id=?',[event.id]);
   return {id:String(event.id),moduleId:String(event.module_id),dimension:String(event.dimension),state:String(event.state),summary:String(event.summary),occurredAt:String(event.occurred_at),visibility:String(event.visibility),canApprove:this.verified(event,proof),evidence:proof.map(p=>({id:String(p.id),title:String(p.title),kind:String(p.kind),sha256:String(p.sha256),verifiedAt:String(p.verified_at)}))};
  }));
 }
 async history(){return this.db.all('SELECT id,occurred_at AS occurredAt,actor,action,subject_id AS subjectId,details FROM audit ORDER BY sequence DESC LIMIT 200');}
}
export type ProjectView=Awaited<ReturnType<Store['view']>>;
