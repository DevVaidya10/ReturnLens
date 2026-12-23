import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";
export default defineConfig(({ mode }) => ({
  plugins: [tailwindcss()],
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  build:
    mode === "calculator"
      ? {
          outDir: "dist-public",
          copyPublicDir: false,
          license: { fileName: "assets/licenses.md" },
          rolldownOptions: { input: "calculator.html" },
        }
      : {},
}));
