// Serves saved pages of a live app, so the recorder films real screens without signing in. usage: node snap.mjs <port>
// snap/index.json maps each address to its file and type: {"/people": ["people", "text/html; charset=utf-8"], "/img/a.jpg": ["img/a.jpg", "image/jpeg"]}
import {createServer} from 'node:http'; import {readFileSync} from 'node:fs';
const port = +process.argv[2] || 4310, pages = JSON.parse(readFileSync('snap/index.json'));
createServer((q, r) => {
  const path = q.url.split('?')[0], page = pages[path];
  if (path.startsWith('/auth/login')) { r.writeHead(302, {Location: '/'}); return r.end(); } // the app's own sign-in address
  if (!page) { r.writeHead(404); return r.end(); }
  r.writeHead(200, {'content-type': page[1]}); r.end(readFileSync('snap/' + page[0]));
}).listen(port, '127.0.0.1', () => console.log('up', port));
