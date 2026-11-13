// Registra a partir de stdin sem colocar credenciais em argumentos ou arquivos.
export {};
const token=process.env.INTEL_WRITER_TOKEN;if(!token)throw new Error('Defina INTEL_WRITER_TOKEN no ambiente');
const chunks:Buffer[]=[];for await(const c of process.stdin)chunks.push(c);const body=JSON.parse(Buffer.concat(chunks).toString());
const {eventSchema}=await import('../src/core/model.ts');eventSchema.parse(body);
const endpoint=process.env.INTEL_API_URL??'http://127.0.0.1:4311';const url=new URL(endpoint);if(url.protocol!=='https:'&&!['127.0.0.1','localhost'].includes(url.hostname))throw new Error('HTTPS obrigatório fora do loopback');
const response=await fetch(new URL('/internal/events',url),{method:'POST',headers:{'content-type':'application/json',authorization:`Bearer ${token}`},body:JSON.stringify(body)});
console.log(await response.text());if(!response.ok)process.exitCode=1;
