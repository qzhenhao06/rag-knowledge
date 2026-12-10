import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";

export default defineConfig({
  plugins: [vue()],
  server: {
    // 与后端 CORS 允许的 http://localhost:8080 保持一致
    host: "localhost",
    port: 8080,
    strictPort: true,
  },
});
