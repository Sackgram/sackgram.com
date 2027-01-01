// Checks /m/ (built by tools/build_pages.py) without a browser:
//   node tools/check_m_page.mjs
// 1. the CSP hash is the script's, and connect-src names only M_FUNCTION_URL
//    and M_WATCH_URL (or 'none' while the first is empty);
// 2. run with a test vector: every request carries the id and nothing else
//    — the key after the "." never leaves the page — and the text opens;
// 3. "gone" on 404, "broken" for a damaged link with no request at all;
// 4. a page left open (ADDED 2026-12-31), on a clock this file turns: the text
//    goes when the server says so, when it cannot be reached, when the page is
//    out of sight, and after ten minutes.
// The vector is the app's (its own unit test uses the same one).
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const page = readFileSync(new URL('../m/index.html', import.meta.url), 'utf8');
const script = /<script>([\s\S]*?)<\/script>/.exec(page)[1];
const csp = /Content-Security-Policy" content="([^"]+)"/.exec(page)[1];
let failed = 0;
const ok = (cond, what) => { if (!cond) failed++; console.log(`${cond ? 'ok  ' : 'FAIL'} ${what}`); };

const hash = createHash('sha256').update(script, 'utf8').digest('base64');
ok(csp.includes(`script-src 'sha256-${hash}'`), 'CSP allows exactly this script');
const url = /var URL_ = ("[^"]*");/.exec(script)[1];
const connect = /connect-src ([^;]+);/.exec(csp)[1];
const watchUrl = JSON.parse(/var WATCH_ = ("[^"]*");/.exec(script)[1]);
ok(connect === (JSON.parse(url) ? `${JSON.parse(url)} ${watchUrl}` : "'none'"), `connect-src is ${connect}`);
// The preview: fixed words and one fixed picture in every language, and the
// fourteen pages are otherwise the same page.
const previews = JSON.parse(readFileSync(new URL('./m/preview.json', import.meta.url), 'utf8'));
const strip = (h) => h.replace(/ {4}<meta property="og:(title|description)"[^\n]*\n/g, '').replaceAll('../../', '../');
ok(Object.keys(previews).length === 14, 'fourteen previews');
for (const [lang, [title, text]] of Object.entries(previews)) {
  const h = readFileSync(new URL(`../m/${lang === 'en' ? '' : `${lang}/`}index.html`, import.meta.url), 'utf8');
  ok(h.includes(`og:title" content="${title}"`) && h.includes(`og:description" content="${text}"`)
    && h.includes('og:image" content="https://sackgram.com/m/preview.png"') && (h.match(/property="og:/g) ?? []).length === 6
    && strip(h) === strip(page), `${lang}: preview, and the same page`);
}

const LID = '0123456789abcdef0123456789abcdef';
const KEY = 'CwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCwsLCws';
const BODY = { v: 1, kind: 'text', ct: 'AwMDAwMDAwMDAwMDwjyEKlbgkB3TyhaRrJZfWWW0A0yDshgeh1k8cKOOUM6swTRQF0oZ',
  wrappedKey: 'DQ0NDQ0NDQ0NDQ0NNhERB5hRSusdlU93e7EOaXwC+vKUausXSm/yVByU04plnBTdS4kY0RjUr4qS+R0F4Bnh5zWLj10n8C/n' };
const TEST_URL = 'https://function.test/openSharedLink';
const WATCH_URL = 'https://function.test/watchSharedLink';
const flush = async () => { for (let i = 0; i < 20; i++) await new Promise((r) => setImmediate(r)); };

/** [respond](url, signal, n) answers the n-th request to that address. */
async function run(hash, respond) {
  const els = {};
  const el = (id) => (els[id] ??= { hidden: false, textContent: '', addEventListener(e, f) { this[`on${e}`] = f; } });
  const calls = [];
  const on = {};
  let now = 1_000_000;
  let nextId = 1;
  const timers = new Map();
  const doc = { documentElement: {}, title: '', visibilityState: 'visible', getElementById: el, addEventListener(e, f) { on[e] = f; } };
  const ctx = {
    navigator: { languages: ['en-US'] },
    location: { hash },
    document: doc,
    window: { crypto, addEventListener(e, f) { on[e] = f; } },
    crypto, atob, TextDecoder, Uint8Array, JSON, Error, AbortController, Math,
    Date: { now: () => now },
    setTimeout: (f, ms) => { timers.set(nextId, { f, at: now + ms }); return nextId++; },
    clearTimeout: (i) => timers.delete(i),
    fetch: async (u, opts) => { calls.push([u, opts]); return respond(u, opts.signal, calls.filter((c) => c[0] === u).length); },
  };
  vm.runInNewContext(script.replace(/var URL_ = "[^"]*";/, `var URL_ = ${JSON.stringify(TEST_URL)};`)
    .replace(/var WATCH_ = "[^"]*";/, `var WATCH_ = ${JSON.stringify(WATCH_URL)};`), ctx);
  await flush();
  return {
    els: { get: el }, calls,
    get shown() { return ['m-opening', 'm-message', 'm-gone', 'm-again', 'm-error'].filter((k) => !el(k).hidden); },
    get text() { return el('m-text').textContent; },
    async pass(ms) {
      const until = now + ms;
      for (;;) {
        const due = [...timers].filter(([, t]) => t.at <= until).sort((x, y) => x[1].at - y[1].at)[0];
        if (!due) break;
        timers.delete(due[0]);
        now = Math.max(now, due[1].at);
        due[1].f();
        await flush();
      }
      now = until;
    },
    async see(state) { doc.visibilityState = state; on.visibilitychange(); await flush(); },
    async tap() { el('m-again').onclick(); await flush(); },
  };
}
const OK = { status: 200, ok: true, json: async () => BODY };
const GONE = { status: 404, ok: false, json: async () => ({ gone: true }) };
/** An answer that comes only when the page gives up, as a dead network's. */
const never = (signal) => new Promise((_, no) => signal?.addEventListener('abort', () => no(new Error('aborted'))));

const good = await run(`#${LID}.${KEY}`, (u, signal) => (u === TEST_URL ? OK : never(signal)));
ok(good.calls.map((c) => c[0]).join() === `${TEST_URL},${WATCH_URL}`, 'one request to open, then one that waits');
ok(good.calls.every(([, o]) => o.body === JSON.stringify({ lid: LID }) && !JSON.stringify(o).includes(KEY) && o.credentials === 'omit'), 'the waiting one carries the id and nothing else too');
const [u, opts] = good.calls[0];
ok(u === TEST_URL, 'to the function address only');
ok(opts.body === JSON.stringify({ lid: LID }), 'the body is {"lid": …} and nothing else');
ok(!JSON.stringify([u, opts]).includes(KEY), 'the key is in no part of the request');
ok(opts.credentials === 'omit' && opts.cache === 'no-store' && opts.referrerPolicy === 'no-referrer', 'no cookies, no cache, no referrer');
ok(good.shown.join() === 'm-message' && good.els.get('m-text').textContent === 'Tofu soup 20% off today', 'the text opens');

const gone = await run(`#${LID}.${KEY}`, () => GONE);
ok(gone.shown.join() === 'm-gone', '404 shows the gone message');

const broken = await run(`#${LID}`, () => { throw new Error('no request expected'); });
ok(broken.calls.length === 0 && broken.shown.join() === 'm-error', 'a damaged link: no request, "can\'t be opened"');

const wrongKey = await run(`#${LID}.${'A'.repeat(43)}`, () => OK);
ok(wrongKey.shown.join() === 'm-error', 'the wrong key opens nothing');

// 4. A page left open.
const link4 = `#${LID}.${KEY}`;
let tell;
const live = await run(link4, (u, signal, n) =>
  u === TEST_URL ? OK : n < 3 ? { status: 200, ok: true } : new Promise((r) => { tell = r; }));
ok(live.shown.join() === 'm-message' && live.calls.length === 4, 'still there: it goes on waiting');
tell(GONE);
await flush();
ok(live.shown.join() === 'm-gone' && live.text === '', 'the original deleted: an open page loses the text');

const cut = await run(link4, (u, signal, n) => (u === TEST_URL && n === 1 ? OK : never(signal)));
await cut.pass(59_000);
ok(cut.shown.join() === 'm-message', 'a slow answer alone hides nothing');
await cut.pass(41_000);
ok(cut.shown.join() === 'm-again' && cut.text === '', 'a silent network: the text is gone within 100 seconds');

const off = await run(link4, (u, signal, n) => { if (u === TEST_URL && n === 1) return OK; throw new Error('offline'); });
await off.pass(30_000);
ok(off.shown.join() === 'm-message', 'a short break hides nothing');
await off.pass(60_000);
ok(off.shown.join() === 'm-again' && off.text === '', 'offline: the text is taken away');

const busy = await run(link4, (u) => (u === TEST_URL ? OK : { status: 429, ok: false }));
await busy.pass(300_000);
ok(busy.shown.join() === 'm-message', 'no place to wait: the page asks by itself and keeps the text');
let left = false;
const busy2 = await run(link4, (u) => (u === TEST_URL ? (left ? GONE : OK) : { status: 429, ok: false }));
left = true;
await busy2.pass(10_000);
ok(busy2.shown.join() === 'm-gone', '… and still closes, within ten seconds');

const back = await run(link4, (u, signal) => (u === TEST_URL ? OK : never(signal)));
const waiting = back.calls[1][1].signal;
await back.see('hidden');
ok(back.text === '' && waiting.aborted, 'out of sight: no text kept, nothing waiting');
await back.see('visible');
ok(back.shown.join() === 'm-message' && back.calls.filter((c) => c[0] === TEST_URL).length === 2, 'back in sight: asked again');

const long = await run(link4, (u, signal) => (u === TEST_URL ? OK : new Promise((r, no) => {
  hold = () => r({ status: 200, ok: true }); signal.addEventListener('abort', () => no(new Error('aborted'))); })));
var hold;
for (let i = 0; i < 13; i++) { await long.pass(50_000); hold(); await flush(); }
ok(long.shown.join() === 'm-again' && long.text === '', 'after ten minutes it stops waiting');
await long.tap();
ok(long.shown.join() === 'm-message', 'a tap opens it again');

console.log(failed ? `${failed} FAILED` : 'all passed');
process.exit(failed ? 1 : 0);
