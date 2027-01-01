// OAuth proxy για Sveltia/Decap CMS + GitHub (Cloudflare Worker, δωρεάν).
// Secrets: GITHUB_CLIENT_ID, GITHUB_CLIENT_SECRET (από GitHub OAuth App).
// Callback URL στο OAuth App: https://auth.oktonia.org/callback
export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname === "/auth") {
      const p = new URLSearchParams({ client_id: env.GITHUB_CLIENT_ID, scope: "repo,user", state: crypto.randomUUID() });
      return Response.redirect("https://github.com/login/oauth/authorize?" + p, 302);
    }
    if (url.pathname === "/callback") {
      const code = url.searchParams.get("code");
      const r = await fetch("https://github.com/login/oauth/access_token", {
        method: "POST", headers: { "content-type": "application/json", accept: "application/json" },
        body: JSON.stringify({ client_id: env.GITHUB_CLIENT_ID, client_secret: env.GITHUB_CLIENT_SECRET, code }) });
      const { access_token } = await r.json();
      const msg = JSON.stringify({ token: access_token, provider: "github" });
      return new Response(`<script>window.opener.postMessage('authorization:github:success:${msg}', '*');window.close();</script>`,
        { headers: { "content-type": "text/html" } });
    }
    return new Response("ok", { status: 200 });
  }
};
