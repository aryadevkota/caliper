import {defineConfig,devices} from '@playwright/test';
export default defineConfig({
 testDir:'./tests', fullyParallel:false, workers:1, retries:0, timeout:45000,
 use:{baseURL:'http://127.0.0.1:7867',trace:'retain-on-failure',screenshot:'only-on-failure'},
 projects:[{name:'chromium',use:{...devices['Desktop Chrome']}}],
 webServer:{command:'cd .. && .venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 7867',url:'http://127.0.0.1:7867/api/health',reuseExistingServer:false,timeout:30000,env:{RENDER:'',GEMINI_API_KEY:''}},
 reporter:[['list'],['html',{open:'never'}]]
});
