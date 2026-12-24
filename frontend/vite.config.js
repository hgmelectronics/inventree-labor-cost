import {defineConfig} from 'vite';

// Builds the panel into the plugin's static folder under a name that changes
// with its contents, so browsers never reuse an old copy. InvenTree finds the
// current name in .vite/manifest.json.
export default defineConfig({
    base: './',
    build: {
        outDir: '../inventree_labor_cost/static',
        emptyOutDir: true,
        manifest: true,
        rollupOptions: {
            input: ['src/labor_panel.js'],
            // Keep renderPanel exported: InvenTree calls it by name.
            preserveEntrySignatures: 'exports-only',
            output: {entryFileNames: 'assets/[name]-[hash].js'},
        },
    },
});
