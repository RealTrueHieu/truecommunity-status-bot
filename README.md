# TrueCommunity Status Bot

Tự check **Windows VPS** + [truehieu.pro](https://truehieu.pro), rồi sửa tin ghim `#📡│vps-status`.

Cron GitHub Actions chạy **mỗi 5 phút**. Không cần vào repo để bật tay.

## Làm 1 lần rồi quên

Mở [Settings → Secrets and variables → Actions](https://github.com/RealTrueHieu/truecommunity-status-bot/settings/secrets/actions) → **New repository secret**:

| Name | Value |
|---|---|
| `DISCORD_BOT_TOKEN` | token bot TrueSecurity (reset token cũ đã lộ) |
| `DISCORD_CHANNEL_ID` | `1542359809058283573` |
| `DISCORD_MESSAGE_ID` | `1542362355956977746` |

Xong. GitHub tự chạy. Lần đầu có thể trễ 5–15 phút. Muốn check ngay: [Actions → Status check → Run workflow](https://github.com/RealTrueHieu/truecommunity-status-bot/actions/workflows/status.yml).

Repo **public** nên không tính phút Actions. Mỗi lần chạy ~30 giây rồi tắt — không dính trần 6h.
