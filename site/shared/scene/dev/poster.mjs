// Renders the two still pictures a story opens with: node poster.mjs <place folder> [more folders]
// Writes poster.webp (1600x1000) and poster-tall.webp (900x1600) into each folder. The words sit on top on the page, so they are not in the picture.
import { writeFile } from 'node:fs/promises';
import { basename, join, resolve } from 'node:path';
import { chrome, serve } from './tools.mjs';
const folders = process.argv.slice(2).map(f => resolve(f)); if (!folders.length) { console.error('usage: node poster.mjs <place folder> [more folders]'); process.exit(1); }
const site = await serve(Object.fromEntries(folders.map((f, i) => [`/poster-place-${i}/`, f]))), browser = await chrome();
try {
  for (const [i, folder] of folders.entries()) for (const [name, width, height, scale, quality] of [['poster.webp', 1280, 800, 1.25, 82], ['poster-tall.webp', 450, 800, 2, 82]]) {
    const page = await browser.page({ width, height, scale }); await page.open(`${site.url}/shared/scene/dev/poster.html?place=/poster-place-${i}/`); await page.until('window.done');
    const done = await page.run('window.done'); if (done !== 'ok') throw new Error(`${folder}: ${done}`);
    const file = await page.shot({ format: 'webp', quality }); await writeFile(join(folder, name), file); console.log(`${basename(folder)}/${name}`, Math.round(file.length / 1024) + ' KB'); await page.close();
  }
} finally { await browser.close(); site.close(); }
