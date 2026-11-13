import {createRootRoute,HeadContent,Outlet,Scripts} from '@tanstack/react-router';
import type {ReactNode} from 'react';
import css from '../styles.css?url';
export const Route=createRootRoute({head:()=>({meta:[{charSet:'utf-8'},{name:'viewport',content:'width=device-width, initial-scale=1'},{title:'Centro de Inteligência | Ecossistema Luciano Pires'},{name:'description',content:'Acompanhamento verificável do Ecossistema Luciano Pires.'},{name:'robots',content:'noindex, nofollow'}],links:[{rel:'stylesheet',href:css}]}),shellComponent:Shell,component:()=> <Outlet/>,notFoundComponent:()=> <main><h1>Página não encontrada</h1><a href="/">Voltar ao centro</a></main>,errorComponent:()=> <main><h1>Informações indisponíveis</h1><p>A fonte não respondeu. Nenhum sucesso foi presumido.</p><a href="/">Tentar novamente</a></main>});
function Shell({children}:{children:ReactNode}){return <html lang="pt-BR"><head><HeadContent/></head><body>{children}<Scripts/></body></html>}
