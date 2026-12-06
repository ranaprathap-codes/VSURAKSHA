// CI/local guard: V-SURAKSHA frontend is JavaScript-only.
// Fails if any .ts or .tsx file exists in apps/web (excluding node_modules/.next).
import { readdirSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const skipDirs = new Set(["node_modules", ".next", "coverage", ".git"]);
const offenders = [];

function walk(dir) {
  for (const entry of readdirSync(dir)) {
    if (skipDirs.has(entry)) continue;
    const full = path.join(dir, entry);
    const stat = statSync(full);
    if (stat.isDirectory()) {
      walk(full);
    } else if (/\.(ts|tsx)$/i.test(entry)) {
      offenders.push(path.relative(root, full));
    }
  }
}

walk(root);

if (offenders.length > 0) {
  console.error("TypeScript files are prohibited in this project:");
  for (const file of offenders) console.error(`  - ${file}`);
  process.exit(1);
}

console.log("OK: no TypeScript files found.");
