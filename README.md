# TrueCommunity Status Bot

Tự check **Windows VPS** + [truehieu.pro](https://truehieu.pro), rồi sửa tin ghim `#📡│vps-status`.

**Không nhét bot vào frontend web.** Token Discord sẽ lộ. Dùng **Cloudflare Worker + Cron** (tối thiểu **1 phút**).

## Cloudflare Worker (nên dùng)

1. Cài [Wrangler](https://developers.cloudflare.com/workers/wrangler/install-and-update/): `npm i -g wrangler`
2. Login: `npx wrangler login`
3. Trong folder repo này:

```bash
npx wrangler secret put DISCORD_BOT_TOKEN
# dán token TrueSecurity mới — không commit vào git

npx wrangler deploy
```

Cron `* * * * *` = **mỗi phút** (sàn Cloudflare). Muốn 5 phút: sửa `wrangler.toml` thành `*/5 * * * *` rồi `wrangler deploy` lại.

Test tay:

```bash
curl https://truecommunity-status.<subdomain>.workers.dev/run
```

(Tuỳ chọn) `npx wrangler secret put CRON_SECRET` — lúc đó `/run` cần header `Authorization: Bearer ...`.

Có thể gắn custom domain `status.truehieu.pro` trên Worker. **Không** nhúng script này vào trang chủ truehieu.pro.

## GitHub Actions (dự phòng)

Vẫn còn workflow 5 phút. Cron GitHub trên repo mới hay trễ / không chạy. Nếu đã dùng Cloudflare thì có thể tắt Actions: repo → Actions → Status check → Disable.
