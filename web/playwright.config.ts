import {defineConfig} from '@playwright/test';
export default defineConfig({testDir:'tests',outputDir:process.env.LST_TEST_OUTPUT_DIR||'test-results',use:{baseURL:process.env.LST_TEST_URL||'http://127.0.0.1:5274'},reporter:[['list'],['json',{outputFile:process.env.LST_TEST_REPORT||'../results/verification/web-tests.json'}]]});
