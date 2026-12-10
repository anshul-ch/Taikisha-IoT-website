import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendRoot = path.resolve(__dirname, '..');

const sourceDir = path.join(
  frontendRoot,
  'node_modules',
  'three',
  'examples',
  'jsm',
  'libs',
  'draco',
  'gltf',
);
const targetDir = path.join(frontendRoot, 'public', 'draco');

if (!fs.existsSync(sourceDir)) {
  console.warn('[copy-draco] Three.js Draco decoder folder not found yet:', sourceDir);
  process.exit(0);
}

fs.mkdirSync(targetDir, { recursive: true });
fs.cpSync(sourceDir, targetDir, { recursive: true, force: true });

const copied = fs
  .readdirSync(targetDir)
  .filter((name) => name.endsWith('.js') || name.endsWith('.wasm'));

console.log(`[copy-draco] Copied ${copied.length} Draco decoder files into public/draco/`);
