import esbuild from "esbuild";
import { copyFile, mkdir } from "node:fs/promises";
import path from "node:path";
import { homedir } from "node:os";

// Locatie van je Obsidian-testvault
const vaultPath = path.join(
    homedir(),
    "Library/Mobile Documents/iCloud~md~obsidian/Documents/test_fault"
);

// Locatie van je plugin binnen Obsidian
const pluginPath = path.join(
    vaultPath,
    ".obsidian",
    "plugins",
    "second-brain"
);

// Compileer TypeScript naar JavaScript
await esbuild.build({
    entryPoints: ["src/main.ts"],
    bundle: true,
    external: ["obsidian"],
    format: "cjs",
    target: "es2020",
    outfile: "main.js"
});

// Maak de pluginmap aan als deze nog niet bestaat
await mkdir(pluginPath, { recursive: true });

// Kopieer de bestanden naar Obsidian
await copyFile("main.js", path.join(pluginPath, "main.js"));
await copyFile("manifest.json", path.join(pluginPath, "manifest.json"));

console.log("Second Brain geïnstalleerd in test_fault!");