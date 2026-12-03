/* Family Points Hub — push core logic.
   Pure functions, no Workers-only or Node-only APIs except Web Crypto + fetch,
   both of which exist in Cloudflare Workers and in Node 19+. This file runs
   unmodified in the real Worker (worker.js) and in the local test harness
   (worker/local-test.js), so the crypto and business logic are tested exactly
   as they will run in production.

   PRIVACY: a subscription record holds ONLY {endpoint, keys, nextDue, count,
   notifiedFor}. No name, no card, no program, no balance, no amount ever
   reaches this file or is stored here. The push payload sent to a phone is a
   fixed generic string — never per-item detail — by design (see sendPush()).
*/

function b64uToBytes(s) {
  s = s.replace(/-/g, '+').replace(/_/g, '/');
  while (s.length % 4) s += '=';
  const bin = atob(s);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}
function bytesToB64u(bytes) {
  let bin = '';
  for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
function concatBytes(...arrs) {
  const len = arrs.reduce((n, a) => n + a.length, 0);
  const out = new Uint8Array(len);
  let o = 0;
  for (const a of arrs) { out.set(a, o); o += a.length; }
  return out;
}
const te = new TextEncoder();

async function hkdf(ikm, salt, info, lengthBytes) {
  const key = await crypto.subtle.importKey('raw', ikm, 'HKDF', false, ['deriveBits']);
  const bits = await crypto.subtle.deriveBits(
    { name: 'HKDF', hash: 'SHA-256', salt, info },
    key,
    lengthBytes * 8
  );
  return new Uint8Array(bits);
}

async function vapidAuthHeader(endpoint, vapidPublicB64u, vapidPrivateD) {
  const url = new URL(endpoint);
  const aud = url.origin;
  const header = { typ: 'JWT', alg: 'ES256' };
  const payload = { aud, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: 'mailto:family-points-hub@example.invalid' };
  const headerB64 = bytesToB64u(te.encode(JSON.stringify(header)));
  const payloadB64 = bytesToB64u(te.encode(JSON.stringify(payload)));
  const signingInput = te.encode(`${headerB64}.${payloadB64}`);

  const pubBytes = b64uToBytes(vapidPublicB64u); // 0x04||x||y, 65 bytes
  const x = bytesToB64u(pubBytes.slice(1, 33));
  const y = bytesToB64u(pubBytes.slice(33, 65));
  const jwk = { kty: 'EC', crv: 'P-256', x, y, d: vapidPrivateD, ext: true };
  const key = await crypto.subtle.importKey('jwk', jwk, { name: 'ECDSA', namedCurve: 'P-256' }, false, ['sign']);
  const sig = await crypto.subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, key, signingInput);
  const sigB64 = bytesToB64u(new Uint8Array(sig));
  const jwt = `${headerB64}.${payloadB64}.${sigB64}`;
  return `vapid t=${jwt}, k=${vapidPublicB64u}`;
}

/* RFC 8291 (Web Push payload encryption) + RFC 8188 (aes128gcm content-coding) */
async function encryptPayload(plaintextObj, subKeys) {
  const plaintext = te.encode(JSON.stringify(plaintextObj));
  const uaPublic = b64uToBytes(subKeys.p256dh); // 65 bytes
  const authSecret = b64uToBytes(subKeys.auth); // 16 bytes

  const asKeyPair = await crypto.subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
  const asPublicRaw = new Uint8Array(await crypto.subtle.exportKey('raw', asKeyPair.publicKey));

  const uaPublicKey = await crypto.subtle.importKey('raw', uaPublic, { name: 'ECDH', namedCurve: 'P-256' }, false, []);
  const ecdhSecret = new Uint8Array(await crypto.subtle.deriveBits({ name: 'ECDH', public: uaPublicKey }, asKeyPair.privateKey, 256));

  const keyInfo = concatBytes(te.encode('WebPush: info\0'), uaPublic, asPublicRaw);
  const ikm = await hkdf(ecdhSecret, authSecret, keyInfo, 32);

  const salt = crypto.getRandomValues(new Uint8Array(16));
  const cekInfo = te.encode('Content-Encoding: aes128gcm\0');
  const nonceInfo = te.encode('Content-Encoding: nonce\0');
  const cek = await hkdf(ikm, salt, cekInfo, 16);
  const nonce = await hkdf(ikm, salt, nonceInfo, 12);

  const recordPlain = concatBytes(plaintext, new Uint8Array([2])); // delimiter, no extra padding needed
  const cekKey = await crypto.subtle.importKey('raw', cek, 'AES-GCM', false, ['encrypt']);
  const ciphertext = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv: nonce }, cekKey, recordPlain));

  const rs = new Uint8Array(4);
  new DataView(rs.buffer).setUint32(0, 4096, false);
  const header = concatBytes(salt, rs, new Uint8Array([asPublicRaw.length]), asPublicRaw);
  return concatBytes(header, ciphertext);
}

async function sendPush(sub, vapid, count) {
  const body = await encryptPayload(
    { title: 'Family Points Hub', body: count === 1 ? 'Something is coming up — open to see what.' : `${count} things are coming up — open to see what.`, tag: 'fph-due' },
    sub.keys
  );
  const auth = await vapidAuthHeader(sub.endpoint, vapid.publicKey, vapid.privateD);
  const res = await fetch(sub.endpoint, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/octet-stream',
      'Content-Encoding': 'aes128gcm',
      'TTL': '259200', // 3 days
      'Authorization': auth
    },
    body
  });
  return res;
}

function keyFor(endpoint) {
  // not cryptographic secrecy — just a stable, non-huge KV key
  let h = 0;
  for (let i = 0; i < endpoint.length; i++) h = (h * 31 + endpoint.charCodeAt(i)) >>> 0;
  return 'sub:' + h.toString(16) + ':' + endpoint.slice(-24).replace(/[^a-zA-Z0-9]/g, '');
}

async function handleSubscribe(kv, body) {
  if (!body || !body.endpoint || !body.keys || !body.keys.p256dh || !body.keys.auth) {
    return { status: 400, body: { error: 'bad subscription' } };
  }
  const rec = { endpoint: body.endpoint, keys: { p256dh: body.keys.p256dh, auth: body.keys.auth }, nextDue: null, count: 0, notifiedFor: null };
  await kv.put(keyFor(body.endpoint), JSON.stringify(rec));
  return { status: 200, body: { ok: true } };
}

async function handleSync(kv, body) {
  if (!body || !body.endpoint) return { status: 400, body: { error: 'missing endpoint' } };
  const k = keyFor(body.endpoint);
  const existingRaw = await kv.get(k);
  if (!existingRaw) return { status: 404, body: { error: 'not subscribed' } };
  const rec = JSON.parse(existingRaw);
  rec.nextDue = (typeof body.nextDue === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(body.nextDue)) ? body.nextDue : null;
  rec.count = Math.max(0, Math.min(999, Number(body.count) || 0));
  if (rec.notifiedFor && rec.notifiedFor !== rec.nextDue) rec.notifiedFor = null; // date changed → allow a fresh notify
  await kv.put(k, JSON.stringify(rec));
  return { status: 200, body: { ok: true } };
}

async function handleUnsubscribe(kv, body) {
  if (!body || !body.endpoint) return { status: 400, body: { error: 'missing endpoint' } };
  await kv.delete(keyFor(body.endpoint));
  return { status: 200, body: { ok: true } };
}

async function runCron(kv, vapid, todayIso) {
  const today = todayIso || new Date().toISOString().slice(0, 10);
  const results = [];
  let cursor;
  do {
    const page = await kv.list(cursor ? { cursor } : undefined);
    for (const entry of page.keys) {
      const raw = await kv.get(entry.name);
      if (!raw) continue;
      const rec = JSON.parse(raw);
      if (!rec.nextDue || rec.count <= 0) continue;
      if (rec.nextDue > addDays(today, 3)) continue; // not due soon enough yet
      if (rec.notifiedFor === rec.nextDue) continue; // already pinged for this date
      try {
        const res = await sendPush(rec, vapid, rec.count);
        if (res.status === 404 || res.status === 410) {
          await kv.delete(entry.name); // subscription expired/gone
          results.push({ key: entry.name, result: 'expired-removed' });
        } else {
          rec.notifiedFor = rec.nextDue;
          await kv.put(entry.name, JSON.stringify(rec));
          results.push({ key: entry.name, result: 'sent', status: res.status });
        }
      } catch (e) {
        results.push({ key: entry.name, result: 'error', message: String(e) });
      }
    }
    cursor = page.list_complete ? undefined : page.cursor;
  } while (cursor);
  return results;
}

function addDays(iso, n) {
  const d = new Date(iso + 'T00:00:00Z');
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

export { handleSubscribe, handleSync, handleUnsubscribe, runCron, sendPush, keyFor, encryptPayload, vapidAuthHeader, b64uToBytes, bytesToB64u };
