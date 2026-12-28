// node serve.mjs [port]   then open /shared/scene/dev/index.html?place=city-day
import { serve } from './tools.mjs';
console.log((await serve({}, +(process.argv[2] ?? 8790))).url + '/shared/scene/dev/index.html');
