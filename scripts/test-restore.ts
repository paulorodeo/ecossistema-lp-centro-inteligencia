import assert from 'node:assert/strict';
import {DatabaseSync,backup} from 'node:sqlite';
import {mkdtempSync,readFileSync,writeFileSync,copyFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {createHash} from 'node:crypto';
import {SQLiteDatabase} from '../src/server/sqlite.ts';
import {createApi} from '../src/core/api.ts';
import {Store} from '../src/core/store.ts';
const start=performance.now();
const directory=mkdtempSync(join(tmpdir(),'centro-restore-'));
const source=new DatabaseSync(resolve(process.env.INTEL_DB??'.local/inteligencia.sqlite'),{readOnly:true});
const snapshot=join(directory,'snapshot.sqlite'),restored=join(directory,'restored.sqlite');
const tables=['schema_versions','events','evidence','event_evidence','approvals','audit'];
const counts=Object.fromEntries(tables.map(t=>[t,source.prepare(`SELECT COUNT(*) AS n FROM ${t}`).get()!.n]));
await backup(source,snapshot);source.close();copyFileSync(snapshot,restored);
const db=new SQLiteDatabase(restored);
try{
 assert.equal((await db.all('PRAGMA integrity_check'))[0].integrity_check,'ok');
 assert.deepEqual(await db.all('PRAGMA foreign_key_check'),[]);
 for(const t of tables)assert.equal((await db.all(`SELECT COUNT(*) AS n FROM ${t}`))[0].n,counts[t]);
 assert.equal((await createApi(new Store(db))(new Request('http://localhost/api/v1/status'))).status,200);
 const report={at:new Date().toISOString(),passed:true,checks:['SQLite online backup','restore isolated copy','integrity_check','foreign_key_check','table counts','restored API 200'],counts,snapshotSha256:createHash('sha256').update(readFileSync(snapshot)).digest('hex'),durationMs:Math.round(performance.now()-start),scope:'Recuperação local isolada; não comprova backup offsite nem D1 remoto.'};
 writeFileSync('docs/VALIDACAO-RESTORE.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
}finally{db.close();}
