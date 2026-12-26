import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // Keep the original Host header: the backend checks it before stopping anything.
      "/api": { target: "http://127.0.0.1:7077", changeOrigin: false },
    },
  },
});
