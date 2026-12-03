/* Family Points Hub — push worker. Single-file bundle for pasting into
   Cloudflare's Quick Edit. Self-manages its VAPID keypair in KV, so no
   private key ever needs to be pasted into a form or committed to git.

   Endpoints:
     POST /subscribe     — body: {endpoint, keys:{p256dh,auth}}  → stores sub
     POST /sync          — body: {endpoint, nextDue, count}      → updates sub
     POST /unsubscribe   — body: {endpoint}                      → removes sub
     GET  /pubkey        — returns {publicKey} (base64url, 87 chars)
                            Generates+stores keypair on first call.

   Bindings (set in dashboard → Settings → Variables and Bindings):
     PUSH_KV  — KV namespace binding
   Cron (set in dashboard → Settings → Triggers → Cron Triggers):
     0 13 * * *  — daily at 13:00 UTC (early morning US), checks whose next
                   due item is within 3 days and sends one generic ping.

   Allowed origins: Miguel's deployed site + Claude artifact host (for testing).
*/

const ALLOWED_ORIGINS = [
  'https://mischabaeza17.github.io',
  'https://claude.ai'
];

/* Known push-service hosts — a /subscribe body's endpoint must land on one of these.
   This blocks SSRF-style abuse where an attacker posts an arbitrary URL to make the
   cron POST to it. */
const PUSH_HOST_RE = /^https:\/\/([a-z0-9-]+\.)*(push\.services\.mozilla\.com|googleapis\.com|windows\.com|apple\.com|push\.apple\.com|wns\.windows\.com|api\.push\.apple\.com)\/[^\s]*$/;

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
  const bits = await crypto.subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt, info }, key, lengthBytes * 8);
  return new Uint8Array(bits);
}

/* VAPID keypair: generated and stored on first /pubkey hit, reused forever
   after. Stored as a plain JSON JWK in KV (encrypted at rest). */
async function getOrInitVapid(kv) {
  const existing = await kv.get('vapid:jwk');
  if (existing) return JSON.parse(existing);
  const kp = await crypto.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']);
  const privJwk = await crypto.subtle.exportKey('jwk', kp.privateKey);
  const pubRaw = new Uint8Array(await crypto.subtle.exportKey('raw', kp.publicKey));
  const v = { publicKey: bytesToB64u(pubRaw), privJwk: { kty: 'EC', crv: 'P-256', x: privJwk.x, y: privJwk.y, d: privJwk.d, ext: true } };
  await kv.put('vapid:jwk', JSON.stringify(v));
  return v;
}

async function vapidAuthHeader(endpoint, vapid) {
  const url = new URL(endpoint);
  const aud = url.origin;
  const header = { typ: 'JWT', alg: 'ES256' };
  const payload = { aud, exp: Math.floor(Date.now() / 1000) + 12 * 3600, sub: 'mailto:family-points-hub@example.invalid' };
  const headerB64 = bytesToB64u(te.encode(JSON.stringify(header)));
  const payloadB64 = bytesToB64u(te.encode(JSON.stringify(payload)));
  const signingInput = te.encode(`${headerB64}.${payloadB64}`);
  const key = await crypto.subtle.importKey('jwk', vapid.privJwk, { name: 'ECDSA', namedCurve: 'P-256' }, false, ['sign']);
  const sig = await crypto.subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, key, signingInput);
  return `vapid t=${headerB64}.${payloadB64}.${bytesToB64u(new Uint8Array(sig))}, k=${vapid.publicKey}`;
}

async function encryptPayload(plaintextObj, subKeys) {
  const plaintext = te.encode(JSON.stringify(plaintextObj));
  const uaPublic = b64uToBytes(subKeys.p256dh);
  const authSecret = b64uToBytes(subKeys.auth);
  const asKeyPair = await crypto.subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
  const asPublicRaw = new Uint8Array(await crypto.subtle.exportKey('raw', asKeyPair.publicKey));
  const uaPublicKey = await crypto.subtle.importKey('raw', uaPublic, { name: 'ECDH', namedCurve: 'P-256' }, false, []);
  const ecdhSecret = new Uint8Array(await crypto.subtle.deriveBits({ name: 'ECDH', public: uaPublicKey }, asKeyPair.privateKey, 256));
  const keyInfo = concatBytes(te.encode('WebPush: info\0'), uaPublic, asPublicRaw);
  const ikm = await hkdf(ecdhSecret, authSecret, keyInfo, 32);
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const cek = await hkdf(ikm, salt, te.encode('Content-Encoding: aes128gcm\0'), 16);
  const nonce = await hkdf(ikm, salt, te.encode('Content-Encoding: nonce\0'), 12);
  const recordPlain = concatBytes(plaintext, new Uint8Array([2]));
  const cekKey = await crypto.subtle.importKey('raw', cek, 'AES-GCM', false, ['encrypt']);
  const ciphertext = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv: nonce }, cekKey, recordPlain));
  const rs = new Uint8Array(4);
  new DataView(rs.buffer).setUint32(0, 4096, false);
  const header = concatBytes(salt, rs, new Uint8Array([asPublicRaw.length]), asPublicRaw);
  return concatBytes(header, ciphertext);
}

async function sendPush(sub, vapid, count) {
  const body = await encryptPayload({
    title: 'Family Points Hub',
    body: count === 1 ? "Something's coming up — open to see what." : `${count} things are coming up — open to see what.`,
    tag: 'fph-due'
  }, sub.keys);
  const auth = await vapidAuthHeader(sub.endpoint, vapid);
  return fetch(sub.endpoint, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/octet-stream',
      'Content-Encoding': 'aes128gcm',
      'TTL': '259200',
      'Authorization': auth
    },
    body
  });
}

async function keyFor(endpoint) {
  const buf = new TextEncoder().encode(endpoint);
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', buf));
  let hex = '';
  for (let i = 0; i < 16; i++) hex += hash[i].toString(16).padStart(2, '0');
  return 'sub:' + hex;
}

function cors(origin) {
  const ok = ALLOWED_ORIGINS.includes(origin);
  return {
    'Access-Control-Allow-Origin': ok ? origin : 'null',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type'
  };
}
function j(obj, status, headers) {
  return new Response(JSON.stringify(obj), { status, headers: { ...headers, 'Content-Type': 'application/json' } });
}

function addDays(iso, n) {
  const d = new Date(iso + 'T00:00:00Z');
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

async function runCron(kv) {
  const vapid = await getOrInitVapid(kv);
  const today = new Date().toISOString().slice(0, 10);
  let cursor;
  do {
    const page = await kv.list({ prefix: 'sub:', cursor });
    for (const entry of page.keys) {
      const raw = await kv.get(entry.name);
      if (!raw) continue;
      const rec = JSON.parse(raw);
      if (!rec.nextDue || rec.count <= 0) continue;
      if (rec.nextDue > addDays(today, 3)) continue;
      if (rec.notifiedFor === rec.nextDue) continue;
      try {
        const res = await sendPush(rec, vapid, rec.count);
        if (res.status === 404 || res.status === 410) {
          await kv.delete(entry.name);
        } else {
          rec.notifiedFor = rec.nextDue;
          await kv.put(entry.name, JSON.stringify(rec));
        }
      } catch (e) { /* subscription dead or push service down — skip */ }
    }
    cursor = page.list_complete ? undefined : page.cursor;
  } while (cursor);
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const origin = req.headers.get('Origin') || '';
    const headers = cors(origin);
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers });

    if (req.method === 'GET' && url.pathname === '/pubkey') {
      const vapid = await getOrInitVapid(env.PUSH_KV);
      return j({ publicKey: vapid.publicKey }, 200, headers);
    }
    if (req.method === 'GET' && url.pathname === '/') {
      return new Response('Family Points Hub push worker — see GitHub for source.', { status: 200, headers });
    }
    if (req.method !== 'POST') return new Response('not found', { status: 404, headers });

    /* Origin allow-list: reject state-changing POSTs that don't come from the deployed
       sites. Browsers send Origin; a curl can spoof it, but the endpoint-host check
       below stops the main abuse (writing arbitrary endpoints to KV). */
    if (!ALLOWED_ORIGINS.includes(origin)) return j({ error: 'forbidden origin' }, 403, headers);

    let body;
    try { body = await req.json(); } catch (e) { return j({ error: 'bad json' }, 400, headers); }

    if (url.pathname === '/subscribe') {
      if (!body || !body.endpoint || !body.keys || !body.keys.p256dh || !body.keys.auth) return j({ error: 'bad subscription' }, 400, headers);
      if (!PUSH_HOST_RE.test(body.endpoint)) return j({ error: 'endpoint must be a known push service' }, 400, headers);
      if (body.endpoint.length > 1024) return j({ error: 'endpoint too long' }, 400, headers);
      if (body.keys.p256dh.length > 200 || body.keys.auth.length > 50) return j({ error: 'keys malformed' }, 400, headers);
      await env.PUSH_KV.put(await keyFor(body.endpoint), JSON.stringify({ endpoint: body.endpoint, keys: { p256dh: body.keys.p256dh, auth: body.keys.auth }, nextDue: null, count: 0, notifiedFor: null }));
      return j({ ok: true }, 200, headers);
    }
    if (url.pathname === '/sync') {
      if (!body || !body.endpoint) return j({ error: 'missing endpoint' }, 400, headers);
      const k = await keyFor(body.endpoint);
      const existing = await env.PUSH_KV.get(k);
      if (!existing) return j({ error: 'not subscribed' }, 404, headers);
      const rec = JSON.parse(existing);
      rec.nextDue = (typeof body.nextDue === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(body.nextDue)) ? body.nextDue : null;
      rec.count = Math.max(0, Math.min(999, Number(body.count) || 0));
      if (rec.notifiedFor && rec.notifiedFor !== rec.nextDue) rec.notifiedFor = null;
      await env.PUSH_KV.put(k, JSON.stringify(rec));
      return j({ ok: true }, 200, headers);
    }
    if (url.pathname === '/unsubscribe') {
      if (!body || !body.endpoint) return j({ error: 'missing endpoint' }, 400, headers);
      await env.PUSH_KV.delete(await keyFor(body.endpoint));
      return j({ ok: true }, 200, headers);
    }
    return j({ error: 'not found' }, 404, headers);
  },

  async scheduled(event, env, ctx) {
    ctx.waitUntil(runCron(env.PUSH_KV));
  }
};
