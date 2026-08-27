const API = "https://discord.com/api/v10";

function envStr(env, key, fallback = "") {
  const v = env[key];
  return (v == null || v === "" ? fallback : String(v)).trim();
}

async function probe(url) {
  const t0 = Date.now();
  try {
    const res = await fetch(url, {
      method: "GET",
      redirect: "follow",
      headers: { "User-Agent": "TrueCommunity-Status/1.0" },
    });
    await res.arrayBuffer();
    const ms = Date.now() - t0;
    const code = res.status;
    return { ok: code >= 200 && code < 400, code, ms, error: null };
  } catch (e) {
    return {
      ok: false,
      code: null,
      ms: Date.now() - t0,
      error: e && e.name ? e.name : "FetchError",
    };
  }
}

function fmt(name, result) {
  if (result.ok) {
    return {
      name: `✅ ${name}`,
      value: `Operational · HTTP ${result.code} · ${result.ms}ms`,
    };
  }
  const err = result.error || (result.code ? `HTTP ${result.code}` : "unreachable");
  return {
    name: `❌ ${name}`,
    value: `Outage · ${err} · ${result.ms}ms`,
  };
}

function embed(windows, website, siteUrl) {
  const unix = Math.floor(Date.now() / 1000);
  const allOk = Boolean(windows.ok && website.ok);
  const w = fmt("Windows VPS", windows);
  const s = fmt("Website", website);
  const vn = new Date(Date.now() + 7 * 3600 * 1000);
  const pad = (n) => String(n).padStart(2, "0");
  const stamp = `${pad(vn.getUTCHours())}:${pad(vn.getUTCMinutes())} ${pad(vn.getUTCDate())}/${pad(vn.getUTCMonth() + 1)}/${vn.getUTCFullYear()}`;
  return {
    title: "📡 Status",
    description: `Auto-check · cập nhật <t:${unix}:R> · <t:${unix}:F>`,
    color: allOk ? 5763719 : 15548997,
    fields: [
      { name: w.name, value: w.value, inline: true },
      { name: s.name, value: `[truehieu.pro](${siteUrl})\n${s.value}`, inline: true },
    ],
    footer: { text: `TrueCommunity • ${stamp} (GMT+7)` },
  };
}

async function runCheck(env) {
  const token = envStr(env, "DISCORD_BOT_TOKEN");
  const channelId = envStr(env, "DISCORD_CHANNEL_ID", "1542359809058283573");
  const messageId = envStr(env, "DISCORD_MESSAGE_ID", "1542362355956977746");
  const siteUrl = envStr(env, "WEBSITE_URL", "https://truehieu.pro");
  const windowsUrl = envStr(env, "WINDOWS_HEALTH_URL");
  if (!token) throw new Error("Missing DISCORD_BOT_TOKEN");

  const website = await probe(siteUrl);
  const windows = windowsUrl ? await probe(windowsUrl) : { ...website };
  const body = {
    content: "",
    embeds: [embed(windows, website, siteUrl)],
  };
  const res = await fetch(`${API}/channels/${channelId}/messages/${messageId}`, {
    method: "PATCH",
    headers: {
      Authorization: `Bot ${token}`,
      "User-Agent": "TrueCommunity-Status/1.0",
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });
  const text = await res.text();
  return {
    discord: res.status,
    windows: windows.ok,
    website: website.ok,
    w_ms: windows.ms,
    s_ms: website.ms,
    error: res.ok ? null : text.slice(0, 300),
  };
}

export default {
  async scheduled(_event, env, _ctx) {
    const result = await runCheck(env);
    console.log(JSON.stringify(result));
    if (result.discord !== 200) throw new Error(`Discord ${result.discord}`);
  },

  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/healthz" || url.pathname === "/") {
      return new Response(JSON.stringify({ status: "ok" }), {
        headers: { "Content-Type": "application/json" },
      });
    }
    if (url.pathname === "/run") {
      const secret = envStr(env, "CRON_SECRET");
      const got = (request.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
      if (secret && got !== secret) {
        return new Response("unauthorized", { status: 401 });
      }
      const result = await runCheck(env);
      return new Response(JSON.stringify(result), {
        status: result.discord === 200 ? 200 : 502,
        headers: { "Content-Type": "application/json" },
      });
    }
    return new Response("not found", { status: 404 });
  },
};
