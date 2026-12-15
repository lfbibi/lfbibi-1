// Cloudflare Workers variant of relay-entry: VLESS-over-WS -> TLS CONNECT
// to upstream URnetwork HTTPS proxy. Second free entry beside Render.
// Config: env.CONFIG_URL (JSON, same shape as relay-entry) fetched with
// 5-min cache, or env.CONFIG_JSON inline secret. TCP only.
import { connect } from 'cloudflare:sockets';

let cache = { at: 0, lines: {} };

async function loadLines(env) {
  if (env.CONFIG_JSON) {
    try { return normalize(JSON.parse(env.CONFIG_JSON)); } catch { return {}; }
  }
  if (!env.CONFIG_URL) return {};
  if (Date.now() - cache.at < 5 * 60 * 1000) return cache.lines;
  try {
    const r = await fetch(env.CONFIG_URL, {
      headers: env.CONFIG_TOKEN ? { 'x-config-token': env.CONFIG_TOKEN } : {},
      signal: AbortSignal.timeout(10000),
    });
    if (r.ok) cache = { at: Date.now(), lines: normalize(await r.json()) };
  } catch {}
  return cache.lines;
}

function normalize(cfg) {
  const out = {};
  for (const [id, l] of Object.entries(cfg.lines || {})) {
    out[l.path || `/ws-${id}`] = l;
  }
  return out;
}

function uuidEq(a, uuid) {
  const hex = String(uuid).replace(/-/g, '');
  if (!/^[0-9a-f]{32}$/i.test(hex)) return false;
  for (let i = 0; i < 16; i++) {
    if (a[i] !== parseInt(hex.substr(i * 2, 2), 16)) return false;
  }
  return true;
}

// Parse VLESS request header; returns {host, port, rest} or null if incomplete/bad.
function parseVless(buf, uuid) {
  if (buf.length < 18) return null;
  if (buf[0] !== 0) return 'bad';
  if (!uuidEq(buf.subarray(1, 17), uuid)) return 'bad';
  const optLen = buf[17];
  let p = 18 + optLen;
  if (buf.length < p + 4) return null;
  const cmd = buf[p]; p += 1;
  if (cmd !== 1) return 'bad'; // TCP only
  const port = (buf[p] << 8) | buf[p + 1]; p += 2;
  const atyp = buf[p]; p += 1;
  let host;
  if (atyp === 1) {
    if (buf.length < p + 4) return null;
    host = [...buf.subarray(p, p + 4)].join('.'); p += 4;
  } else if (atyp === 2) {
    if (buf.length < p + 1) return null;
    const len = buf[p]; p += 1;
    if (buf.length < p + len) return null;
    host = new TextDecoder().decode(buf.subarray(p, p + len)); p += len;
  } else if (atyp === 3) {
    if (buf.length < p + 16) return null;
    const parts = [];
    for (let i = 0; i < 16; i += 2) parts.push(((buf[p + i] << 8) | buf[p + i + 1]).toString(16));
    host = `[${parts.join(':')}]`; p += 16;
  } else return 'bad';
  return { host, port, rest: buf.subarray(p) };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.headers.get('Upgrade') !== 'websocket') {
      return new Response('<!doctype html><title>hello</title><p>hello</p>',
        { headers: { 'content-type': 'text/html' } });
    }
    const lines = await loadLines(env);
    const line = lines[url.pathname];
    if (!line) return new Response('not found', { status: 404 });

    const pair = new WebSocketPair();
    const [client, server] = Object.values(pair);
    server.accept();
    server.binaryType = 'arraybuffer';

    let buf = new Uint8Array(0);
    let upstream = null;
    let writer = null;
    let ready = false;
    const pending = [];

    const closeAll = () => {
      try { server.close(); } catch {}
      try { upstream?.close(); } catch {}
    };

    server.addEventListener('message', async (ev) => {
      const data = new Uint8Array(ev.data);
      if (ready) { pending.push(data); flush(); return; }
      const merged = new Uint8Array(buf.length + data.length);
      merged.set(buf); merged.set(data, buf.length);
      buf = merged;
      if (buf.length > 8192) return closeAll();
      const parsed = parseVless(buf, line.uuid);
      if (!parsed) return;
      if (parsed === 'bad') return closeAll();
      buf = new Uint8Array(0);
      try {
        upstream = connect(
          { hostname: line.ur_host, port: line.ur_port || 443 },
          { secureTransport: 'on', allowHalfOpen: false });
        writer = upstream.writable.getWriter();
        const target = `${parsed.host}:${parsed.port}`;
        await writer.write(new TextEncoder().encode(
          `CONNECT ${target} HTTP/1.1\r\nHost: ${target}\r\nProxy-Connection: keep-alive\r\n\r\n`));
        // Read CONNECT response head
        const reader = upstream.readable.getReader();
        let head = new Uint8Array(0);
        let leftover = null;
        while (true) {
          const { done, value } = await reader.read();
          if (done) return closeAll();
          const m = new Uint8Array(head.length + value.length);
          m.set(head); m.set(value, head.length);
          head = m;
          const text = new TextDecoder().decode(head);
          const idx = text.indexOf('\r\n\r\n');
          if (idx >= 0) {
            if (!/^HTTP\/1\.[01] 200/.test(text)) return closeAll();
            leftover = head.subarray(idx + 4);
            break;
          }
          if (head.length > 16384) return closeAll();
        }
        server.send(new Uint8Array([0, 0])); // VLESS response header
        if (leftover?.length) server.send(leftover);
        ready = true;
        if (parsed.rest.length) pending.push(parsed.rest);
        flush();
        // upstream -> ws
        (async () => {
          try {
            while (true) {
              const { done, value } = await reader.read();
              if (done) break;
              server.send(value);
            }
          } catch {}
          closeAll();
        })();
      } catch { closeAll(); }
    });

    async function flush() {
      while (pending.length && writer) {
        const chunk = pending.shift();
        try { await writer.write(chunk); } catch { return closeAll(); }
      }
    }

    server.addEventListener('close', closeAll);
    server.addEventListener('error', closeAll);
    return new Response(null, { status: 101, webSocket: client });
  },
};
