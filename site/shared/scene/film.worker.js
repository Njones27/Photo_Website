// player.js away from the page, so that a scroll and the clip never wait for each other.
import { createPlayer } from './player.js';
let player = null; self.onmessage = ({ data: m }) => { if (m.surface) player = createPlayer(m.surface, m.url, self.postMessage.bind(self)); else player.hear(m); };
