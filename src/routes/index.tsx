import {createFileRoute} from '@tanstack/react-router';
import {createServerFn} from '@tanstack/react-start';
import {getRequest} from '@tanstack/react-start/server';
import type {ProjectView} from '../core/store';
import {Dashboard} from '../components/Dashboard';
const readProject=createServerFn().handler(async({context})=>{
 const request=getRequest();const view=new URL(request.url).searchParams.get('view')??'public';
 const runtime:{intelApi?:(request:Request)=>Promise<Response>}=context??{};
 const headers={cookie:request.headers.get('cookie')??''};
 const response=runtime.intelApi
  ?await runtime.intelApi(new Request(new URL(`/api/v1/status?view=${encodeURIComponent(view)}`,request.url),{headers}))
  :await fetch(`http://127.0.0.1:4311/api/v1/status?view=${encodeURIComponent(view)}`,{headers});
 if(!response.ok)return {data:null,restricted:response.status===401};
 return {data:await response.json() as ProjectView,restricted:false};
});
export const Route=createFileRoute('/')({loader:()=>readProject(),component:Page});
function Page(){const result=Route.useLoaderData();return <Dashboard data={result.data} restricted={result.restricted}/>;}
