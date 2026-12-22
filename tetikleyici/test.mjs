import assert from 'node:assert/strict';
import { test } from 'node:test';
import worker from './index.js';

const calls = [];
const answer = (status) => { globalThis.fetch = async (url, init) => { calls.push({ url, ...init }); return new Response(status === 204 ? null : 'x', { status }); }; };

test('starts the list workflow on main with the key', async () => {
  answer(204);
  await worker.scheduled({}, { GITHUB_ANAHTARI: 'k' });
  const [c] = calls;
  assert.equal(c.url, 'https://api.github.com/repos/ysirin111/gunluk-liste/actions/workflows/guncelle.yml/dispatches');
  assert.equal(c.method, 'POST');
  assert.equal(c.headers.Authorization, 'Bearer k');
  assert.ok(c.headers['User-Agent']); // GitHub refuses a request without one
  assert.deepEqual(JSON.parse(c.body), { ref: 'main' });
});

test('a refused call fails the run, so it shows as an error in Cloudflare', async () => {
  answer(401);
  await assert.rejects(worker.scheduled({}, { GITHUB_ANAHTARI: 'k' }), /401/);
});
