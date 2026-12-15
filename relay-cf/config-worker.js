// Private line-config mirror: serves CONFIG_JSON only with x-config-token.
export default {
  async fetch(request, env) {
    if (request.headers.get('x-config-token') !== env.CONFIG_TOKEN) {
      return new Response('not found', { status: 404 });
    }
    return new Response(env.CONFIG_JSON, {
      headers: { 'content-type': 'application/json' },
    });
  },
};
