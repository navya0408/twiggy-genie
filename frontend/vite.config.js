import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  build: { outDir: "../static", emptyOutDir: true }, // FastAPI serves this folder
  server: { proxy: { "/api": "http://localhost:8000" } },
});
