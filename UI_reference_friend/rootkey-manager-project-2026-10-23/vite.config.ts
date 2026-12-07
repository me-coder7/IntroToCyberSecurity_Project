import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { copyFileSync } from 'node:fs';
import { resolve } from 'node:path';
export default defineConfig({server:{proxy:{'/api':'http://127.0.0.1:4174'}},plugins:[react(),{name:'copy-argon2-wasm',closeBundle(){copyFileSync(resolve('node_modules/argon2-browser/dist/argon2.wasm'),resolve('dist/argon2.wasm'))}}]});
