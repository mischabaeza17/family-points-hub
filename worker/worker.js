/* Cloudflare Worker entry point. Thin HTTP/cron adapter over push-core.js.
   Env vars needed (set in the Cloudflare dashboard, not in this file):
     PUSH_KV          — KV namespace binding (create one, bind it under this name)
     VAPID_PUBLIC     — the VAPID public key (safe to be non-secret, but set as a var either way)
     VAPID_PRIVATE_D  — the VAPID private key's "d" value (SECRET — set as an encrypted secret)
   CORS is locked to the Family Points Hub's own origin(s) below — edit ORIGIN if the site moves.
*/
import { handleSubscribe, handleSync, handleUnsubscribe, runCron } from './push-core.js';

const ALLOWED_ORIGINS = [
  'https://mischabaeza17.github.io',
  'https://claude.ai' // the Claude artifact copy, for testing before a deploy
];

function cors(origin) {
  const ok = ALLOWED_ORIGINS.includes(origin);
  return {
    'Access-Control-Allow-Origin': ok ? origin : 'null',
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type'
  };
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const origin = req.headers.get('Origin') || '';
    const headers = cors(origin);
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers });
    if (req.method !== 'POST') return new Response('not found', { status: 404, headers });

    let body;
    try { body = await req.json(); } catch (e) { return json({ error: 'bad json' }, 400, headers); }

    let result;
    if (url.pathname === '/subscribe') result = await handleSubscribe(env.PUSH_KV, body);
    else if (url.pathname === '/sync') result = await handleSync(env.PUSH_KV, body);
    else if (url.pathname === '/unsubscribe') result = await handleUnsubscribe(env.PUSH_KV, body);
    else return json({ error: 'not found' }, 404, headers);

    return json(result.body, result.status, headers);
  },

  async scheduled(event, env, ctx) {
    const vapid = { publicKey: env.VAPID_PUBLIC, privateD: env.VAPID_PRIVATE_D };
    ctx.waitUntil(runCron(env.PUSH_KV, vapid));
  }
};

function json(obj, status, headers) {
  return new Response(JSON.stringify(obj), { status, headers: { ...headers, 'Content-Type': 'application/json' } });
}
