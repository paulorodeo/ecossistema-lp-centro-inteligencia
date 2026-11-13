import { createServer, type IncomingMessage } from 'node:http';
import { createApi } from '../src/core/api.ts';
import { Store } from '../src/core/store.ts';
import { SQLiteDatabase } from '../src/server/sqlite.ts';
const db=new SQLiteDatabase(process.env.INTEL_DB??'.local/inteligencia.sqlite');
const api=createApi(new Store(db),{reader:process.env.INTEL_READER_TOKEN,client:process.env.INTEL_CLIENT_TOKEN,writer:process.env.INTEL_WRITER_TOKEN,verifier:process.env.INTEL_VERIFIER_TOKEN,reviewer:process.env.INTEL_REVIEWER_TOKEN});
const server=createServer(async(req,res)=>{
 try{
  if(!['127.0.0.1','localhost','[::1]'].includes((req.headers.host??'').split(':')[0])||req.headers.origin&&!['http://127.0.0.1:4310','http://localhost:4310','http://127.0.0.1:4311'].includes(req.headers.origin)){res.writeHead(403);res.end();return;}
  const chunks:Buffer[]=[];let size=0;for await(const c of req){size+=c.length;if(size>32768){res.writeHead(413);res.end();return;}chunks.push(c);}
  const headers=new Headers();for(const [k,v]of Object.entries(req.headers))if(v)headers.set(k,Array.isArray(v)?v.join(','):v);
  const method=req.method??'GET';const response=await api(new Request(`http://127.0.0.1:4311${req.url}`,{method,headers,...(!['GET','HEAD'].includes(method)?{body:Buffer.concat(chunks)}:{})}));
  res.writeHead(response.status,Object.fromEntries(response.headers));res.end(method==='HEAD'?undefined:Buffer.from(await response.arrayBuffer()));
 }catch{res.writeHead(500,{'content-type':'application/json'});res.end('{"error":"Falha local"}');}
});
server.listen(Number(process.env.INTEL_API_PORT??4311),'127.0.0.1',()=>console.log('API local: http://127.0.0.1:4311'));
for(const signal of ['SIGINT','SIGTERM']as const)process.on(signal,()=>server.close(()=>{db.close();process.exit(0);}));
