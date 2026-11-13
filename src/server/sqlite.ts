import { DatabaseSync } from 'node:sqlite';
import { mkdirSync,readFileSync } from 'node:fs';
import { dirname } from 'node:path';
import type { Database,Query,Row } from '../core/database.ts';
export class SQLiteDatabase implements Database {
 readonly connection:DatabaseSync;
 constructor(path:string){if(path!==':memory:')mkdirSync(dirname(path),{recursive:true});this.connection=new DatabaseSync(path);this.connection.exec('PRAGMA busy_timeout=5000; PRAGMA foreign_keys=ON;');this.connection.exec(readFileSync(new URL('../../migrations/0001.sql',import.meta.url),'utf8'));}
 async all(sql:string,params:unknown[]=[]):Promise<Row[]>{return this.connection.prepare(sql).all(...params as (string|number|null)[]) as Row[];}
 async batch(queries:Query[]){this.connection.exec('BEGIN IMMEDIATE');try{for(const q of queries)this.connection.prepare(q.sql).run(...(q.params??[]) as (string|number|null)[]);this.connection.exec('COMMIT');}catch(e){this.connection.exec('ROLLBACK');throw e;}}
 close(){this.connection.close();}
}
