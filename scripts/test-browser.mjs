const {chromium}=await import(process.env.INTEL_PLAYWRIGHT_MODULE??'playwright');
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
const browser=await chromium.launch({headless:true,executablePath:process.env.INTEL_CHROMIUM_EXECUTABLE,args:['--no-sandbox']});
const checks=[],errors=[];
try {
 const page=await browser.newPage({viewport:{width:1440,height:1000}});
 page.on('pageerror',e=>errors.push(e.message));
 const response=await page.goto('http://127.0.0.1:4310/',{waitUntil:'networkidle'});assert.equal(response.status(),200);checks.push('HTTP home 200');
 await page.getByRole('button',{name:'Explorar os módulos'}).click();await page.getByRole('textbox',{name:'Buscar módulos'}).fill('zzzz-sem-modulo');await page.getByText('Nenhum módulo corresponde aos filtros.').waitFor();checks.push('hidratação e busca');
 await page.getByRole('textbox',{name:'Buscar módulos'}).fill('Governança');assert.equal(await page.locator('tbody tr').count(),1);
 await page.getByRole('button',{name:/Detalhes de/}).first().click();await page.getByRole('dialog').waitFor();await page.keyboard.press('Escape');assert.equal(await page.getByRole('dialog').count(),0);checks.push('detalhes e Escape');
 for(const b of await page.locator('nav button').all()){await b.click();}checks.push('oito seções navegáveis');
 await page.goto('http://127.0.0.1:4310/',{waitUntil:'networkidle'});await page.screenshot({path:'/tmp/centro-desktop.png',fullPage:true});
 await page.setViewportSize({width:390,height:844});await page.screenshot({path:'/tmp/centro-mobile.png',fullPage:true});assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));checks.push('mobile sem overflow horizontal');
 await page.goto('http://127.0.0.1:4310/?view=development',{waitUntil:'networkidle'});await page.getByRole('heading',{name:'Uma visão reservada.'}).waitFor();checks.push('visão restrita bloqueada');
 for(const path of ['/health','/openapi.json','/informacoes-para-agente.json','/api/v1/modules']){const r=await page.request.get('http://127.0.0.1:4310'+path);assert.equal(r.status(),200,path);}checks.push('HTTP health OpenAPI resumo e módulos');
 assert.equal((await page.request.get('http://127.0.0.1:4310/api/v1/modules?view=development')).status(),401);checks.push('API privada 401');
 assert.deepEqual(errors,[]);checks.push('sem erros JavaScript');
 console.log(JSON.stringify({passed:true,checks,errors}));writeFileSync('/tmp/centro-browser-qa.json',JSON.stringify({at:new Date().toISOString(),passed:true,checks,errors},null,2));
}finally{await browser.close();}
