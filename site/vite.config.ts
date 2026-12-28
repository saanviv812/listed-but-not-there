import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The counts are read from ../results, so the page and the scripts can never disagree
export default defineConfig({ base: "./", plugins: [react()], server: { fs: { allow: [".."] } } });
