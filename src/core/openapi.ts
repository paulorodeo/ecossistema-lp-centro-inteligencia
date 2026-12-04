import { dimensions,states,modules } from './model.ts';
const ref=(name:string)=>({'$ref':`#/components/schemas/${name}`});
export const eventContract={type:'object',additionalProperties:false,required:['schemaVersion','id','occurredAt','source','moduleId','dimension','state','summary','visibility','evidenceIds'],properties:{schemaVersion:{const:'1.0.0'},id:{type:'string',pattern:'^[a-z0-9][a-z0-9._-]{0,95}$'},occurredAt:{type:'string',format:'date-time'},source:{type:'string'},moduleId:{enum:modules.map(m=>m.id)},dimension:{enum:dimensions},state:{enum:states},summary:{type:'string',minLength:1,maxLength:500},visibility:{enum:['public','client','development']},evidenceIds:{type:'array',items:{type:'string'},maxItems:20},supersedes:{type:'string'}}};
const reply=(schema:unknown)=>({'200':{description:'Dados autorizados com datas e origem; não inferir estado entre dimensões.',content:{'application/json':{schema}}},'401':{description:'Visão restrita exige autenticação'},'404':{description:'Recurso inexistente'},'503':{description:'Persistência indisponível'}});
const read=(id:string,summary:string,schema:unknown,parameters:unknown[]=[])=>({get:{operationId:id,summary,security:[{}, {readerToken:[]}],parameters:[{name:'view',in:'query',schema:{enum:['public','client','development'],default:'public'}},...parameters],responses:reply(schema)}});
const string={type:'string'},nullableString={type:['string','null']};
const novemberDelivery={
 type:'object',additionalProperties:false,required:['id','title','moduleId','stages'],
 properties:{
  id:string,title:string,moduleId:{enum:modules.map(m=>m.id)},
  stages:{type:'object',additionalProperties:false,properties:{decision:string,document:string,code:string,tests:string,deployment:string,acceptance:string}},
  links:{type:'array',items:{type:'object',additionalProperties:false,required:['label','url'],properties:{label:string,url:string}}},
  documents:{type:'array',items:{type:'object',additionalProperties:false,required:['id','title','relativePath','sha256'],properties:{id:string,title:string,relativePath:string,sha256:string}}},
 },
};
const stateCell={type:'object',required:['state','eventId','verifiedAt','evidenceIds'],properties:{state:{enum:states},eventId:nullableString,verifiedAt:nullableString,evidenceIds:{type:'array',items:string}},additionalProperties:false};
export const openapi={openapi:'3.1.0',info:{title:'Centro de Inteligência — Ecossistema Luciano Pires',version:'1.0.0',description:'Contrato local. URL de produção futura, não publicada. APIs externas somente de leitura. Estados independentes; nenhuma evidência implica homologação/publicação de outra dimensão.'},servers:[{url:'/',description:'Origem corrente; não comprova domínio de produção'}],paths:{
 '/informacoes-para-agente.json':{get:{operationId:'publicSummary',summary:'Resumo público sanitizado; ignora credenciais e view',security:[],responses:reply(ref('ProjectView'))}},
 '/openapi.json':{get:{operationId:'contract',summary:'Contrato de leitura',security:[],responses:reply({type:'object'})}},
 '/api/v1/status':read('projectStatus','Consultar situação geral',ref('ProjectView')),
 '/api/v1/modules':read('listModules','Consultar módulos',ref('Collection')),
 '/api/v1/modules/{moduleId}':read('getModule','Consultar um módulo',ref('ModuleReply'),[{name:'moduleId',in:'path',required:true,schema:{enum:modules.map(m=>m.id)}}]),
 '/api/v1/deliveries':read('completedDeliveries','Entregas com implementação evidenciada; não significa publicação',ref('Collection')),
 '/api/v1/decisions':read('pendingDecisions','Consultar decisões e aprovações pendentes',ref('Collection'),[{name:'state',in:'query',schema:{enum:['pending']}}]),
 '/api/v1/activities':read('recentActivities','Atividades autorizadas e datas',ref('Collection'),[{name:'limit',in:'query',schema:{type:'integer',minimum:1,maximum:100,default:20}}]),
 '/api/v1/evidence':read('authorizedEvidence','Metadados de evidências autorizadas; sem download de arquivos internos',ref('Collection')),
 },components:{securitySchemes:{readerToken:{type:'http',scheme:'bearer',description:'Credencial de leitura com papel cliente ou desenvolvimento. Nunca concede escrita.'}},schemas:{
 EventInput:eventContract,
 Module:{type:'object',required:['id','title','description','owner','nextStep','states'],properties:{id:string,title:string,description:string,owner:string,nextStep:string,states:{type:'object',required:dimensions,properties:Object.fromEntries(dimensions.map(d=>[d,stateCell])),additionalProperties:false}},additionalProperties:false},
 ProjectView:{type:'object',required:['schemaVersion','generatedAt','lastVerifiedAt','audience','project','modules','events','evidence','decisions','risks','novemberDeliveries'],additionalProperties:false,properties:{schemaVersion:{const:'1.0.0'},generatedAt:{type:'string',format:'date-time'},lastVerifiedAt:nullableString,audience:{enum:['public','client','development']},project:{type:'object'},modules:{type:'array',items:ref('Module')},events:{type:'array',items:{type:'object'}},evidence:{type:'array',items:{type:'object'}},decisions:{type:'array',items:{type:'object'}},risks:{type:'array',items:{type:'object'}},novemberDeliveries:{type:'array',items:novemberDelivery}}},
 Collection:{type:'object',required:['schemaVersion','generatedAt','lastVerifiedAt','audience','items'],properties:{schemaVersion:{const:'1.0.0'},generatedAt:string,lastVerifiedAt:nullableString,audience:{enum:['public','client','development']},items:{type:'array',items:{type:'object'}}},additionalProperties:false},
 ModuleReply:{type:'object',required:['schemaVersion','generatedAt','lastVerifiedAt','audience','item'],properties:{schemaVersion:{const:'1.0.0'},generatedAt:string,lastVerifiedAt:nullableString,audience:{enum:['public','client','development']},item:ref('Module')},additionalProperties:false}
 }}};
