import { defineConfig } from 'vite';

export default defineConfig({
  build: {
    outDir: '../custom_components/dynamic_dashboard/frontend',
    emptyOutDir: false,
    target: 'es2022',
    lib: { entry: 'src/index.ts', formats: ['es'], fileName: () => 'dynamic-dashboard.js' },
  },
});
