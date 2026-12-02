import { defineConfig } from 'vite';
export default defineConfig(({ command }) => ({
  base: command === 'build' ? '/static/app/' : '/',
  esbuild: { jsx: 'automatic' },
  build: { outDir: '../static/app', emptyOutDir: true, sourcemap: false },
  server: {
    hmr: { overlay: false }, port: 5173, strictPort: true, proxy: Object.fromEntries(['/api','/assets','/static'].map(p=>[p,{target:'http://127.0.0.1:7860'}])) }
}));
