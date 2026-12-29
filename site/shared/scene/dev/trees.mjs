// Grows the tree pictures: node trees.mjs <empty folder>, then python3 trees.py <the same folder> writes tex/trees.webp
import { writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { chrome, serve } from './tools.mjs';
const out = process.argv[2]; if (!out) throw new Error('usage: node trees.mjs <empty folder>'); const site = await serve(), browser = await chrome();
try { await Promise.all(['color', 'normal'].map(async part => { const p = await browser.page({ width: 800, height: 600 }); await p.open(`${site.url}/shared/scene/dev/trees.html?part=${part}`); await p.until('window.done'); if (p.errors.length) throw new Error(p.errors.join()); await writeFile(join(out, part + '.png'), Buffer.from((await p.run('document.querySelector("canvas").toDataURL("image/png")')).split(',')[1], 'base64')); })); } finally { await browser.close(); site.close(); }
