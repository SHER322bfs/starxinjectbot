# STARxINJECT Telegram Bot

BGMI PAK injector + Lua decompile/recompile — now on Telegram.

## Folder Structure

```
starxbot/
├── bot.py              ← Telegram bot (this)
├── star.py             ← YOUR TOOL (copy here)
├── requirements.txt
├── Procfile
├── railway.toml
├── nixpacks.toml
├── README.md
└── SOURCE/
    └── unluac_patched.jar   ← needed for Lua decompile
```

---

## Step 1 — Get a Bot Token

1. Open Telegram → search `@BotFather`
2. Send `/newbot` → follow prompts → copy the **token**

---

## Step 2 — Push to GitHub

```bash
git init
git add .
git commit -m "STARxINJECT bot init"
git remote add origin https://github.com/YOUR_USER/starxinject-bot.git
git push -u origin main
```

> ⚠️ Do NOT commit `.env` or your token!

---

## Step 3 — Deploy on Railway

1. Go to [railway.app](https://railway.app) → **New Project** → **Deploy from GitHub repo**
2. Select your repo
3. Railway auto-detects `nixpacks.toml` — no extra config needed

---

## Step 4 — Set Environment Variables on Railway

In your Railway project → **Variables** tab → add:

| Variable | Value |
|---|---|
| `BOT_TOKEN` | `123456:ABC-your-bot-token` |
| `ALLOWED_USERS` | `123456789,987654321` (your Telegram user IDs, comma-separated) — **leave blank to allow everyone** |

---

## Step 5 — Deploy

Railway auto-deploys on every `git push`. Check **Logs** tab to confirm the bot starts with:

```
🚀 STARxINJECT Bot starting…
```

---

## Bot Commands

| Command | Action |
|---|---|
| `/start` | Main menu |
| `/menu` | Main menu |
| `/done` | Finish sending mod files (inject flow) |

### Inline Menu Flow

```
💉 CUSTOM INJECT
  → Send .pak file
  → Send mod files (one by one)
  → Optionally send BGMI.csv for auto path resolution
  → /done → confirm → get modded .pak back

📋 LIST PAK CONTENTS
  → Send .pak → get contents .txt back

🔧 LUA DECOMP
  → Send .luac/.slua → get .lua source back

🔨 LUA RECOMP
  → Send edited .lua → send original .luac → get repacked .luac back

🧹 CLEAN SESSION
  → Wipes your temp files
```

---

## Notes

- Files over 50 MB can't be sent via Telegram (Telegram limit)
- `unluac_patched.jar` must be in `SOURCE/` for Lua decompile to work
- Java 17 is installed via nixpacks automatically
- Each user gets their own isolated temp folder — sessions don't interfere
