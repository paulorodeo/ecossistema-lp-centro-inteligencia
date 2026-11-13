import { readFileSync } from 'node:fs';
import { resolve,relative } from 'node:path';
import { createHash } from 'node:crypto';
import { SQLiteDatabase } from '../src/server/sqlite.ts';
import { Store } from '../src/core/store.ts';
const root=resolve('..');const db=new SQLiteDatabase(process.env.INTEL_DB??'.local/inteligencia.sqlite');const store=new Store(db);
const sources=[['adr-001','diretrizes/stack/ADR_001_Arquitetura_Ecossistema_Luciano_Pires_2026-11-12.md','Arquitetura híbrida — ADR-001'],['adr-002','diretrizes/stack/ADR_002_Arquitetura_Ecossistema_Luciano_Pires_2026-11-12.md','Operação e continuidade — ADR-002'],['indice','diretrizes/INDICE-DOCUMENTAL.md','Índice documental canônico'],['anexo','diretrizes/ANEXO-OPERACIONAL-V1.md','Anexo operacional V1']];
const manifest=JSON.parse(readFileSync(resolve(root,'diretrizes/MANIFESTO-DOCUMENTAL.json'),'utf8'));let count=0;
try{for(const [slug,path,title]of sources){const bytes=readFileSync(resolve(root,path)),hash=createHash('sha256').update(bytes).digest('hex');const registered=manifest.documentos.flatMap((d:{arquivos:{caminho:string;sha256:string}[]})=>d.arquivos).find((f:{caminho:string})=>f.caminho===path);if(!registered||registered.sha256!==hash)throw new Error('Hash documental divergente: '+slug);
 const id=`doc-${slug}-${hash.slice(0,12)}`;await store.addEvidence({id,moduleId:'governanca',dimension:'documentation',kind:'document',title,locator:relative(root,resolve(root,path)),sha256:hash,method:'sha256_local',visibility:'public'},'document-importer');
 const eventId=`registro-${id}`;const [existing]=await db.all('SELECT occurred_at FROM events WHERE id=?',[eventId]);await store.append({schemaVersion:'1.0.0',id:eventId,occurredAt:existing?String(existing.occurred_at):new Date().toISOString(),source:'document-importer',moduleId:'governanca',dimension:'documentation',state:'implementado',summary:`Documento disponível com integridade conferida: ${title}. Não comprova implantação.`,visibility:'public',evidenceIds:[id]},'document-importer');await store.approve(eventId,'document-importer-policy');count++;
}console.log(JSON.stringify({importedDocuments:count,policy:'Somente existência/integridade documental; nenhuma promoção de implementação, testes ou produção.'}));}finally{db.close();}
