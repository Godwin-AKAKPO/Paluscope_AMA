// Configuration de Vite, l'outil qui sert le frontend en développement et le construit.
//
// Le « proxy » fait passer les appels /api/... vers l'API FastAPI (port 8000).
// Pour le navigateur, frontend et API ont alors la même origine (localhost:5173) :
// aucun réglage CORS n'est nécessaire en développement.
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
    },
  },
});
