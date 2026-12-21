import { defineConfig } from "vite";
import { VitePWA } from "vite-plugin-pwa";

// base "./" — приложение работает из любой папки (GitHub Pages /<repo>/).
// PWA: всё приложение, уроки, фигуры и движок кэшируются для офлайна (поезд).
export default defineConfig({
  base: "./",
  // Время сборки показывается внизу главной: по нему видно, обновилась ли версия на телефоне.
  define: { __BUILD__: JSON.stringify(new Date().toISOString()) },
  server: { host: true },
  plugins: [
    VitePWA({
      registerType: "autoUpdate",
      manifest: {
        name: "Шахматы: курс",
        short_name: "Шахматы",
        lang: "ru",
        start_url: "./",
        scope: "./",
        display: "standalone",
        background_color: "#f3eadf",
        theme_color: "#7a4a2a",
        icons: [{ src: "icon.svg", sizes: "any", type: "image/svg+xml", purpose: "any" }],
      },
      workbox: {
        globPatterns: ["**/*.{js,css,html,svg,png,wasm,json}"],
        maximumFileSizeToCacheInBytes: 4 * 1024 * 1024,
        navigateFallback: "index.html",
      },
    }),
  ],
});
