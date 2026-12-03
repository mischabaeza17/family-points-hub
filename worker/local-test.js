/* Local end-to-end test of worker/push-core.js, run with: node worker/local-test.js
   No Cloudflare account needed — this exercises the exact same code that will
   run in the real Worker, using an in-memory stand-in for KV and a fake push
   endpoint whose "receiver" decrypts the message locally to prove the
   RFC 8291 encryption round-trips correctly (which is the part most likely
   to be subtly wrong, since there's no feedback if it silently fails against
   a real push service).
*/
import { handleSubscribe, handleSync, runCron, encryptPayload, bytesToB64u, b64uToBytes } from './push-core.js';
import assert from 'node:assert';

class MockKV {
  constructor() { this.m = new Map(); }
  async get(k) { return this.m.has(k) ? this.m.get(k) : null; }
  async put(k, v) { this.m.set(k, v); }
  async delete(k) { this.m.delete(k); }
  async list() { return { keys: [...this.m.keys()].map(name => ({ name })), list_complete: true }; }
}

const te = new TextEncoder();
const td = new TextDecoder();

async function hkdf(ikm, salt, info, lengthBytes) {
  const key = await crypto.subtle.importKey('raw', ikm, 'HKDF', false, ['deriveBits']);
  const bits = await crypto.subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt, info }, key, lengthBytes * 8);
  return new Uint8Array(bits);
}
function concatBytes(...arrs) {
  const len = arrs.reduce((n, a) => n + a.length, 0);
  const out = new Uint8Array(len); let o = 0;
  for (const a of arrs) { out.set(a, o); o += a.length; } return out;
}

/* Receiver-side decrypt (RFC 8291 / RFC 8188 aes128gcm), independent
   re-implementation so this test proves interop, not just "same code twice". */
async function decryptPayload(body, uaPrivateKey, uaPublicRaw, authSecret) {
  const salt = body.slice(0, 16);
  const idlen = body[20];
  const asPublicRaw = body.slice(21, 21 + idlen);
  const ciphertext = body.slice(21 + idlen);

  const asPublicKey = await crypto.subtle.importKey('raw', asPublicRaw, { name: 'ECDH', namedCurve: 'P-256' }, false, []);
  const ecdhSecret = new Uint8Array(await crypto.subtle.deriveBits({ name: 'ECDH', public: asPublicKey }, uaPrivateKey, 256));

  const keyInfo = concatBytes(te.encode('WebPush: info\0'), uaPublicRaw, asPublicRaw);
  const ikm = await hkdf(ecdhSecret, authSecret, keyInfo, 32);
  const cek = await hkdf(ikm, salt, te.encode('Content-Encoding: aes128gcm\0'), 16);
  const nonce = await hkdf(ikm, salt, te.encode('Content-Encoding: nonce\0'), 12);

  const cekKey = await crypto.subtle.importKey('raw', cek, 'AES-GCM', false, ['decrypt']);
  const plain = new Uint8Array(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: nonce }, cekKey, ciphertext));
  // strip the 0x02 delimiter (and any zero padding after it, none expected here)
  let end = plain.length;
  while (end > 0 && plain[end - 1] === 0) end--;
  assert.strictEqual(plain[end - 1], 2, 'missing aes128gcm delimiter byte');
  return JSON.parse(td.decode(plain.slice(0, end - 1)));
}

/* A throwaway keypair generated fresh for this test run only — never the real
   VAPID key used in production (that lives only as a Cloudflare secret, never
   committed anywhere). */
async function genTestVapid() {
  const kp = await crypto.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']);
  const jwk = await crypto.subtle.exportKey('jwk', kp.privateKey);
  const pubRaw = new Uint8Array(await crypto.subtle.exportKey('raw', kp.publicKey));
  return { publicKey: bytesToB64u(pubRaw), privateD: jwk.d };
}

async function main() {
  const kv = new MockKV();
  const vapid = await genTestVapid();

  // 1. A real-shaped browser subscription (UA ECDH keypair + auth secret)
  const uaKeyPair = await crypto.subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
  const uaPublicRaw = new Uint8Array(await crypto.subtle.exportKey('raw', uaKeyPair.publicKey));
  const authSecret = crypto.getRandomValues(new Uint8Array(16));
  const sub = { endpoint: 'https://fake-push-service.example/ep/abc123', keys: { p256dh: bytesToB64u(uaPublicRaw), auth: bytesToB64u(authSecret) } };

  // 2. subscribe
  let r = await handleSubscribe(kv, sub);
  assert.strictEqual(r.status, 200);
  console.log('✓ subscribe stored');

  // 3. sync: nothing due yet → cron should not send
  await handleSync(kv, { endpoint: sub.endpoint, nextDue: null, count: 0 });
  let sent = [];
  global.fetch = async (url, opts) => { sent.push({ url, opts }); return { status: 201 }; };
  await runCron(kv, vapid, '2026-12-03');
  assert.strictEqual(sent.length, 0, 'should not push when nothing is due');
  console.log('✓ no push sent when nothing due');

  // 4. sync: something due in 2 days, count 3 → cron should send exactly one push
  const today = '2026-12-03', dueSoon = '2026-12-05';
  r = await handleSync(kv, { endpoint: sub.endpoint, nextDue: dueSoon, count: 3 });
  assert.strictEqual(r.status, 200);
  sent = [];
  await runCron(kv, vapid, today);
  assert.strictEqual(sent.length, 1, 'should send exactly one push');
  console.log('✓ push sent when due within 3 days');

  // 5. verify the Authorization header and payload decrypt correctly
  const { headers, body } = sent[0].opts;
  assert.ok(headers.Authorization.startsWith('vapid t='), 'VAPID auth header present');
  assert.strictEqual(headers['Content-Encoding'], 'aes128gcm');
  const decoded = await decryptPayload(new Uint8Array(body), uaKeyPair.privateKey, uaPublicRaw, authSecret);
  assert.strictEqual(decoded.title, 'Family Points Hub');
  assert.ok(decoded.body.includes('3 things'), 'count reflected in generic body text: ' + decoded.body);
  assert.ok(!JSON.stringify(decoded).match(/card|balance|\$|amex|chase|name/i), 'payload must stay generic, no personal/financial detail');
  console.log('✓ push payload decrypts correctly and contains no personal/financial detail:', decoded);

  // 6. cron run again same day → should NOT re-send (dedup by notifiedFor)
  sent = [];
  await runCron(kv, vapid, today);
  assert.strictEqual(sent.length, 0, 'should not re-send once notified for the same due date');
  console.log('✓ no duplicate push for the same due date');

  // 7. due date changes → should send again
  await handleSync(kv, { endpoint: sub.endpoint, nextDue: '2026-12-04', count: 1 });
  sent = [];
  await runCron(kv, vapid, today);
  assert.strictEqual(sent.length, 1, 'should send again once the due date changes');
  console.log('✓ new push sent when the due date changes');

  console.log('\nAll push-core tests passed.');
}

main().catch(e => { console.error('FAILED:', e); process.exit(1); });
