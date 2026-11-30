import { defineConfig } from "vite";
import { svelte } from "@sveltejs/vite-plugin-svelte";

// dev: the Python server (web/server.py) answers /api on port 8000
export default defineConfig({
  plugins: [svelte()],
  server: { proxy: { "/api": "http://localhost:8000", "/data": "http://localhost:8000" } },
  build: { outDir: "dist", assetsInlineLimit: 0 },
});
