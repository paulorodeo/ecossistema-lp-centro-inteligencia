export type Row=Record<string,unknown>;
export type Query={sql:string;params?:unknown[]};
export interface Database {all(sql:string,params?:unknown[]):Promise<Row[]>; batch(queries:Query[]):Promise<void>}
export interface D1Port {prepare(sql:string):{bind(...params:unknown[]):{all():Promise<{results:Row[]}>}};batch(statements:unknown[]):Promise<unknown>}
export class D1DatabaseAdapter implements Database {
 db:D1Port;constructor(db:D1Port){this.db=db;}
 async all(sql:string,params:unknown[]=[]){return (await this.db.prepare(sql).bind(...params).all()).results;}
 async batch(queries:Query[]){await this.db.batch(queries.map(q=>this.db.prepare(q.sql).bind(...(q.params??[]))));}
}
