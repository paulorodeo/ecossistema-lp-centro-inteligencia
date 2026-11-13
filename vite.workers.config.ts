import {defineConfig} from 'vite';
import {tanstackStart} from '@tanstack/react-start/plugin/vite';
import react from '@vitejs/plugin-react';
import {cloudflare} from '@cloudflare/vite-plugin';
export default defineConfig({cacheDir:'.cache/vite-workers',server:{host:'127.0.0.1',port:4320,strictPort:true},plugins:[cloudflare({viteEnvironment:{name:'ssr'},remoteBindings:false,inspectorPort:false}),tanstackStart({server:{entry:'server'}}),react()]});
