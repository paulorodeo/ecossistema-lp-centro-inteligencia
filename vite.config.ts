import {defineConfig} from 'vite';
import {tanstackStart} from '@tanstack/react-start/plugin/vite';
import react from '@vitejs/plugin-react';
export default defineConfig({cacheDir:'.cache/vite',server:{host:'127.0.0.1',port:4310,strictPort:true,proxy:{'/api/':'http://127.0.0.1:4311','/internal/':'http://127.0.0.1:4311','/informacoes-para-agente.json':'http://127.0.0.1:4311','/openapi.json':'http://127.0.0.1:4311','/health':'http://127.0.0.1:4311'}},plugins:[tanstackStart({server:{entry:'server'}}),react()]});
