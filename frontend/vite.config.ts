import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss()],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("node_modules") && /(@tiptap|prosemirror)/.test(id))
            return "editor";
        },
      },
    },
  },
  server: {
    proxy: {
      "/api":
        loadEnv(mode, ".", "").API_PROXY_TARGET || "http://127.0.0.1:8000",
    },
  },
}));
