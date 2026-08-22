#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ============================================================
# STARxINJECT Telegram Bot — Railway Deploy
# Wraps all star.py functionality into Telegram commands
# ============================================================

import os
import sys
import asyncio
import tempfile
import shutil
import traceback
import zipfile
import json
from pathlib import Path, PurePath
from typing import Optional, Dict, List

from telegram import (
    Update, Document, InlineKeyboardButton, InlineKeyboardMarkup,
    BotCommand
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters, ConversationHandler
)
from telegram.constants import ParseMode

# ── Inject bot token from env ────────────────────────────────
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
if not BOT_TOKEN:
    print("❌ BOT_TOKEN not set in environment!")
    sys.exit(1)

# ── Authorised users (optional, comma-separated telegram IDs) ─
_AUTH_RAW = os.environ.get("ALLOWED_USERS", "")
ALLOWED_USERS: Optional[set] = None
if _AUTH_RAW.strip():
    try:
        ALLOWED_USERS = {int(x.strip()) for x in _AUTH_RAW.split(",") if x.strip()}
    except ValueError:
        pass

# ── Work dirs ────────────────────────────────────────────────
BASE_WORK = Path("/tmp/starxbot")
BASE_WORK.mkdir(parents=True, exist_ok=True)

# ── States for ConversationHandler ──────────────────────────
(
    ST_IDLE,
    ST_AWAIT_PAK,
    ST_AWAIT_MOD_FILES,
    ST_AWAIT_CSV,
    ST_AWAIT_LUA_FILE,
    ST_AWAIT_LUA_ORIG,
    ST_AWAIT_LUA_COMP,
) = range(7)

# ── Inline keyboard IDs ──────────────────────────────────────
CB_INJECT      = "inject"
CB_LUA_DECOMP  = "lua_decomp"
CB_LUA_RECOMP  = "lua_recomp"
CB_LIST_PAK    = "list_pak"
CB_CLEAN       = "clean"
CB_CANCEL      = "cancel"
CB_CONFIRM_YES = "confirm_yes"
CB_CONFIRM_NO  = "confirm_no"

# ====================================================================
# STAR CORE IMPORT — import everything from star.py in same directory
# ====================================================================
STAR_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(STAR_DIR))

try:
    from star import (
        TencentPakFile,
        PakCrypto,
        bgmi_to_std,
        std_to_bgmi,
        robust_decompile,
        recompile_lua_files,
        _load_bgmi_path_index,
        _resolve_path_from_index,
        _create_star_pak_workspace,
        build_std_variants,
        repack_to_pubg,
        convert_file,
        UNLUAC_JAR,
        JAVA_CMD,
        LUAC_PATH,
        UNPACK_DIR,
        EDIT_DIR,
        REAL_DIR,
        EDIT_DIR,
        SOURCE_DIR,
        LUA_PAK_ROOT,
        CM_ZSTD, CM_ZLIB, CM_NONE,
    )
    STAR_LOADED = True
except ImportError as e:
    STAR_LOADED = False
    STAR_IMPORT_ERR = str(e)

# ====================================================================
# HELPERS
# ====================================================================

def user_dir(user_id: int) -> Path:
    d = BASE_WORK / str(user_id)
    d.mkdir(parents=True, exist_ok=True)
    return d

def user_pak_dir(user_id: int) -> Path:
    d = user_dir(user_id) / "pak"
    d.mkdir(parents=True, exist_ok=True)
    return d

def user_mod_dir(user_id: int) -> Path:
    d = user_dir(user_id) / "mods"
    d.mkdir(parents=True, exist_ok=True)
    return d

def user_lua_dir(user_id: int) -> Path:
    d = user_dir(user_id) / "lua"
    d.mkdir(parents=True, exist_ok=True)
    return d

def user_out_dir(user_id: int) -> Path:
    d = user_dir(user_id) / "output"
    d.mkdir(parents=True, exist_ok=True)
    return d

def cleanup_user(user_id: int):
    d = user_dir(user_id)
    if d.exists():
        shutil.rmtree(d)

def is_authorised(update: Update) -> bool:
    if ALLOWED_USERS is None:
        return True
    return update.effective_user.id in ALLOWED_USERS

def auth_check(func):
    """Decorator — block unauthorised users."""
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        if not is_authorised(update):
            await update.effective_message.reply_text(
                "⛔ *Unauthorised.* Ask the bot owner to add your ID.",
                parse_mode=ParseMode.MARKDOWN
            )
            return ST_IDLE
        return await func(update, context, *args, **kwargs)
    wrapper.__name__ = func.__name__
    return wrapper

async def send_file_safe(update: Update, path: Path, caption: str = ""):
    """Send a file, falling back to document if too large for other types."""
    size = path.stat().st_size
    msg = update.effective_message
    if size > 50 * 1024 * 1024:
        await msg.reply_text(f"⚠️ File too large for Telegram ({size // (1024*1024)} MB). Max 50 MB.")
        return
    with open(path, "rb") as f:
        await msg.reply_document(document=f, filename=path.name, caption=caption)

def build_main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💉 CUSTOM INJECT", callback_data=CB_INJECT)],
        [InlineKeyboardButton("📋 LIST PAK CONTENTS", callback_data=CB_LIST_PAK)],
        [InlineKeyboardButton("🔧 LUA DECOMP", callback_data=CB_LUA_DECOMP),
         InlineKeyboardButton("🔨 LUA RECOMP", callback_data=CB_LUA_RECOMP)],
        [InlineKeyboardButton("🧹 CLEAN SESSION", callback_data=CB_CLEAN)],
    ])

def build_cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data=CB_CANCEL)]])

def build_confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ YES, proceed", callback_data=CB_CONFIRM_YES),
         InlineKeyboardButton("❌ NO, cancel", callback_data=CB_CONFIRM_NO)]
    ])

# ====================================================================
# /START — main menu
# ====================================================================

@auth_check
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not STAR_LOADED:
        await update.message.reply_text(
            f"❌ star.py failed to load:\n`{STAR_IMPORT_ERR}`\n\nMake sure `star.py` is in the same folder as `bot.py`.",
            parse_mode=ParseMode.MARKDOWN
        )
        return ST_IDLE
    context.user_data.clear()
    await update.message.reply_text(
        "⚡ *STARxINJECT BOT* — online\n\nPick an action:",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=build_main_keyboard()
    )
    return ST_IDLE

@auth_check
async def cmd_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.effective_message.reply_text(
        "⚡ *STARxINJECT BOT* — main menu",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=build_main_keyboard()
    )
    return ST_IDLE

# ====================================================================
# CALLBACK ROUTER
# ====================================================================

@auth_check
async def cb_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data

    if data == CB_CANCEL:
        cleanup_user(update.effective_user.id)
        context.user_data.clear()
        await q.edit_message_text("❌ Cancelled. /start to go again.")
        return ST_IDLE

    if data == CB_CLEAN:
        cleanup_user(update.effective_user.id)
        context.user_data.clear()
        await q.edit_message_text("🧹 Session cleaned.", reply_markup=build_main_keyboard())
        return ST_IDLE

    if data == CB_INJECT:
        context.user_data["mode"] = "inject"
        await q.edit_message_text(
            "💉 *CUSTOM INJECT*\n\nSend me your `.pak` file first.",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=build_cancel_kb()
        )
        return ST_AWAIT_PAK

    if data == CB_LIST_PAK:
        context.user_data["mode"] = "list"
        await q.edit_message_text(
            "📋 *LIST PAK CONTENTS*\n\nSend me the `.pak` file to inspect.",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=build_cancel_kb()
        )
        return ST_AWAIT_PAK

    if data == CB_LUA_DECOMP:
        context.user_data["mode"] = "lua_decomp"
        await q.edit_message_text(
            "🔧 *LUA DECOMPILE*\n\nSend me the `.luac` / `.slua` file to decompile.",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=build_cancel_kb()
        )
        return ST_AWAIT_LUA_FILE

    if data == CB_LUA_RECOMP:
        context.user_data["mode"] = "lua_recomp"
        await q.edit_message_text(
            "🔨 *LUA RECOMPILE*\n\nSend the edited `.lua` source file first.",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=build_cancel_kb()
        )
        return ST_AWAIT_LUA_COMP

    if data == CB_CONFIRM_YES:
        return await _run_inject(update, context)

    if data == CB_CONFIRM_NO:
        context.user_data.clear()
        cleanup_user(update.effective_user.id)
        await q.edit_message_text("❌ Inject cancelled.", reply_markup=build_main_keyboard())
        return ST_IDLE

    return ST_IDLE

# ====================================================================
# PAK FILE HANDLER  (used by both inject + list flows)
# ====================================================================

@auth_check
async def recv_pak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    doc: Document = update.message.document
    if not doc:
        await update.message.reply_text("❌ Send a file, not text.")
        return ST_AWAIT_PAK

    fname = doc.file_name or "file.pak"
    if not fname.lower().endswith(".pak"):
        await update.message.reply_text("❌ That doesn't look like a `.pak` file.")
        return ST_AWAIT_PAK

    uid = update.effective_user.id
    pak_dir = user_pak_dir(uid)
    pak_path = pak_dir / fname

    msg = await update.message.reply_text("⬇️ Downloading PAK…")
    tg_file = await doc.get_file()
    await tg_file.download_to_drive(str(pak_path))
    context.user_data["pak_path"] = str(pak_path)

    mode = context.user_data.get("mode", "inject")

    if mode == "list":
        await msg.edit_text("🔍 Reading PAK contents…")
        await _do_list_pak(update, context, pak_path, msg)
        return ST_IDLE

    # inject mode
    await msg.edit_text(
        f"✅ PAK saved: `{fname}` ({pak_path.stat().st_size // 1024} KB)\n\n"
        "Now send me your **mod files** (one or more documents).\n"
        "When done, send `/done` to continue.\n\n"
        "_Optional: also send `BGMI.csv` for auto path resolution._",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=build_cancel_kb()
    )
    context.user_data["mod_files"] = []
    return ST_AWAIT_MOD_FILES

# ====================================================================
# MOD FILES + OPTIONAL CSV HANDLER
# ====================================================================

@auth_check
async def recv_mod_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    doc: Document = update.message.document
    if not doc:
        await update.message.reply_text("❌ Send a file document.")
        return ST_AWAIT_MOD_FILES

    uid = update.effective_user.id
    mod_dir = user_mod_dir(uid)
    fname = doc.file_name or f"modfile_{len(context.user_data.get('mod_files', []))}"
    dest = mod_dir / fname

    if fname.lower() == "bgmi.csv":
        # treat as index CSV
        tg_file = await doc.get_file()
        csv_path = user_dir(uid) / "BGMI.csv"
        await tg_file.download_to_drive(str(csv_path))
        context.user_data["csv_path"] = str(csv_path)
        await update.message.reply_text(f"✅ BGMI.csv received — auto path resolution enabled.")
        return ST_AWAIT_MOD_FILES

    tg_file = await doc.get_file()
    await tg_file.download_to_drive(str(dest))
    context.user_data.setdefault("mod_files", []).append(str(dest))
    count = len(context.user_data["mod_files"])
    await update.message.reply_text(
        f"✅ `{fname}` received ({dest.stat().st_size // 1024} KB) — *{count} mod file(s)* so far.\n"
        "Send more files or `/done` when ready.",
        parse_mode=ParseMode.MARKDOWN
    )
    return ST_AWAIT_MOD_FILES

@auth_check
async def cmd_done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    mod_files = context.user_data.get("mod_files", [])
    if not mod_files:
        await update.message.reply_text("❌ No mod files received yet.")
        return ST_AWAIT_MOD_FILES

    pak_path = context.user_data.get("pak_path")
    if not pak_path:
        await update.message.reply_text("❌ No PAK file loaded. /start again.")
        return ST_IDLE

    lines = "\n".join(f"• `{Path(f).name}`" for f in mod_files)
    await update.message.reply_text(
        f"📦 Ready to inject *{len(mod_files)} file(s)* into `{Path(pak_path).name}`:\n{lines}\n\nProceed?",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=build_confirm_kb()
    )
    return ST_AWAIT_MOD_FILES

# ====================================================================
# RUN INJECT (core logic)
# ====================================================================

async def _run_inject(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    uid = update.effective_user.id
    pak_path_str = context.user_data.get("pak_path")
    mod_files = context.user_data.get("mod_files", [])
    csv_path_str = context.user_data.get("csv_path")

    if not pak_path_str or not mod_files:
        await q.edit_message_text("❌ Missing PAK or mod files. /start again.")
        return ST_IDLE

    await q.edit_message_text("⚙️ Running inject… please wait.")

    try:
        pak_path = PurePath(pak_path_str)
        pak = TencentPakFile(pak_path)
        dominant = pak.detect_dominant_style()

        # Load BGMI index
        if csv_path_str and Path(csv_path_str).exists():
            import csv as _csv
            bgmi_index: Dict[str, List[str]] = {}
            with open(csv_path_str, "r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    line = line.strip()
                    if not line or line.lower() == "filepath":
                        continue
                    internal = line.replace("\\", "/").lstrip("/")
                    fname = Path(internal).name.lower()
                    bgmi_index.setdefault(fname, []).append(internal)
        else:
            bgmi_index = {}

        resolution_cache: Dict[str, str] = {}
        inject_plan = []

        for mod_f in mod_files:
            f = Path(mod_f)
            internal_path: Optional[str] = None
            if bgmi_index:
                internal_path = _resolve_path_from_index(f, bgmi_index, resolution_cache)
            if not internal_path:
                # fallback: drop into Content/Lua/
                internal_path = f"Content/Lua/{f.name}"

            inject_plan.append({
                "src_path":      f,
                "internal_path": internal_path,
                "comp_method":   dominant["comp_method"],
                "enc_method":    dominant["enc_method"],
                "encrypted":     dominant["encrypted"],
                "block_size":    dominant["block_size"],
            })

        out_dir = user_out_dir(uid)
        out_pak = out_dir / Path(pak_path_str).name
        pak.inject_files(inject_plan, out_pak)

        size_kb = out_pak.stat().st_size // 1024
        await q.edit_message_text(
            f"✅ *INJECT COMPLETE!*\n"
            f"• Files injected: `{len(inject_plan)}`\n"
            f"• Output: `{out_pak.name}` ({size_kb} KB)\n\n"
            "Uploading…",
            parse_mode=ParseMode.MARKDOWN
        )
        await send_file_safe(update, out_pak, caption=f"✅ Modded PAK — {len(inject_plan)} file(s) injected")

    except Exception as e:
        tb = traceback.format_exc()
        await q.edit_message_text(
            f"❌ *Inject failed:*\n`{type(e).__name__}: {e}`",
            parse_mode=ParseMode.MARKDOWN
        )
        print(tb)

    finally:
        cleanup_user(uid)
        context.user_data.clear()

    await update.effective_message.reply_text("Back to menu:", reply_markup=build_main_keyboard())
    return ST_IDLE

# ====================================================================
# LIST PAK CONTENTS
# ====================================================================

async def _do_list_pak(update, context, pak_path: Path, status_msg):
    uid = update.effective_user.id
    try:
        pak = TencentPakFile(PurePath(pak_path))
        paths = pak.list_existing_paths()

        # Write to a text file (could be thousands of entries)
        out_dir = user_out_dir(uid)
        out_txt = out_dir / f"{pak_path.stem}_contents.txt"
        with open(out_txt, "w", encoding="utf-8") as f:
            f.write(f"PAK: {pak_path.name}\n")
            f.write(f"Total files: {len(paths)}\n")
            f.write("=" * 60 + "\n")
            for i, p in enumerate(paths, 1):
                f.write(f"{i:>6}.  {p}\n")

        await status_msg.edit_text(
            f"📋 *{pak_path.name}* — `{len(paths):,}` files found.",
            parse_mode=ParseMode.MARKDOWN
        )
        await send_file_safe(update, out_txt, caption=f"📋 {len(paths):,} entries in {pak_path.name}")

    except Exception as e:
        await status_msg.edit_text(f"❌ Error reading PAK:\n`{e}`", parse_mode=ParseMode.MARKDOWN)
    finally:
        cleanup_user(uid)
        context.user_data.clear()

    await update.effective_message.reply_text("Back to menu:", reply_markup=build_main_keyboard())

# ====================================================================
# LUA DECOMPILE FLOW
# ====================================================================

@auth_check
async def recv_lua_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    doc: Document = update.message.document
    if not doc:
        await update.message.reply_text("❌ Send the `.luac` / `.slua` file.")
        return ST_AWAIT_LUA_FILE

    uid = update.effective_user.id
    fname = doc.file_name or "file.luac"
    lua_dir = user_lua_dir(uid)
    real_dir = lua_dir / "LUA_ORIGINAL"
    real_dir.mkdir(parents=True, exist_ok=True)
    dest = real_dir / fname

    msg = await update.message.reply_text("⬇️ Downloading Lua bytecode…")
    tg_file = await doc.get_file()
    await tg_file.download_to_drive(str(dest))
    context.user_data["lua_encrypted"] = str(dest)

    await msg.edit_text(f"✅ `{fname}` received.\n\n⚙️ Decompiling…", parse_mode=ParseMode.MARKDOWN)

    out_dir = user_out_dir(uid)
    unluac_jar = str(STAR_DIR / "SOURCE" / "unluac_patched.jar")
    if not Path(unluac_jar).exists():
        unluac_jar = str(STAR_DIR / "SOURCE" / "unluac.jar")

    with tempfile.TemporaryDirectory(prefix="bgmi_dec_") as tmp_dir:
        ok, result, variants = robust_decompile(str(dest), str(out_dir), tmp_dir)

    if ok:
        out_lua = Path(result)
        await msg.edit_text(
            f"✅ *Decompile successful!*\n• Used variant: `{variants[0] if variants else 'default'}`",
            parse_mode=ParseMode.MARKDOWN
        )
        await send_file_safe(update, out_lua, caption=f"✅ Decompiled: {out_lua.name}")
    else:
        # Send the raw std bytecode at minimum so user can try manually
        await msg.edit_text(
            f"⚠️ *Decompile failed.* Sending best-effort std bytecode for manual inspection.",
            parse_mode=ParseMode.MARKDOWN
        )
        # Build and send first std variant
        variants_data = build_std_variants(str(dest))
        if variants_data:
            vname, vdata = variants_data[0]
            tmp_out = out_dir / f"{Path(fname).stem}_{vname}.std.luac"
            tmp_out.write_bytes(vdata)
            await send_file_safe(update, tmp_out, caption=f"🔎 std variant: {vname}")

    cleanup_user(uid)
    context.user_data.clear()
    await update.effective_message.reply_text("Back to menu:", reply_markup=build_main_keyboard())
    return ST_IDLE

# ====================================================================
# LUA RECOMPILE FLOW — recv edited .lua → then recv original .luac
# ====================================================================

@auth_check
async def recv_lua_comp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Step 1: receive the edited .lua source."""
    doc: Document = update.message.document
    if not doc:
        await update.message.reply_text("❌ Send the edited `.lua` source file.")
        return ST_AWAIT_LUA_COMP

    uid = update.effective_user.id
    fname = doc.file_name or "edited.lua"
    lua_dir = user_lua_dir(uid)
    edit_dir = lua_dir / "LUA_EDIT"
    edit_dir.mkdir(parents=True, exist_ok=True)
    dest = edit_dir / fname

    tg_file = await doc.get_file()
    await tg_file.download_to_drive(str(dest))
    context.user_data["lua_edited"] = str(dest)

    await update.message.reply_text(
        f"✅ Edited source `{fname}` received.\n\n"
        "Now send the **original `.luac` / `.slua`** file (needed to preserve the BGMI header).",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=build_cancel_kb()
    )
    return ST_AWAIT_LUA_ORIG

@auth_check
async def recv_lua_orig(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Step 2: receive the original encrypted .luac."""
    doc: Document = update.message.document
    if not doc:
        await update.message.reply_text("❌ Send the original `.luac` / `.slua` file.")
        return ST_AWAIT_LUA_ORIG

    uid = update.effective_user.id
    fname = doc.file_name or "original.luac"
    lua_dir = user_lua_dir(uid)
    real_dir = lua_dir / "LUA_ORIGINAL"
    real_dir.mkdir(parents=True, exist_ok=True)
    dest = real_dir / fname

    msg = await update.message.reply_text("⬇️ Downloading original Lua bytecode…")
    tg_file = await doc.get_file()
    await tg_file.download_to_drive(str(dest))
    context.user_data["lua_original"] = str(dest)

    edited_path = context.user_data.get("lua_edited")
    if not edited_path:
        await msg.edit_text("❌ Edited source lost. /start again.")
        cleanup_user(uid)
        return ST_IDLE

    await msg.edit_text("⚙️ Compiling and repacking to BGMI format…")

    out_dir = user_out_dir(uid)
    base = Path(edited_path).stem

    # Step A: luac → std bytecode
    temp_std = str(out_dir / f"{base}_temp_std.luac")
    luac_cmd = [LUAC_PATH, "-s", "-o", temp_std, edited_path]

    import subprocess
    try:
        res = subprocess.run(luac_cmd, capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        await msg.edit_text("❌ luac compilation timed out.")
        cleanup_user(uid)
        context.user_data.clear()
        return ST_IDLE

    if res.returncode != 0 or not Path(temp_std).exists():
        err = res.stderr.strip() or res.stdout.strip() or "unknown error"
        await msg.edit_text(
            f"❌ *luac compilation failed:*\n`{err}`",
            parse_mode=ParseMode.MARKDOWN
        )
        cleanup_user(uid)
        context.user_data.clear()
        await update.effective_message.reply_text("Back to menu:", reply_markup=build_main_keyboard())
        return ST_IDLE

    # Step B: std → BGMI repack
    out_luac = out_dir / f"{base}.luac"
    ok, errmsg = repack_to_pubg(
        temp_std,
        str(dest),
        str(out_luac),
        pad_to_size=dest.stat().st_size
    )

    if Path(temp_std).exists():
        Path(temp_std).unlink(missing_ok=True)

    if ok:
        await msg.edit_text(
            f"✅ *Recompile & Repack successful!*\n• Output: `{out_luac.name}` ({out_luac.stat().st_size:,} bytes)",
            parse_mode=ParseMode.MARKDOWN
        )
        await send_file_safe(update, out_luac, caption=f"✅ Repacked BGMI Lua: {out_luac.name}")
    else:
        await msg.edit_text(
            f"❌ *Repack failed:* `{errmsg}`",
            parse_mode=ParseMode.MARKDOWN
        )

    cleanup_user(uid)
    context.user_data.clear()
    await update.effective_message.reply_text("Back to menu:", reply_markup=build_main_keyboard())
    return ST_IDLE

# ====================================================================
# FALLBACK / UNKNOWN
# ====================================================================

async def fallback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❓ Use /start or tap a menu button.", reply_markup=build_main_keyboard())
    return ST_IDLE

# ====================================================================
# MAIN
# ====================================================================

def main():
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    conv = ConversationHandler(
        entry_points=[
            CommandHandler("start", cmd_start),
            CommandHandler("menu", cmd_menu),
        ],
        states={
            ST_IDLE: [
                CommandHandler("start", cmd_start),
                CommandHandler("menu", cmd_menu),
                CallbackQueryHandler(cb_router),
            ],
            ST_AWAIT_PAK: [
                MessageHandler(filters.Document.ALL, recv_pak),
                CallbackQueryHandler(cb_router),
            ],
            ST_AWAIT_MOD_FILES: [
                MessageHandler(filters.Document.ALL, recv_mod_file),
                CommandHandler("done", cmd_done),
                CallbackQueryHandler(cb_router),
            ],
            ST_AWAIT_LUA_FILE: [
                MessageHandler(filters.Document.ALL, recv_lua_file),
                CallbackQueryHandler(cb_router),
            ],
            ST_AWAIT_LUA_COMP: [
                MessageHandler(filters.Document.ALL, recv_lua_comp),
                CallbackQueryHandler(cb_router),
            ],
            ST_AWAIT_LUA_ORIG: [
                MessageHandler(filters.Document.ALL, recv_lua_orig),
                CallbackQueryHandler(cb_router),
            ],
        },
        fallbacks=[
            CommandHandler("start", cmd_start),
            CommandHandler("menu", cmd_menu),
            MessageHandler(filters.ALL, fallback),
            CallbackQueryHandler(cb_router),
        ],
        per_user=True,
        per_chat=True,
        allow_reentry=True,
    )

    app.add_handler(conv)

    print("🚀 STARxINJECT Bot starting…")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
