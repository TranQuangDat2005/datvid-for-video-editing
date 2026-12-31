// Report bytes only. Never forward registry URLs, headers or query strings.
const {createRequire} = require('node:module');
const path = require('node:path');
const active = new Map();
let current;
let last = 0;

function send(file, done = false) {
  const now = Date.now();
  if (!done && current === file && now - last < 180) return;
  current = done ? null : file;
  last = now;
  console.log('@datvid ' + JSON.stringify([file.name, file.bytes, file.total, done, now - file.start]));
}

function watch(request) {
  request.prependOnceListener('response', res => {
    const name = request.path.split('?')[0].split('/').pop();
    if (res.statusCode !== 200 || !name.endsWith('.tgz')) return;
    const file = {name: name.replace(/[^a-zA-Z0-9._-]/g, '').slice(-64),
      bytes: 0, total: Number(res.headers['content-length']) || 0, start: Date.now()};
    active.set(res, file);
    if (!current || file.total > current.total) send(file);
    // Observe chunks before buffering without switching the stream to flowing mode.
    const push = res.push;
    res.push = function(chunk, ...args) {
      if (chunk) {
        file.bytes += chunk.length;
        if (current === file) send(file);
      }
      return push.call(this, chunk, ...args);
    };
    res.once('close', () => {
      active.delete(res);
      if (current !== file) return;
      if (res.complete) send(file, true);
      current = null;
      const next = [...active.values()].sort((a,b) => b.total - a.total)[0];
      if (next) send(next);
    });
  });
}

async function chrome() {
  const project = createRequire(path.resolve('package.json'));
  const cli = createRequire(project.resolve('@remotion/cli'));
  if (process.argv[2] === 'revision') {
    const dist = path.dirname(cli.resolve('@remotion/renderer'));
    const fetcher = require(path.join(dist, 'browser', 'BrowserFetcher.js'));
    console.log(JSON.stringify(fetcher.getRevisionInfo('headless-shell')));
    return;
  }
  const renderer = cli('@remotion/renderer');
  const status = await renderer.ensureBrowser({
    chromeMode: 'headless-shell',
    onBrowserDownload: () => {
      const file = {name: 'Chrome Headless Shell', start: Date.now()};
      return {version: null, onProgress: ({downloadedBytes, totalSizeInBytes}) => {
        file.bytes = downloadedBytes;
        file.total = totalSizeInBytes || 0;
        send(file, file.total > 0 && file.bytes === file.total);
      }};
    },
  });
  if (status.type === 'no-browser') throw new Error('Chrome installation incomplete');
  console.log('Chrome Headless Shell ready.');
}

if (require.main === module) {
  chrome().catch(error => {console.error(error); process.exitCode = 1;});
} else if (/^npm(?:-cli\.js)?$/i.test(path.basename(process.argv[1] || ''))) {
  require('node:diagnostics_channel').subscribe('http.client.request.start',
    ({request}) => watch(request));
}
