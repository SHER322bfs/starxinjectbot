#!/data/data/com.termux/files/usr/bin/python3
# -*- coding: utf-8 -*-
# ============================================================
# STARxINJECT v1.0 — Standalone Custom Inject Tool
# For Termux (Android)
# ============================================================

import itertools as it
import math
import struct
import shutil
import os
import sys
import hashlib
import subprocess
import zlib
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import PurePath, Path
from typing import List, Dict, Tuple, Optional, Any, Union
import time
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table
from rich import print as rprint
from rich.markup import escape
import gmalg
from datetime import datetime
from collections import Counter
import colorsys
import tempfile
import traceback
from rich.box import ROUNDED, HEAVY, DOUBLE
from Crypto.Util.Padding import pad, unpad
from Crypto.Cipher import AES
from Crypto.Cipher.AES import MODE_CBC
from Crypto.Hash import SHA1
try:
    from zstandard import ZstdDecompressor, ZstdCompressionDict, DICT_TYPE_AUTO, ZstdCompressor
except ImportError:
    print("zstandard not found. Installing...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "zstandard"])
    from zstandard import ZstdDecompressor, ZstdCompressionDict, DICT_TYPE_AUTO, ZstdCompressor
from colorama import init, Fore, Style, Back
init(autoreset=True)

console = Console()

if sys.version_info >= (3, 14):
    console.print("[yellow]⚠ Python 3.14 detected - some packages may need manual install[/yellow]")

try:
    from itertools import batched
except ImportError:
    import itertools as _itertools
    def batched(iterable, n):
        if n < 1:
            raise ValueError('n must be at least one')
        it = iter(iterable)
        while True:
            batch = tuple(_itertools.islice(it, n))
            if not batch:
                break
            yield batch

BASE_DIR = Path("/storage/emulated/0/Download/STARxINJECT")

MAGENTA = "\033[1;35m"
CYAN    = "\033[1;36m"
YELLOW  = "\033[1;33m"
GREEN   = "\033[1;32m"
RED     = "\033[1;31m"
WHITE   = "\033[1;37m"
BLUE    = "\033[1;34m"
RESET   = "\033[0m"
BOLD    = "\033[1m"
DIM     = "\033[2m"

def flush_stdin():
    """Flush any lingering input from stdin"""
    try:
        import termios
        termios.tcflush(sys.stdin.fileno(), termios.TCIFLUSH)
    except:
        pass
    try:
        import select
        if select.select([sys.stdin], [], [], 0.1)[0]:
            sys.stdin.read()
    except:
        pass

def safe_input(prompt: str = "") -> str:
    """Safe input function that properly handles stdin"""
    try:
        return input(prompt)
    except (EOFError, RuntimeError, KeyboardInterrupt):
        try:
            if sys.platform != "win32":
                with open("/dev/tty", "r") as tty:
                    sys.stderr.write(prompt)
                    sys.stderr.flush()
                    result = tty.readline().rstrip("\n")
                    try:
                        import termios
                        termios.tcflush(sys.stdin.fileno(), termios.TCIFLUSH)
                    except:
                        pass
                    return result
            else:
                with open("CON", "r") as con:
                    sys.stderr.write(prompt)
                    sys.stderr.flush()
                    result = con.readline().rstrip("\r\n")
                    return result
        except Exception:
            return ""

def install_dependencies():
    """Install required Python packages for Termux with smart skip"""
    
    # Python version check
    python_ver = sys.version_info
    console.print(f"[dim]🐍 Python {python_ver.major}.{python_ver.minor}.{python_ver.micro} detected[/dim]")
    
    # All required packages with import names
    deps = {
        'rich': 'rich',
        'pycryptodome': 'Crypto',
        'zstandard': 'zstandard',
        'gmalg': 'gmalg',
        'requests': 'requests',
        'colorama': 'colorama',
        'cffi': 'cffi',
        'six': 'six',
    }
    
    missing = []
    installed = []
    
    console.print("[cyan]📦 Checking dependencies...[/cyan]")
    
    for package_name, import_name in deps.items():
        try:
            __import__(import_name)
            installed.append(package_name)
            console.print(f"  [green]✅ {package_name}[/green] [dim](already installed)[/dim]")
        except ImportError:
            missing.append(package_name)
            console.print(f"  [yellow]⚠ {package_name}[/yellow] [dim](missing)[/dim]")
    
    if not missing:
        console.print("[bold green]✅ All dependencies ready![/bold green]")
        time.sleep(1)
        return
    
    console.print(f"\n[yellow]📥 Installing {len(missing)} missing package(s)...[/yellow]")
    
    # Install missing packages
    for package_name in missing:
        console.print(f"[cyan]⏳ Installing {package_name}...[/cyan]")
        try:
            # Try normal install first
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", package_name],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            console.print(f"  [green]✅ {package_name} installed[/green]")
        except:
            # Retry with --no-deps for problematic packages
            try:
                console.print(f"  [yellow]Retrying {package_name} with --no-deps...[/yellow]")
                subprocess.check_call(
                    [sys.executable, "-m", "pip", "install", package_name, "--no-deps"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                console.print(f"  [green]✅ {package_name} installed (no-deps)[/green]")
            except:
                console.print(f"  [red]❌ Failed to install {package_name}[/red]")
                
                # Special handling for critical packages
                if package_name == 'pycryptodome':
                    console.print("[yellow]  ↳ Try manual: pkg install python-cryptography[/yellow]")
                elif package_name == 'gmalg':
                    console.print("[yellow]  ↳ Try manual: pip install gmalg --no-deps[/yellow]")
                elif package_name == 'zstandard':
                    console.print("[yellow]  ↳ Try manual: pkg install libzstd && pip install zstandard[/yellow]")
    
    # Final verification
    console.print("\n[cyan]🔍 Verifying installations...[/cyan]")
    failed = []
    for package_name in missing:
        import_name = deps.get(package_name, package_name)
        try:
            __import__(import_name)
            console.print(f"  [green]✅ {package_name}[/green]")
        except ImportError:
            failed.append(package_name)
            console.print(f"  [red]❌ {package_name}[/red]")
    
    if failed:
        console.print(f"\n[bold red]⚠ {len(failed)} package(s) failed to install![/bold red]")
        console.print("[yellow]Some features may not work. Continue anyway?[/yellow]")
        
        # Auto-continue after 3 seconds
        console.print("[dim]Continuing in 3 seconds...[/dim]")
        time.sleep(3)
    else:
        console.print("[bold green]✅ All dependencies ready![/bold green]")
    
    time.sleep(1)

def create_folders():
    folders = [
        BASE_DIR,
        BASE_DIR / "index",
    ]
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)

    # index folder notice
    index_csv = BASE_DIR / "index" / "BGMI.csv"
    if not index_csv.exists():
        console.print(
            f"[bold #FFAA00]BGMI.csv not found in index/ folder![/bold #FFAA00]\n"
            f"[dim]Place BGMI.csv here -> {index_csv}[/dim]\n"
            f"[dim]Custom Inject will auto-detect paths once it's there.[/dim]"
        )

# ========== CONSTANTS ==========
ZUC_KEY = bytes.fromhex('01010101010101010101010101010101')
ZUC_IV = bytes.fromhex('FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF')

RSA_MOD_1 = bytes.fromhex(
    'CBE8B9F2504050EF9831B719E9A6249A6D238505ADE909BDE78C180DED6072A0C3347B8AF4780E1F212D952D82D4BF7F233C1ECA499E1F9D9A85B4FAD759F54BABC1666C5DE411EA9E4B2374425DD6C6F54333BBC8F2610FE6063E4D0D6C21A671A8F7C3740555E5DC06D4E1691C456DB4116C0C012BF7B206E8311AAAEC689952BF804EF638F09D5822B4117B114208F14DEB459E80CB770E5B0D7978E21F5E6CED4999D3583108221A7AB28B960277ADB5690A332784019D9C195BE4EA9EA0A09459010F236465DE0D59C3EF7324E954E1118D93EE19F299760C2CDB963CE87973EA5ECC9BBE81C27D4C7C8572AC07E9BCEAC9BD72AB7A56A3C0AD736ABCE4')
RSA_MOD_2 = bytes.fromhex(
    '7F58E8A39A4DA4E87357DDD650EAA16D3B5CE95B213D1030A662566444796A78A84AE9AC3DBFFDE7F41094896696835DAF13B89E6EC2B84963B1B1BAF7151DA245C3FBFAE2A6AE18B2684D03F9229DE2C91440F2A3A3BCDE1E5680C16722A88039C73560D5D43F4B6562C2EEA5B1D926D86B51108A2643C70FB74D6442CE3A08339B8FD8F660AE88129B7AB8C46F2FA58124485CCCB1E987B05A6DA65A01858ED3F89905449AE42BB07290FCB9994BF22E26610BCABB9804783A3B9587917F3D97316EDDA15C5E13F79066407B55A93B291B68A4AC42A98D6E35FED84B14A792D154E62028DDAD20FC301951E5924BE9AD62FB719DD94CC30CAB871BEC4377A8')

SIMPLE1_DECRYPT_KEY = 0x79
SIMPLE2_DECRYPT_KEY = bytes.fromhex('E55B4ED1')
SIMPLE2_BLOCK_SIZE = 16

SM4_SECRET_4 = 'eb691efea914241317a8'
SM4_SECRET_2 = 'Q0hVTKey$as*1ZFlQCiA'
SM4_SECRET_NEW = [
    "xG2qW5lP7lV2iN5fN5pG", "xT1cJ6dL5wC0kK1rB4dK", "qC4jS5bZ6fL5xE6nD4zA",
    "gD4jQ2aL3bS3lC3xT0iW", "xU1yQ8wE9zY3gZ3bT5aE", "uQ3cO2dX7xY4xU7gH7iS",
    "gW1fR0jK6wQ4oN0oK1kZ", "aJ4pV7iZ7pU4wP2aC2cZ", "cX6jT3cM2oT3vK0kJ1qN",
    "iT2vS0cS6yT6cZ1sE1lO", "hM1pH9iY8wM9hT4lN5uJ", "kG6bC8jK0fL0dE4sH4mL",
    "dB6lB3vE0eZ8wM8rI0aC", "tP7sP7nI9rA2vQ4cV5yQ", "aT0cL1yN4pT3sZ7eM2vY",
    "uV6fU8fC9zN3mP5dH8mN", "rT6aQ6oZ1yM0gO5tO1aN", "jU5bH7lQ0fM9hK2kI0oF",
    "iQ0eM0mJ7uT0kV6kL5zY"
]

EM_SIMPLE1 = 1
EM_SIMPLE2 = 16 
EM_SM4_2 = 2
EM_SM4_4 = 4
EM_SM4_NEW_BASE = 31
EM_SM4_NEW_MASK = ~EM_SM4_NEW_BASE
EM_UNKNOWN_17 = 17

CM_NONE = 0
CM_ZLIB = 1
CM_ZSTD = 6
CM_ZSTD_DICT = 8
CM_MASK = 15

# ========== SM4 IMPLEMENTATION ==========
class SM4:
    """SM4 Algorithm Implementation."""
    
    _S_BOX = bytes([
        0x34, 0x66, 0x25, 0x74, 0x89, 0x78, 0xE4, 0xA9, 0x5A, 0x41, 0xBC, 0x7A, 0xD6, 0x16, 0x21, 0x23,
        0x4D, 0x61, 0xDA, 0x94, 0x9B, 0xDF, 0x13, 0x3C, 0x69, 0x3A, 0x31, 0x0A, 0x5F, 0xD7, 0x99, 0x95,
        0xF1, 0xAE, 0x72, 0x3D, 0x07, 0x60, 0x24, 0xB6, 0x98, 0xEE, 0xC4, 0xA2, 0x2D, 0x88, 0xDD, 0x8D,
        0x04, 0xEA, 0xBB, 0x11, 0xCA, 0x3E, 0x5D, 0xA1, 0xF6, 0x3F, 0xB0, 0x97, 0x80, 0x47, 0x2B, 0xA6,
        0xE6, 0xF7, 0xD9, 0xB1, 0x59, 0xC0, 0x7C, 0xBE, 0x54, 0x28, 0xB7, 0x7E, 0x4F, 0xF8, 0x43, 0x6E,
        0xA0, 0x50, 0x0E, 0xF5, 0x90, 0xB8, 0xFB, 0xA3, 0x7B, 0x62, 0x19, 0x46, 0x03, 0x2A, 0xB9, 0x8F,
        0x9F, 0x77, 0xB4, 0x5B, 0x83, 0x87, 0x08, 0xEB, 0xE2, 0x1E, 0x42, 0xF0, 0x0F, 0xE8, 0x71, 0x6A,
        0x75, 0xAD, 0x55, 0x1F, 0xB5, 0xAB, 0x33, 0xFA, 0x7F, 0x15, 0xBD, 0x85, 0xD8, 0x06, 0x68, 0xB3,
        0x52, 0x30, 0x48, 0x0B, 0x00, 0xED, 0xEF, 0xB2, 0x57, 0x8E, 0xE7, 0x6C, 0xD5, 0xE5, 0x2E, 0x53,
        0x82, 0x05, 0xF9, 0x81, 0xF4, 0x56, 0xBF, 0x8C, 0x4B, 0xE3, 0xDB, 0x4A, 0x91, 0x4C, 0x2C, 0xD3,
        0x40, 0x29, 0x4E, 0x20, 0x14, 0x36, 0x79, 0x09, 0x6F, 0xD1, 0x37, 0xE0, 0x39, 0x0C, 0x8A, 0x92,
        0x38, 0x12, 0x35, 0x6D, 0xE1, 0xFD, 0x93, 0x9A, 0x17, 0xD4, 0xC9, 0x9C, 0x6B, 0x84, 0x26, 0x9D,
        0xAF, 0x76, 0xC1, 0x9E, 0xD0, 0x96, 0xC5, 0xCB, 0xE9, 0x73, 0x49, 0xD2, 0xCD, 0x64, 0xC3, 0xC7,
        0x01, 0x7D, 0xF3, 0xAC, 0xFC, 0xDE, 0xA4, 0x44, 0x32, 0x1B, 0xC2, 0xBA, 0x1C, 0x02, 0xC6, 0x27,
        0x45, 0x8B, 0xF2, 0x18, 0xA7, 0x10, 0x51, 0x1D, 0xC8, 0xCF, 0x63, 0xFF, 0x2F, 0x0D, 0x58, 0xCE,
        0x65, 0xA5, 0xDC, 0x1A, 0x3B, 0x86, 0xFE, 0x22, 0x5C, 0xA8, 0x5E, 0x67, 0xAA, 0xEC, 0x70, 0xCC
    ])

    _FK = [
        0x46970E9C, 0x4BC0685E, 0x59056186, 0xBCA2491E
    ]

    _CK = [
        0x000EB92B, 0x3A0AE783, 0x9E3B5C67, 0xADDBDABF, 0x7B7484CB, 0x49156C63, 0xC79AB5E7, 0x79EC9CFF,
        0x1725BEAB, 0x2FB89CA3, 0x24808AD7, 0xDDD28B1F, 0x4740DA4B, 0xBBC3EA73, 0x247B30E7, 0x91BE385F,
        0x0401248B, 0x45FCD3A3, 0x530B4CE7, 0xC68DD35F, 0xE3D16C2B, 0x4F698C13, 0x6B92C747, 0x769EFB1F,
        0x4C73BE9B, 0xC942B193, 0xAD80D827, 0x372FB33F, 0x13CB6AAB, 0x2BDC0AA3, 0x17A4A247, 0xD5E96CAF
    ]

    @staticmethod
    def ROL32(x, n):
        return ((x << n) & 0xFFFFFFFF) | (x >> (32 - n))

    @staticmethod
    def _BS(X):
        return ((SM4._S_BOX[(X >> 24) & 0xff] << 24) |
                (SM4._S_BOX[(X >> 16) & 0xff] << 16) |
                (SM4._S_BOX[(X >> 8) & 0xff] << 8) |
                (SM4._S_BOX[X & 0xff]))

    @staticmethod
    def _T0(X):
        X = SM4._BS(X)
        return X ^ SM4.ROL32(X, 2) ^ SM4.ROL32(X, 10) ^ SM4.ROL32(X, 18) ^ SM4.ROL32(X, 24)

    @staticmethod
    def _T1(X):
        X = SM4._BS(X)
        return X ^ SM4.ROL32(X, 13) ^ SM4.ROL32(X, 23)

    @staticmethod
    def _key_expand(key: bytes, rkey: list):
        K0 = int.from_bytes(key[0:4], "big") ^ SM4._FK[0]
        K1 = int.from_bytes(key[4:8], "big") ^ SM4._FK[1]
        K2 = int.from_bytes(key[8:12], "big") ^ SM4._FK[2]
        K3 = int.from_bytes(key[12:16], "big") ^ SM4._FK[3]

        for i in range(0, 32, 4):
            K0 = K0 ^ SM4._T1(K1 ^ K2 ^ K3 ^ SM4._CK[i])
            rkey[i] = K0
            K1 = K1 ^ SM4._T1(K2 ^ K3 ^ K0 ^ SM4._CK[i + 1])
            rkey[i + 1] = K1
            K2 = K2 ^ SM4._T1(K3 ^ K0 ^ K1 ^ SM4._CK[i + 2])
            rkey[i + 2] = K2
            K3 = K3 ^ SM4._T1(K0 ^ K1 ^ K2 ^ SM4._CK[i + 3])
            rkey[i + 3] = K3

    @classmethod
    def key_length(cls):
        return 16

    @classmethod
    def block_length(cls):
        return 16

    def __init__(self, key: bytes):
        if len(key) != self.key_length():
            raise ValueError(f"Key must be {self.key_length()} bytes")

        self._key = key
        self._rkey = [0] * 32
        SM4._key_expand(self._key, self._rkey)
        self._block_buffer = bytearray()

    def encrypt(self, block: bytes) -> bytes:
        if len(block) != self.block_length():
            raise ValueError(f"Block must be {self.block_length()} bytes")

        RK = self._rkey
        X0 = int.from_bytes(block[0:4], "big")
        X1 = int.from_bytes(block[4:8], "big")
        X2 = int.from_bytes(block[8:12], "big")
        X3 = int.from_bytes(block[12:16], "big")

        for i in range(0, 32, 4):
            X0 = X0 ^ SM4._T0(X1 ^ X2 ^ X3 ^ RK[i])
            X1 = X1 ^ SM4._T0(X2 ^ X3 ^ X0 ^ RK[i + 1])
            X2 = X2 ^ SM4._T0(X3 ^ X0 ^ X1 ^ RK[i + 2])
            X3 = X3 ^ SM4._T0(X0 ^ X1 ^ X2 ^ RK[i + 3])

        BUFFER = self._block_buffer
        BUFFER.clear()
        BUFFER.extend(X3.to_bytes(4, "big"))
        BUFFER.extend(X2.to_bytes(4, "big"))
        BUFFER.extend(X1.to_bytes(4, "big"))
        BUFFER.extend(X0.to_bytes(4, "big"))
        return bytes(BUFFER)

    def decrypt(self, block: bytes) -> bytes:
        if len(block) != self.block_length():
            raise ValueError(f"Block must be {self.block_length()} bytes")

        RK = self._rkey
        X0 = int.from_bytes(block[0:4], "big")
        X1 = int.from_bytes(block[4:8], "big")
        X2 = int.from_bytes(block[8:12], "big")
        X3 = int.from_bytes(block[12:16], "big")

        for i in range(0, 32, 4):
            X0 = X0 ^ SM4._T0(X1 ^ X2 ^ X3 ^ RK[31 - i])
            X1 = X1 ^ SM4._T0(X2 ^ X3 ^ X0 ^ RK[30 - i])
            X2 = X2 ^ SM4._T0(X3 ^ X0 ^ X1 ^ RK[29 - i])
            X3 = X3 ^ SM4._T0(X0 ^ X1 ^ X2 ^ RK[28 - i])

        BUFFER = self._block_buffer
        BUFFER.clear()
        BUFFER.extend(X3.to_bytes(4, "big"))
        BUFFER.extend(X2.to_bytes(4, "big"))
        BUFFER.extend(X1.to_bytes(4, "big"))
        BUFFER.extend(X0.to_bytes(4, "big"))
        return bytes(BUFFER)

# ========== UTILITY CLASSES ==========
class Misc:
    @staticmethod
    def pad_to_n(data: bytes, n: int) -> bytes:
        assert n > 0
        padding = n - (len(data) % n)
        if padding == n:
            return data
        return data + b'\x00' * padding

    @staticmethod
    def align_up(x: int, n: int) -> int:
        return ((x + n - 1) // n) * n

class Reader:
    def __init__(self, buffer, cursor=0):
        self._buffer = buffer
        self._cursor = cursor

    def u1(self, move_cursor=True) -> int:
        return self.unpack('B', move_cursor=move_cursor)[0]

    def u4(self, move_cursor=True) -> int:
        return self.unpack('<I', move_cursor=move_cursor)[0]

    def u8(self, move_cursor=True) -> int:
        return self.unpack('<Q', move_cursor=move_cursor)[0]

    def i1(self, move_cursor=True) -> int:
        return self.unpack('b', move_cursor=move_cursor)[0]

    def i4(self, move_cursor=True) -> int:
        return self.unpack('<i', move_cursor=move_cursor)[0]

    def i8(self, move_cursor=True) -> int:
        return self.unpack('<q', move_cursor=move_cursor)[0]

    def s(self, n: int, move_cursor=True) -> bytes:
        return self.unpack(f'{n}s', move_cursor=move_cursor)[0]

    def unpack(self, f: Union[str, bytes], offset=0, move_cursor=True):
        x = struct.unpack_from(f, self._buffer, self._cursor + offset)
        if move_cursor:
            self._cursor += struct.calcsize(f)
        return x

    def string(self, move_cursor=True) -> str:
        length = self.i4(move_cursor=move_cursor)
        if length == 0:
            return str()
        assert length > 0
        offset = 0 if move_cursor else 4
        return self.unpack(f'{length}s', offset=offset, move_cursor=move_cursor)[0].rstrip(b'\x00').decode()

# ========== PAK CLASSES ==========
class PakInfo:
    def __init__(self, buffer, keystream: List[int]):
        def decrypt_index_encrypted(x: int) -> int:
            MASK_8 = 0xFF
            return (x ^ keystream[3]) & MASK_8

        def decrypt_magic(x: int) -> int:
            return x ^ keystream[2]

        def decrypt_index_hash(x: bytes) -> bytes:
            key = struct.pack('<5I', *keystream[4:][:5])
            assert len(x) == len(key)
            return bytes(a ^ b for a, b in zip(x, key))

        def decrypt_index_size(x: int) -> int:
            return x ^ ((keystream[10] << 32) | keystream[11])

        def decrypt_index_offset(x: int) -> int:
            return x ^ ((keystream[0] << 32) | keystream[1])

        reader = Reader(buffer[-PakInfo._mem_size(-1):])
        self.index_encrypted: bool = decrypt_index_encrypted(reader.u1()) == 1
        self.magic: int = decrypt_magic(reader.u4())
        self.version: int = reader.u4()
        self.index_hash: bytes = decrypt_index_hash(reader.s(20)) if self.version >= 6 else bytes()
        self.index_size: int = decrypt_index_size(reader.u8())
        self.index_offset: int = decrypt_index_offset(reader.u8())
        if self.version <= 3:
            self.index_encrypted = False

    @staticmethod
    def _mem_size(_: int) -> int:
        return 1 + 4 + 4 + 20 + 8 + 8

class TencentPakInfo(PakInfo):
    def __init__(self, buffer, keystream: List[int]):
        def decrypt_unk(x: bytes) -> bytes:
            key = struct.pack('<8I', *keystream[7:][:8])
            assert len(x) == len(key)
            return bytes(a ^ b for a, b in zip(x, key))

        def decrypt_stem_hash(x: int) -> int:
            return x ^ keystream[8]

        def decrypt_unk_hash(x: int) -> int:
            return x ^ keystream[9]

        super().__init__(buffer, keystream)
        reader = Reader(buffer[-TencentPakInfo._mem_size(self.version):])
        self.unk1: bytes = decrypt_unk(reader.s(32)) if self.version >= 7 else bytes()
        self.packed_key: bytes = reader.s(256) if self.version >= 8 else bytes()
        self.packed_iv: bytes = reader.s(256) if self.version >= 8 else bytes()
        self.packed_index_hash: bytes = reader.s(256) if self.version >= 8 else bytes()
        self.stem_hash: int = decrypt_stem_hash(reader.u4()) if self.version >= 9 else 0
        self.unk2: int = decrypt_unk_hash(reader.u4()) if self.version >= 9 else 0
        self.content_org_hash: bytes = reader.s(20) if self.version >= 12 else bytes()

    @staticmethod
    def _mem_size(version: int) -> int:
        size_for_7 = 32 if version >= 7 else 0
        size_for_8 = 256 * 3 if version >= 8 else 0
        size_for_9 = 4 * 2 if version >= 9 else 0
        size_for_12 = 20 if version >= 12 else 0
        return PakInfo._mem_size(version) + size_for_7 + size_for_8 + size_for_9 + size_for_12

class PakCompressedBlock:
    def __init__(self, reader: Reader):
        self.start: int = reader.u8()
        self.end: int = reader.u8()

@dataclass
class TencentPakEntry:
    def __init__(self, reader: Reader, version: int):
        self.content_hash: bytes = reader.s(20)
        if version <= 1:
            _ = reader.u8()
        self.offset: int = reader.u8()
        self.uncompressed_size: int = reader.u8()
        self.compression_method: int = reader.u4() & CM_MASK
        self.size: int = reader.u8()
        self.unk1: int = reader.u1() if version >= 5 else 0
        self.unk2: bytes = reader.s(20) if version >= 5 else bytes()
        self.compressed_blocks: List[PakCompressedBlock] = [PakCompressedBlock(reader) for _ in range(
            reader.u4())] if self.compression_method != 0 and version >= 3 else []
        self.compression_block_size: int = reader.u4() if version >= 4 else 0
        self.encrypted: bool = reader.u1() == 1 if version >= 4 else False
        self.encryption_method: int = reader.u4() if version >= 12 else 0
        self.index_new_sep: int = reader.u4() if version >= 12 else 0

    def _mem_size(self, version: int) -> int:
        size_for_123 = 20 + 8 + 8 + 4 + 8 + (8 if version == 1 else 0)
        size_for_4 = 4 + 1 if version >= 4 else 0
        size_for_compressed_blocks = 4 + len(self.compressed_blocks) * 16 if self.compressed_blocks else 0
        size_for_5 = 1 + 20 if version >= 5 else 0
        size_for_12 = 4 if version >= 12 else 0
        return size_for_123 + size_for_4 + size_for_5 + size_for_12 + size_for_compressed_blocks

class PakCrypto:
    class _LCG:
        def __init__(self, seed: int):
            self.state = seed

        def next(self) -> int:
            MASK_32 = 0xFFFFFFFF
            MSB_1 = 1 << 31

            def wrap(x: int) -> int:
                x &= MASK_32
                if not x & MSB_1:
                    return x
                else:
                    return ((x + MSB_1) & MASK_32) - MSB_1

            x1 = wrap(0x41C64E6D * self.state)
            self.state = wrap(x1 + 12345)
            x2 = wrap(x1 + 0x13038) if self.state < 0 else self.state
            return ((x2 >> 16) & MASK_32) % 0x7FFF

    @staticmethod
    def zuc_keystream() -> List[int]:
        zuc = gmalg.ZUC(ZUC_KEY, ZUC_IV)
        return [struct.unpack('>I', zuc.generate())[0] for _ in range(16)]

    @staticmethod
    def _xorxor(buffer, x) -> bytes:
        return bytes(buffer[i] ^ x[i % len(x)] for i in range(len(buffer)))

    @staticmethod
    def _hashhash(buffer, n: int) -> bytes:
        result = bytes()
        for i in range(math.ceil(n / SHA1.digest_size)):
            result += SHA1.new(buffer).digest()
        if len(result) >= n:
            result = result[:n]
        else:
            result += b'\x00' * (n - len(result))
        return result

    @staticmethod
    def _meowmeow(buffer) -> bytes:
        def unpad(x):
            skip = 1 + next((i for i in range(len(x)) if x[i] != 0))
            return x[skip:]

        if len(buffer) < 43:
            return bytes()

        x1 = buffer[1:][:SHA1.digest_size]
        x2 = buffer[SHA1.digest_size + 1:]
        x1 = PakCrypto._xorxor(x1, PakCrypto._hashhash(x2, len(x1)))
        x2 = PakCrypto._xorxor(x2, PakCrypto._hashhash(x1, len(x2)))

        part1, m = (x2[:SHA1.digest_size], x2[SHA1.digest_size:])
        if part1 != SHA1.new(b'\x00' * SHA1.digest_size).digest():
            return bytes()

        return unpad(m)

    @staticmethod
    def rsa_extract(signature: bytes, modulus: bytes) -> bytes:
        c = int.from_bytes(signature, 'little')
        n = int.from_bytes(modulus, 'little')
        e = 0x10001
        m = pow(c, e, n).to_bytes(256, 'little').rstrip(b'\x00')
        return PakCrypto._meowmeow(Misc.pad_to_n(m, 4))

    @staticmethod
    def _decrypt_simple1(ciphertext) -> bytes:
        return bytes(x ^ SIMPLE1_DECRYPT_KEY for x in ciphertext)

    @staticmethod
    def _decrypt_simple2(ciphertext) -> bytes:
        class RollingKey:
            def __init__(self, initial_value: int):
                self._value = initial_value

            def update(self, x: int) -> int:
                self._value ^= x
                return self._value

        assert len(ciphertext) % SIMPLE2_BLOCK_SIZE == 0
        initial_key, = struct.unpack('<I', SIMPLE2_DECRYPT_KEY)
        rolling_key = RollingKey(initial_key)
        plaintext = (
            struct.pack('<I', rolling_key.update(x)) for x in struct.unpack(f'<{len(ciphertext) // 4}I', ciphertext)
        )
        return bytes(it.chain.from_iterable(plaintext))

    @staticmethod
    @lru_cache(maxsize=1)
    def _derive_sm4_key(file_path: PurePath, encryption_method: int) -> bytes:
        part1 = file_path.stem.lower()
        if encryption_method == EM_SM4_2:
            secret = SM4_SECRET_2
        elif encryption_method == EM_SM4_4:
            secret = SM4_SECRET_4
        elif encryption_method == EM_UNKNOWN_17:
            index = (encryption_method - EM_SM4_NEW_BASE) % len(SM4_SECRET_NEW)
            secret = SM4_SECRET_NEW[index]
        else:
            index = (encryption_method - EM_SM4_NEW_BASE) % len(SM4_SECRET_NEW)
            secret = f'{SM4_SECRET_NEW[index]}{encryption_method}'
        return SHA1.new(str(part1 + secret).encode()).digest()[:SM4.key_length()]

    @staticmethod
    @lru_cache(maxsize=1)
    def _sm4_context_for_key(key: bytes) -> SM4:
        return SM4(key)

    @staticmethod
    def _decrypt_sm4(ciphertext, file_path: PurePath, encryption_method: int) -> bytes:
        assert len(ciphertext) % SM4.block_length() == 0
        key = PakCrypto._derive_sm4_key(file_path, encryption_method)
        sm4 = PakCrypto._sm4_context_for_key(key)
        return bytes(
            it.chain.from_iterable(
                sm4.decrypt(x) for x in it.batched(ciphertext, SM4.block_length())
            )
        )

    @staticmethod
    def decrypt_index(ciphertext, pak_info: TencentPakInfo) -> bytes:
        if pak_info.version > 7:
            key = PakCrypto.rsa_extract(pak_info.packed_key, RSA_MOD_1)
            iv = PakCrypto.rsa_extract(pak_info.packed_iv, RSA_MOD_1)
            assert len(key) == 32 and len(iv) == 32
            aes = AES.new(key, MODE_CBC, iv[:16])
            return unpad(aes.decrypt(ciphertext), AES.block_size)
        else:
            return bytes(PakCrypto._decrypt_simple1(ciphertext))

    @staticmethod
    def _is_simple1_method(encryption_method: int) -> bool:
        return encryption_method == EM_SIMPLE1

    @staticmethod
    def _is_simple2_method(encryption_method: int) -> bool:
        return encryption_method == EM_SIMPLE2 or encryption_method == 17

    @staticmethod
    def _is_sm4_method(encryption_method: int) -> bool:
        return (encryption_method == EM_SM4_2
                or encryption_method == EM_SM4_4
                or encryption_method == EM_UNKNOWN_17
                or encryption_method & EM_SM4_NEW_MASK != 0)

    @staticmethod
    def align_encrypted_content_size(n: int, encryption_method: int) -> int:
        if PakCrypto._is_simple2_method(encryption_method):
            return Misc.align_up(n, SIMPLE2_BLOCK_SIZE)
        elif PakCrypto._is_sm4_method(encryption_method):
            return Misc.align_up(n, SM4.block_length())
        else:
            return n

    @staticmethod
    def decrypt_block(ciphertext, file: PurePath, encryption_method: int) -> bytes:
        if PakCrypto._is_simple1_method(encryption_method):
            return PakCrypto._decrypt_simple1(ciphertext)
        elif PakCrypto._is_simple2_method(encryption_method):
            return PakCrypto._decrypt_simple2(ciphertext)
        elif PakCrypto._is_sm4_method(encryption_method):
            return PakCrypto._decrypt_sm4(ciphertext, file, encryption_method)
        else:
            raise ValueError(f"Unknown encryption method: {encryption_method}")

    @staticmethod
    @lru_cache(maxsize=33)
    def generate_block_indices(n: int, encryption_method: int) -> List[int]:
        if not PakCrypto._is_sm4_method(encryption_method):
            return list(range(n))
        permutation = []
        lcg = PakCrypto._LCG(n)
        while len(permutation) != n:
            x = lcg.next() % n
            if x not in permutation:
                permutation.append(x)
        inverse = [0] * len(permutation)
        for i, x in enumerate(permutation):
            inverse[x] = i
        return inverse

class PakCompression:
    @staticmethod
    @lru_cache(maxsize=33)
    def _zstd_decompressor(dict: ZstdCompressionDict) -> ZstdDecompressor:
        return ZstdDecompressor(dict)

    @staticmethod
    def zstd_dictionary(dict_data) -> ZstdCompressionDict:
        return ZstdCompressionDict(dict_data, DICT_TYPE_AUTO)

    @staticmethod
    def decompress_block(block, dict: Optional[ZstdCompressionDict], compression_method: int) -> bytes:
        if compression_method == CM_ZLIB:
            try:
                return zlib.decompress(block)
            except zlib.error:
                return block
        elif compression_method == CM_ZSTD or compression_method == CM_ZSTD_DICT:
            if compression_method != CM_ZSTD_DICT:
                dict = None
            return PakCompression._zstd_decompressor(dict).decompress(block)
        else:
            raise ValueError(f"Unknown compression method: {compression_method}")

class TencentPakFile:
    def __init__(self, file_path: PurePath, is_od=True):
        self._file_path = file_path
        with open(file_path, 'rb') as file:
            self._file_content = memoryview(file.read())
        self._is_od = is_od
        self._mount_point = PurePath()
        self._is_zstd_with_dict = 'zsdic' in str(self._file_path)
        self._zstd_dict = None
        self._files: List[TencentPakEntry] = []
        self._index: Dict[PurePath, Dict[str, TencentPakEntry]] = {}
        self._pak_info = TencentPakInfo(self._file_content, PakCrypto.zuc_keystream())
        self._verify_stem_hash()
        self._tencent_load_index()

    def _verify_stem_hash(self) -> None:
        if not self._is_od and self._pak_info.version >= 9:
            assert self._pak_info.stem_hash == zlib.crc32(self._file_path.stem.encode('utf-32le'))

    def _tencent_load_index(self) -> None:
        index_data = self._file_content[self._pak_info.index_offset:][:self._pak_info.index_size]
        if self._pak_info.index_encrypted:
            index_data = PakCrypto.decrypt_index(index_data, self._pak_info)
        else:
            index_data = index_data
        self._verify_index_hash(index_data)
        self._load_index(index_data)

    def _verify_index_hash(self, index_data) -> None:
        expected_hash = self._pak_info.index_hash
        if not self._is_od and self._pak_info.version >= 8:
            assert expected_hash == PakCrypto.rsa_extract(self._pak_info.packed_index_hash, RSA_MOD_2)
        assert expected_hash == SHA1.new(index_data).digest()

    @staticmethod
    def _construct_mount_point(mount_point: str) -> PurePath:
        result = PurePath()
        for part in PurePath(mount_point).parts:
            if part != '..':
                result /= part
        return result

    def _peek_content(self, offset: int, size: int, encryption_method: int) -> memoryview:
        size = PakCrypto.align_encrypted_content_size(size, encryption_method)
        return self._file_content[offset:][:size]

    def _peek_block_content(self, block: PakCompressedBlock, encryption_method: int) -> memoryview:
        size = PakCrypto.align_encrypted_content_size(block.end - block.start, encryption_method)
        return self._file_content[block.start:][:size]

    def _construct_zstd_dict(self, dict_entry: TencentPakEntry) -> None:
        assert not self._zstd_dict
        assert not dict_entry.encrypted
        assert dict_entry.compression_method == CM_NONE
        reader = Reader(self._peek_content(dict_entry.offset, dict_entry.size, 0))
        dict_size = reader.u8()
        _ = reader.u4()
        assert dict_size == reader.u4()
        dict_data = reader.s(dict_size)
        self._zstd_dict = PakCompression.zstd_dictionary(dict_data)

    def _load_index(self, index_data) -> None:
        if self._pak_info.version <= 10:
            raise ValueError(f"Unsupported version: {self._pak_info.version}")
        reader = Reader(index_data)
        self._mount_point = self._construct_mount_point(reader.string())
        self._files = [TencentPakEntry(reader, self._pak_info.version) for _ in range(reader.u4())]
        for _ in range(reader.u8()):
            dir_path = PurePath(reader.string())
            e = {reader.string(): self._files[~reader.i4()] for _ in range(reader.u8())}
            if self._is_zstd_with_dict and dir_path.name == 'zstddic':
                assert len(e) == 1
                self._construct_zstd_dict(e[[*e.keys()][0]])
                continue
            self._index.update({PurePath(dir_path): e})

    def detect_dominant_style(self) -> dict:
        comp_counter = Counter()
        enc_counter = Counter()
        blk_counter = Counter()
        enc_flag_counter = Counter()
        total = len(self._files)
        if total == 0:
            return {'comp_method': CM_ZSTD, 'enc_method': 0, 'encrypted': False, 'block_size': 0x10000}
        for entry in self._files:
            comp_counter[entry.compression_method] += 1
            if entry.encrypted:
                enc_counter[entry.encryption_method] += 1
                enc_flag_counter['encrypted'] += 1
            else:
                enc_flag_counter['plain'] += 1
            if entry.compression_block_size:
                blk_counter[entry.compression_block_size] += 1
        non_none = [(m,c) for m,c in comp_counter.items() if m != CM_NONE]
        comp_method = max(non_none, key=lambda x: x[1])[0] if non_none else CM_NONE
        encrypted = enc_flag_counter.get('encrypted', 0) > enc_flag_counter.get('plain', 0)
        enc_method = enc_counter.most_common(1)[0][0] if encrypted and enc_counter else 0
        block_size = blk_counter.most_common(1)[0][0] if blk_counter else 0x10000
        return {'comp_method': comp_method, 'enc_method': enc_method, 'encrypted': encrypted, 'block_size': block_size}

    def list_existing_paths(self) -> List[str]:
        out = []
        for dir_path, files in self._index.items():
            for fname in files.keys():
                out.append(str(dir_path / fname).replace('\\', '/').lstrip('/'))
        return out

    def _make_signature_marker(self, current_offset: int) -> dict:
        empty_hash = SHA1.new(b'').digest()
        return {
            'content_hash': empty_hash,
            'offset': current_offset,
            'uncompressed_size': 0,
            'size': 0,
            'comp_method': CM_NONE,
            'enc_method': 0,
            'encrypted': False,
            'block_size_val': 0,
            'compressed_blocks': [],
            'unk1': 0,
            'unk2': b'\x00' * 20,
            'index_new_sep': 0,
            '_dir_path': PurePath('STARxPUBG'),
            '_file_name': 'PATCHED.txt',
        }

    @staticmethod
    def _extract_entry_plain(pak_buffer: memoryview, entry: TencentPakEntry,
                             file_path_for_crypto: PurePath, zstd_dict) -> bytes:
        """Extract a single entry's plaintext (decrypted + decompressed) bytes."""
        if entry.compression_method == CM_NONE:
            sz = PakCrypto.align_encrypted_content_size(entry.size, entry.encryption_method)
            data = bytes(pak_buffer[entry.offset:][:sz])
            if entry.encrypted:
                data = PakCrypto.decrypt_block(data, file_path_for_crypto, entry.encryption_method)
            return data

        parts = []
        for real_idx in PakCrypto.generate_block_indices(len(entry.compressed_blocks), entry.encryption_method):
            block = entry.compressed_blocks[real_idx]
            bsz = PakCrypto.align_encrypted_content_size(block.end - block.start, entry.encryption_method)
            blk = bytes(pak_buffer[block.start:][:bsz])
            if entry.encrypted:
                blk = PakCrypto.decrypt_block(blk, file_path_for_crypto, entry.encryption_method)
            dec = PakCompression.decompress_block(blk, zstd_dict, entry.compression_method)
            parts.append(dec)
        return b''.join(parts)

    def inject_files(self, inject_plan: list, output_pak: Path, add_signature_marker: bool = True) -> None:
        """Inject new files into this PAK, producing a new PAK at output_pak."""
        if not inject_plan:
            raise ValueError('inject_plan is empty — nothing to inject')

        console.print(f'[bold magenta]💉 CUSTOM INJECT[/bold magenta]')
        console.print(f'  [white]Source PAK:[/] [yellow]{self._file_path.name}[/yellow]')
        console.print(f'  [white]Output    :[/] [cyan]{output_pak.name}[/cyan]')
        console.print(f'  [white]Injecting :[/] [green]{len(inject_plan)} new file(s)[/green]')

        console.print('\n[bold magenta]━━ STEP 1/5 : LOADING INJECT FILES ━━[/bold magenta]')
        work_items = []
        for i, item in enumerate(inject_plan):
            if item.get('plain_bytes') is not None:
                plain = item['plain_bytes']
            elif item.get('src_path') is not None:
                try:
                    plain = Path(item['src_path']).read_bytes()
                except Exception as e:
                    console.print(f'   [red]✗ Cannot read {item["src_path"]}: {e} — skipping[/red]')
                    continue
            else:
                console.print(f'   [red]✗ Inject item {i} has no src_path or plain_bytes — skipping[/red]')
                continue

            internal = item['internal_path'].replace('\\', '/').lstrip('/')
            if not internal:
                console.print(f'   [red]✗ Empty internal_path for item {i} — skipping[/red]')
                continue

            parts = internal.rsplit('/', 1)
            if len(parts) == 2:
                dir_str, file_name = parts[0], parts[1]
            else:
                dir_str, file_name = '', parts[0]

            work_items.append({
                'dir_str':       dir_str,
                'file_name':     file_name,
                'internal_path': internal,
                'plain':         plain,
                'comp_method':   item['comp_method'],
                'enc_method':    item['enc_method'],
                'encrypted':     bool(item['encrypted']),
                'block_size':    item['block_size'],
                'comp_level':    item.get('comp_level', 19),
            })
            console.print(f'   [blue]✨[/] {internal} [dim]({len(plain):,} bytes)[/dim]')

        if not work_items:
            raise RuntimeError('No valid inject items after loading')
        console.print(f'[green]✔ Loaded {len(work_items)} file(s)[/green]')

        console.print('\n[bold magenta]━━ STEP 2/5 : ENCODING INJECT FILES ━━[/bold magenta]')
        keystream = PakCrypto.zuc_keystream()
        version = self._pak_info.version
        header_size = TencentPakInfo._mem_size(version)
        PAK_MAGIC = self._pak_info.magic

        orig_index_offset = self._pak_info.index_offset
        current_new_offset = orig_index_offset
        new_data_region = bytearray()
        new_injected_entries = []
        preferred_level = 19

        # Helper function for encryption
        def _encrypt_plaintext(plaintext, pak_relative_path, encryption_method):
            if PakCrypto._is_simple1_method(encryption_method):
                return bytes(b ^ SIMPLE1_DECRYPT_KEY for b in plaintext)
            elif PakCrypto._is_simple2_method(encryption_method):
                pad = (-len(plaintext)) % SIMPLE2_BLOCK_SIZE
                plaintext += b"\x00" * pad
                key, = struct.unpack("<I", SIMPLE2_DECRYPT_KEY)
                rolling = key
                out = []
                for x, in struct.iter_unpack("<I", plaintext):
                    c = rolling ^ x
                    out.append(c)
                    rolling ^= c
                return struct.pack(f"<{len(out)}I", *out)
            elif PakCrypto._is_sm4_method(encryption_method):
                key = PakCrypto._derive_sm4_key(pak_relative_path, encryption_method)
                sm4 = PakCrypto._sm4_context_for_key(key)
                pad_len = (-len(plaintext)) % 16
                if pad_len > 0:
                    plaintext = plaintext + b'\x00' * pad_len
                out = bytearray()
                for i in range(0, len(plaintext), 16):
                    block = plaintext[i:i+16]
                    if len(block) < 16:
                        block = block.ljust(16, b'\x00')
                    out.extend(sm4.encrypt(block))
                return bytes(out)
            return plaintext

        for item in work_items:
            plain = item['plain']
            comp_method = item['comp_method']
            enc_method = item['enc_method']
            encrypted = item['encrypted']
            block_size_val = item['block_size']
            file_path_for_crypto = PurePath(item['file_name'])

            if len(plain) == 0:
                new_injected_entries.append({
                    'content_hash': SHA1.new(b'').digest(),
                    'offset': current_new_offset,
                    'uncompressed_size': 0, 'size': 0,
                    'comp_method': CM_NONE, 'enc_method': 0, 'encrypted': False,
                    'block_size_val': 0, 'compressed_blocks': [],
                    'unk1': 0, 'unk2': b'\x00' * 20, 'index_new_sep': 0,
                    '_dir_path': PurePath(item['dir_str']) if item['dir_str'] else PurePath(),
                    '_file_name': item['file_name'],
                })
                continue

            if comp_method == CM_NONE:
                if encrypted:
                    aligned_size = PakCrypto.align_encrypted_content_size(len(plain), enc_method)
                    padded = plain + b'\x00' * (aligned_size - len(plain))
                    stored_data = _encrypt_plaintext(padded, file_path_for_crypto, enc_method)
                else:
                    stored_data = plain
                new_size = len(stored_data)
                new_compressed_blocks = []
            else:
                chunks = [plain[i:i+block_size_val] for i in range(0, len(plain), block_size_val)]
                if not chunks: chunks = [b'']
                compressed_chunks = []
                for chunk in chunks:
                    comp = None
                    if comp_method in (CM_ZSTD, CM_ZSTD_DICT):
                        zstd_dict = self._zstd_dict if comp_method == CM_ZSTD_DICT else None
                        for lvl in range(22, 0, -1):
                            try:
                                c = ZstdCompressor(level=lvl, dict_data=zstd_dict, threads=1)
                                comp = c.compress(chunk)
                                break
                            except: continue
                    elif comp_method == CM_ZLIB:
                        comp = zlib.compress(chunk, level=9)
                    if comp is None: comp = chunk
                    compressed_chunks.append(comp)

                encrypted_chunks = []
                for comp_data in compressed_chunks:
                    if encrypted:
                        comp_data = _encrypt_plaintext(comp_data, file_path_for_crypto, enc_method)
                    encrypted_chunks.append(comp_data)

                n_blocks = len(encrypted_chunks)
                indices = PakCrypto.generate_block_indices(n_blocks, enc_method)
                physical_blocks = [None] * n_blocks
                for j, chunk_data in enumerate(encrypted_chunks):
                    physical_blocks[indices[j]] = chunk_data

                physical_offsets = []
                block_cursor = current_new_offset
                for phys_block in physical_blocks:
                    physical_offsets.append((block_cursor, block_cursor + len(phys_block)))
                    block_cursor += len(phys_block)
                new_compressed_blocks = physical_offsets
                stored_data = b''.join(physical_blocks)
                new_size = len(stored_data)
                if encrypted:
                    aligned_total = PakCrypto.align_encrypted_content_size(new_size, enc_method)
                    if aligned_total > new_size:
                        stored_data = stored_data + b'\x00' * (aligned_total - new_size)
                        new_size = aligned_total

            new_content_hash = SHA1.new(stored_data).digest()
            new_data_region.extend(stored_data)

            new_injected_entries.append({
                'content_hash': new_content_hash,
                'offset': current_new_offset,
                'uncompressed_size': len(plain),
                'size': new_size,
                'comp_method': comp_method,
                'enc_method': enc_method if encrypted else 0,
                'encrypted': encrypted,
                'block_size_val': block_size_val,
                'compressed_blocks': new_compressed_blocks,
                'unk1': 0, 'unk2': b'\x00' * 20, 'index_new_sep': 0,
                '_dir_path': PurePath(item['dir_str']) if item['dir_str'] else PurePath(),
                '_file_name': item['file_name'],
            })
            current_new_offset += new_size

        console.print(f'[green]✔ Encoded {len(new_injected_entries)} file(s)[/green]')

        # Build final entries
        new_entries = []
        entry_to_path = {}
        for dir_path, files in self._index.items():
            for fname, entry in files.items():
                entry_to_path[id(entry)] = (dir_path, fname)
        for i, entry in enumerate(self._files):
            dir_path, fname = entry_to_path.get(id(entry), (PurePath(), f'unknown_{i}'))
            new_entries.append({
                'content_hash': entry.content_hash,
                'offset': entry.offset,
                'uncompressed_size': entry.uncompressed_size,
                'size': entry.size,
                'comp_method': entry.compression_method,
                'enc_method': entry.encryption_method if entry.encrypted else 0,
                'encrypted': entry.encrypted,
                'block_size_val': entry.compression_block_size,
                'compressed_blocks': [(b.start, b.end) for b in entry.compressed_blocks],
                'unk1': entry.unk1, 'unk2': entry.unk2,
                'index_new_sep': entry.index_new_sep,
            })
        new_entries.extend(new_injected_entries)

        if add_signature_marker:
            marker_already_present = False
            for dp, files_dict in self._index.items():
                if dp.name == 'STAR_PATCH' and 'PATCHED.txt' in files_dict:
                    marker_already_present = True
                    break
            if not marker_already_present:
                new_entries.append(self._make_signature_marker(current_new_offset))

        # Build Index
        index_data = bytearray()
        raw_orig_index = self._file_content[self._pak_info.index_offset:][:self._pak_info.index_size]
        orig_index_decoded = PakCrypto.decrypt_index(bytes(raw_orig_index), self._pak_info)
        orig_reader = Reader(orig_index_decoded)
        orig_mount_len = orig_reader.i4()
        orig_mount_bytes = bytes(orig_reader.s(orig_mount_len))
        index_data.extend(struct.pack('<I', orig_mount_len))
        index_data.extend(orig_mount_bytes)
        index_data.extend(struct.pack('<I', len(new_entries)))

        for item in new_entries:
            index_data.extend(item['content_hash'])
            if version <= 1: index_data.extend(struct.pack('<Q', 0))
            index_data.extend(struct.pack('<Q', item['offset']))
            index_data.extend(struct.pack('<Q', item['uncompressed_size']))
            index_data.extend(struct.pack('<I', item['comp_method'] & CM_MASK))
            index_data.extend(struct.pack('<Q', item['size']))
            if version >= 5:
                index_data.extend(struct.pack('<B', item['unk1']))
                index_data.extend(item['unk2'] if item['unk2'] else b'\x00' * 20)
            if item['comp_method'] != CM_NONE and version >= 3:
                index_data.extend(struct.pack('<I', len(item['compressed_blocks'])))
                for (start, end) in item['compressed_blocks']:
                    index_data.extend(struct.pack('<Q', start))
                    index_data.extend(struct.pack('<Q', end))
            if version >= 4:
                index_data.extend(struct.pack('<I', item['block_size_val']))
                index_data.extend(struct.pack('<B', 1 if item['encrypted'] else 0))
            if version >= 12:
                index_data.extend(struct.pack('<I', item['enc_method']))
                index_data.extend(struct.pack('<I', item['index_new_sep']))

        file_to_dirname = {}
        for dir_path, files_dict in self._index.items():
            dir_str = dir_path.as_posix()
            for fname, entry in files_dict.items():
                for i, fe in enumerate(self._files):
                    if id(fe) == id(entry):
                        file_to_dirname[i] = (dir_str, fname)
                        break
        for i, item in enumerate(new_entries):
            if i not in file_to_dirname:
                if '_dir_path' in item:
                    file_to_dirname[i] = (item['_dir_path'].as_posix(), item['_file_name'])
                else:
                    file_to_dirname[i] = ('', f'file_{i}')

        all_dirs = []
        dir_to_files = {}
        for dir_path in self._index.keys():
            ds = dir_path.as_posix()
            all_dirs.append(ds)
            dir_to_files[ds] = []
        for i, item in enumerate(new_entries):
            ds, fn = file_to_dirname[i]
            if ds not in dir_to_files:
                dir_to_files[ds] = []
                all_dirs.append(ds)
            dir_to_files[ds].append((fn, i))

        index_data.extend(struct.pack('<Q', len(all_dirs)))
        for dir_str in all_dirs:
            files_list = dir_to_files[dir_str]
            if not dir_str or dir_str == '.':
                index_data.extend(struct.pack('<I', 0))
            else:
                if not dir_str.endswith('/'): dir_str_with_slash = dir_str + '/'
                else: dir_str_with_slash = dir_str
                dir_bytes = dir_str_with_slash.encode('utf-8') + b'\x00'
                index_data.extend(struct.pack('<I', len(dir_bytes)))
                index_data.extend(dir_bytes)
            index_data.extend(struct.pack('<Q', len(files_list)))
            for file_name, fi in files_list:
                name_bytes = file_name.encode('utf-8') + b'\x00'
                index_data.extend(struct.pack('<I', len(name_bytes)))
                index_data.extend(name_bytes)
                index_data.extend(struct.pack('<i', -fi - 1))
        index_data.extend(b'\x1d\x00\x00\x00\x2e\x2e')

        index_hash = SHA1.new(bytes(index_data)).digest()

        if version > 7 and self._pak_info.index_encrypted:
            key = PakCrypto.rsa_extract(self._pak_info.packed_key, RSA_MOD_1)
            iv = PakCrypto.rsa_extract(self._pak_info.packed_iv, RSA_MOD_1)
            assert len(key) == 32 and len(iv) == 32
            padded = pad(bytes(index_data), AES.block_size)
            aes = AES.new(key, MODE_CBC, iv[:16])
            encrypted_index = aes.encrypt(padded)
        elif self._pak_info.index_encrypted:
            encrypted_index = bytes(b ^ SIMPLE1_DECRYPT_KEY for b in bytes(index_data))
        else:
            encrypted_index = bytes(index_data)

        index_size = len(encrypted_index)
        new_index_offset = orig_index_offset + len(new_data_region)

        encrypted_magic = PAK_MAGIC ^ keystream[2]
        key_stream_hash = struct.pack('<5I', *keystream[4:][:5])
        encrypted_index_hash = bytes(a ^ b for a, b in zip(index_hash, key_stream_hash))
        encrypted_index_size = index_size ^ ((keystream[10] << 32) | keystream[11])
        encrypted_index_offset = new_index_offset ^ ((keystream[0] << 32) | keystream[1])
        encrypted_flag_byte = (1 if self._pak_info.index_encrypted else 0) ^ (keystream[3] & 0xFF)

        orig_data_region = bytearray(self._file_content[0:orig_index_offset])
        output_pak.parent.mkdir(parents=True, exist_ok=True)
        with open(output_pak, 'wb') as f:
            f.write(bytes(orig_data_region))
            f.write(bytes(new_data_region))
            f.write(encrypted_index)
            if version >= 7:
                key_unk1 = struct.pack('<8I', *keystream[7:][:8])
                unk1_plain = self._pak_info.unk1 if self._pak_info.unk1 else b'\x00' * 32
                encrypted_unk1 = bytes(a ^ b for a, b in zip(unk1_plain, key_unk1))
                f.write(encrypted_unk1)
            if version >= 8:
                f.write(self._pak_info.packed_key if self._pak_info.packed_key else b'\x00' * 256)
                f.write(self._pak_info.packed_iv if self._pak_info.packed_iv else b'\x00' * 256)
                f.write(self._pak_info.packed_index_hash if self._pak_info.packed_index_hash else b'\x00' * 256)
            if version >= 9:
                f.write(struct.pack('<I', (self._pak_info.stem_hash or 0) ^ keystream[8]))
                f.write(struct.pack('<I', (self._pak_info.unk2 or 0) ^ keystream[9]))
            if version >= 12:
                f.write(self._pak_info.content_org_hash if self._pak_info.content_org_hash else b'\x00' * 20)
            f.write(struct.pack('<B', encrypted_flag_byte))
            f.write(struct.pack('<I', encrypted_magic))
            f.write(struct.pack('<I', version))
            if version >= 6:
                f.write(encrypted_index_hash)
            else:
                f.write(b'\x00' * 20)
            f.write(struct.pack('<Q', encrypted_index_size))
            f.write(struct.pack('<Q', encrypted_index_offset))

        console.print(f'[bold green]🎉 INJECT COMPLETE![/bold green]')
        console.print(f'  [white]Output  :[/] [cyan]{output_pak.name}[/cyan]')
        console.print(f'  [white]Output  :[/] [cyan]{output_pak.name}[/cyan]')

    def _write_to_disk(self, file_path: PurePath, entry: TencentPakEntry) -> None:
        encryption_method = entry.encryption_method
        compression_method = entry.compression_method
        
        console.print(f"[#00CCFF]{file_path.name}[/#00CCFF] - Encryption: {encryption_method}, Compression: {compression_method}, Blocks: {len(entry.compressed_blocks)}")
        
        # ----- BYPASS FOR ENC 17 (DSxDEMON) -----
        if encryption_method == 17:
            with open(file_path, 'wb') as file:
                for blk in entry.compressed_blocks:
                    raw_data = self._file_content[blk.start:blk.end]
                    file.write(raw_data)
            return
        # --------------------------------------------
        
        with open(file_path, 'wb') as file:
            if compression_method == CM_NONE:
                data = self._peek_content(entry.offset, entry.size, encryption_method)
                if entry.encrypted:
                    data = PakCrypto.decrypt_block(data, file_path, encryption_method)
                file.write(data)
                return
            for x in PakCrypto.generate_block_indices(len(entry.compressed_blocks), encryption_method):
                data = self._peek_block_content(entry.compressed_blocks[x], encryption_method)
                if entry.encrypted:
                    data = PakCrypto.decrypt_block(data, file_path, encryption_method)
                data = PakCompression.decompress_block(data, self._zstd_dict, compression_method)
                file.write(data)

    def dump(self, out_path: PurePath) -> None:
        out_path /= self._mount_point
        for dir_path, dir in self._index.items():
            current_out_path = Path(out_path / dir_path)
            if not current_out_path.exists():
                current_out_path.mkdir(parents=True, exist_ok=True)
            for file_name, entry in dir.items():
                self._write_to_disk(current_out_path / file_name, entry)

        # Generate manifest
        manifest = {
            'tool': 'STARxINJECT_1_0',
            'pak_file': str(self._file_path),
            'mount_point': str(self._mount_point),
            'extracted_at': datetime.now().isoformat(),
            'files': []
        }
        for dir_path, files in self._index.items():
            for fname, entry in files.items():
                manifest['files'].append({
                    'internal_path': str(dir_path / fname).replace('\\', '/'),
                    'uncompressed_size': entry.uncompressed_size,
                    'compression': entry.compression_method,
                    'encryption': entry.encryption_method,
                    'encrypted': entry.encrypted,
                })
        manifest_path = Path(out_path) / 'pak_manifest.json'
        try:
            with open(manifest_path, 'w') as mf:
                json.dump(manifest, mf, indent=2)
            console.print(f"[cyan]📋 Manifest saved: {manifest_path}[/cyan]")
        except Exception as e:
            console.print(f"[yellow]⚠ Could not save manifest: {e}[/yellow]")

def human_size(size: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"

def _load_bgmi_path_index() -> Dict[str, List[str]]:
    """
    Load BGMI.csv from the 'index' subfolder next to the tool.
    Returns a dict: lowercase_filename -> [list of full internal paths].
    Supports hundreds of thousands of entries via streaming read.
    """
    # Try multiple candidate locations for the index folder
    script_dir = Path(__file__).resolve().parent
    candidates = [
        script_dir / "index" / "BGMI.csv",
        BASE_DIR / "index" / "BGMI.csv",
        Path("/storage/emulated/0/Download/STARxINJECT/index/BGMI.csv"),
    ]

    csv_path: Optional[Path] = None
    for c in candidates:
        if c.exists():
            csv_path = c
            break

    if csv_path is None:
        return {}

    index: Dict[str, List[str]] = {}
    try:
        with open(csv_path, "r", encoding="utf-8", errors="replace") as fh:
            first = True
            for line in fh:
                line = line.strip().strip("\r\n")
                if not line:
                    continue
                if first:
                    first = False
                    # Skip header row (FilePath)
                    if line.lower() == "filepath":
                        continue
                internal = line.replace("\\", "/").lstrip("/")
                fname = Path(internal).name.lower()
                index.setdefault(fname, []).append(internal)
    except Exception:
        pass

    return index

def _resolve_path_from_index(
    file_path: Path,
    index: Dict[str, List[str]],
    already_resolved: Dict[str, str],
) -> Optional[str]:
    """
    Given a local file path, try to find its canonical internal PAK path
    from the pre-built BGMI index.

    Resolution priority:
      1. Exact filename match with a unique result -> use it
      2. Multiple matches -> try to narrow by stem+ext, then by parent folder hint
      3. No match -> return None (caller will fall back to manual path)
    """
    fname_lower = file_path.name.lower()

    # Cache hit
    if fname_lower in already_resolved:
        return already_resolved[fname_lower]

    matches = index.get(fname_lower, [])

    if not matches:
        return None

    if len(matches) == 1:
        result = matches[0]
        already_resolved[fname_lower] = result
        return result

    # --- Ambiguous: multiple paths share the same filename ---
    # Strategy A: match by the immediate parent directory name
    parent_hint = file_path.parent.name.lower()
    if parent_hint:
        narrowed = [m for m in matches if Path(m).parent.name.lower() == parent_hint]
        if len(narrowed) == 1:
            result = narrowed[0]
            already_resolved[fname_lower] = result
            return result
        if narrowed:
            matches = narrowed  # still ambiguous but smaller set

    # Strategy B: pick the shortest path (most likely a base asset, not a variant)
    result = min(matches, key=lambda p: len(p))
    already_resolved[fname_lower] = result
    return result

def _create_star_pak_workspace(pak_stem: str) -> tuple:
    """
    Creates a STARx-named workspace folder derived from the PAK filename.

    Structure:
        BASE_DIR/
        └── STARx{PAK_STEM}/
            ├── CUSTOM FILES/    ← user drops their mod files here (inject source)
            └── RESULT PAK/      ← modded PAK output goes here

    Returns:
        (workspace_root, custom_files_dir, result_pak_dir)
    """
    # Sanitize PAK stem — strip spaces, collapse special chars for folder safety
    safe_stem = re.sub(r'[^\w\-.]', '_', pak_stem).strip('_') or "PAK"
    workspace_root  = BASE_DIR / f"STARx{safe_stem}"
    custom_files_dir = workspace_root / "CUSTOM FILES"
    result_pak_dir = workspace_root / "RESULT PAK"

    for folder in (workspace_root, custom_files_dir, result_pak_dir):
        folder.mkdir(parents=True, exist_ok=True)

    return workspace_root, custom_files_dir, result_pak_dir

def run_inject():
    console.print("[white]Auto-detects internal PAK path from BGMI.csv index[/white]")

    out_path = BASE_DIR

    # ── PAK file selection (early — needed to derive workspace name) ─────────
    console.print("[cyan]🔍 Searching for PAK files...[/cyan]")
    pak_files = [f for f in BASE_DIR.iterdir() if f.name.lower().endswith(".pak")]

    if not pak_files:
        console.print("[bold red]❌ No PAK file found in folder![/bold red]")
        console.print(f"[red]📁 Please put a PAK file in: {BASE_DIR}[/red]")
        flush_stdin()
        safe_input("\nPress Enter to continue...")
        return

    if len(pak_files) == 1:
        pak_path = pak_files[0]
        console.print(f"[green]✅ Found PAK: {pak_path.name}[/green]")
    else:
        console.print(f"[yellow]⚠️ Multiple PAK files found:[/yellow]")
        for i, pak in enumerate(pak_files, 1):
            console.print(f"  [{i}] {pak.name}")
        console.print("\n[bold yellow]Enter number to select:[/bold yellow]")
        try:
            choice_pak = int(safe_input("> ").strip())
            if 1 <= choice_pak <= len(pak_files):
                pak_path = pak_files[choice_pak - 1]
                console.print(f"[green]✅ Selected: {pak_path.name}[/green]")
            else:
                console.print("[bold red]❌ Invalid choice![/bold red]")
                flush_stdin()
                safe_input("\nPress Enter to continue...")
                return
        except Exception:
            console.print("[bold red]❌ Invalid input![/bold red]")
            flush_stdin()
            safe_input("\nPress Enter to continue...")
            return

    # ── Create STARx workspace derived from PAK name ─────────────────────────
    workspace_root, custom_files_dir, result_pak_dir = \
        _create_star_pak_workspace(pak_path.stem)

    console.print(
        f"\n[bold magenta]📁 STARx Workspace:[/bold magenta] [cyan]{workspace_root.name}[/cyan]"
    )
    console.print(f"  [dim]├── CUSTOM FILES/  ← drop mod files here[/dim]")
    console.print(f"  [dim]└── RESULT PAK/    ← modded PAK output[/dim]")

    # edit_dir is now the CUSTOM FILES subfolder inside workspace
    edit_dir = custom_files_dir

    # ── Folder existence checks ──────────────────────────────────────────────
    files_in_edit = [
        f for f in edit_dir.rglob("*")
        if f.is_file() and f.name not in ["pak_manifest.json", ".DS_Store"]
    ]
    if not files_in_edit:
        console.print(f"\n[bold yellow]⚠ CUSTOM FILES folder is empty![/bold yellow]")
        console.print(f"[yellow]📁 Drop your mod files into:[/yellow]")
        console.print(f"  [cyan]{edit_dir}[/cyan]")
        console.print("[dim]Then run Custom Inject again.[/dim]")
        flush_stdin()
        safe_input("\nPress Enter to continue...")
        return

    # ── Load BGMI path index ─────────────────────────────────────────────────
    console.print("\n[bold #00FFFF]📖 Loading BGMI path index...[/bold #00FFFF]")
    bgmi_index = _load_bgmi_path_index()

    if bgmi_index:
        console.print(
            f"[green]✅ Index loaded — {len(bgmi_index):,} unique filenames mapped[/green]"
        )
        use_auto_path = True
    else:
        console.print(
            "[yellow]⚠ BGMI.csv not found in 'index/' folder — falling back to manual path[/yellow]"
        )
        console.print(
            "[dim]Tip: place BGMI.csv inside a folder named 'index' next to the tool[/dim]"
        )
        use_auto_path = False

    # ── Fallback manual path (used when index is missing or file not found) ──
    fallback_path: Optional[str] = None
    if not use_auto_path:
        console.print("\n[bold yellow]Enter Target Repacking Path in PAK:[/bold yellow]")
        console.print("[dim](Press Enter for default: Content/Lua/)[/dim]")
        console.print("[dim]Example: Content/Lua/GameLua/Mod/BRMod/Gameplay/Core/[/dim]")
        raw = safe_input("> ").strip()
        flush_stdin()
        if not raw:
            fallback_path = "Content/Lua/"
        else:
            fallback_path = raw if raw.endswith("/") else raw + "/"
        console.print(f"[cyan]🎯 Fallback path: {fallback_path}[/cyan]")

    # ── Build inject plan ────────────────────────────────────────────────────
    try:
        console.print("[cyan]📦 Loading PAK file...[/cyan]")
        pak = TencentPakFile(PurePath(pak_path))
        output_name = f"{pak_path.stem}.pak"
        # Output modded PAK goes into RESULT PAK/ folder
        output_pak = result_pak_dir / output_name

        inject_folder = edit_dir
        files = [
            f for f in inject_folder.rglob("*")
            if f.is_file() and f.name not in ["pak_manifest.json", ".DS_Store"]
        ]

        if not files:
            console.print("[yellow]No files to inject.[/yellow]")
            flush_stdin()
            safe_input("\nPress Enter to continue...")
            return

        dominant = pak.detect_dominant_style()
        console.print(
            f"[cyan]Dominant style: comp={dominant['comp_method']}, "
            f"enc={dominant['enc_method']}, encrypted={dominant['encrypted']}, "
            f"block={dominant['block_size']}[/cyan]"
        )

        # ── REPACK OVERRIDE: PAK-aware config ───────────────────────────────
        pak_name_lower = pak_path.name.lower()
        if "res_pufferpatch" in pak_name_lower:
            dominant["comp_method"] = 1       # CM_ZLIB
            dominant["enc_method"]  = 47      # SM4_NEW(47)
            dominant["encrypted"]   = True
            dominant["block_size"]  = 54326
            console.print(
                f"[bold yellow]⚡ res_pufferpatch override: "
                f"comp=ZLIB(1), enc=SM4_NEW(47), encrypted=True, block=54326[/bold yellow]"
            )
        else:
            # game_patch and all other PAKs — keep dominant style as-is
            console.print(
                f"[bold cyan]⚡ Using detected dominant style (no override)[/bold cyan]"
            )
        # ────────────────────────────────────────────────────────────────────

        inject_plan = []
        resolution_cache: Dict[str, str] = {}   # fname_lower -> resolved internal path
        unresolved_files: List[Path] = []

        console.print("\n[bold #00FFFF]🧭 Resolving internal PAK paths...[/bold #00FFFF]")

        for f in files:
            internal_path: Optional[str] = None

            if use_auto_path:
                resolved = _resolve_path_from_index(f, bgmi_index, resolution_cache)
                if resolved:
                    internal_path = resolved
                    console.print(
                        f"  [green]✓[/green] [white]{f.name}[/white] "
                        f"[dim]→ {internal_path}[/dim]"
                    )
                else:
                    console.print(
                        f"  [yellow]⚠[/yellow] [white]{f.name}[/white] "
                        f"[dim]not found in index[/dim]"
                    )
                    unresolved_files.append(f)

            if internal_path is None:
                # Use fallback: either manual path or relative path inside inject_folder
                if fallback_path:
                    rel = str(f.relative_to(inject_folder)).replace("\\", "/")
                    internal_path = (
                        fallback_path + rel
                        if not rel.startswith(fallback_path)
                        else rel
                    )
                else:
                    # auto mode but file not in index — ask user for this specific file
                    console.print(
                        f"\n[bold yellow]Manual path needed for:[/bold yellow] {f.name}"
                    )
                    console.print("[dim]Press Enter to skip this file[/dim]")
                    manual = safe_input(f"  Internal path for {f.name}: ").strip()
                    flush_stdin()
                    if not manual:
                        console.print(f"  [red]✗ Skipping {f.name}[/red]")
                        continue
                    internal_path = manual.replace("\\", "/").lstrip("/")

            inject_plan.append({
                "src_path":      f,
                "internal_path": internal_path,
                "comp_method":   dominant["comp_method"],
                "enc_method":    dominant["enc_method"],
                "encrypted":     dominant["encrypted"],
                "block_size":    dominant["block_size"],
            })

        # ── Summary before inject ────────────────────────────────────────────
        console.print("\n[bold #00FFFF]📊 Inject Summary:[/bold #00FFFF]")
        console.print(f"  [green]✓ Resolved  : {len(inject_plan)} file(s)[/green]")
        if unresolved_files and not fallback_path:
            skipped = len(files) - len(inject_plan)
            if skipped:
                console.print(f"  [red]✗ Skipped   : {skipped} file(s)[/red]")

        if not inject_plan:
            console.print("[bold red]❌ Nothing to inject — aborting.[/bold red]")
            flush_stdin()
            safe_input("\nPress Enter to continue...")
            return

        # Print the resolved plan as a table
        table = Table(title="Inject Plan", show_lines=False, box=None)
        table.add_column("File", style="#00CCFF", no_wrap=True)
        table.add_column("→ Internal PAK Path", style="#FFFF00")
        for item in inject_plan:
            table.add_row(
                Path(str(item["src_path"])).name,
                item["internal_path"],
            )
        console.print(table)

        # ── Confirm ─────────────────────────────────────────────────────────
        console.print("\n[bold yellow]Proceed with inject? (Y/n):[/bold yellow]")
        confirm = safe_input("> ").strip().lower()
        flush_stdin()
        if confirm == "n":
            console.print("[yellow]Inject cancelled.[/yellow]")
            return

        console.print("[cyan]🔄 Running inject...[/cyan]")
        pak.inject_files(inject_plan, Path(output_pak))
        console.print(f"\n[bold green]✅ Inject complete![/bold green]")
        console.print(
            f"\n[bold magenta]📁 STARx{pak_path.stem}/[/bold magenta]"
        )
        console.print(f"  [yellow]├── CUSTOM FILES/[/yellow]  [dim]← your mod files[/dim]")
        console.print(f"  [bold white]└── RESULT PAK/{output_name}[/bold white]  [dim]← modded PAK[/dim]")
        console.print(f"\n[green]Processed {len(inject_plan)} file(s).[/green]")

    except Exception as e:
        console.print(f"[bold red]❌ Error: {e}[/bold red]")
        import traceback
        traceback.print_exc()

    flush_stdin()

def print_inject_banner():
    os.system('clear' if os.name == 'posix' else 'cls')
    now = datetime.now()
    CY = "[1;36m"; GD = "[1;33m"; WH = "[1;37m"
    GR = "[1;32m"; DM = "[2m"; RS = "[0m"
    print()
    print(f'  {CY}I N J E C T{RS}   {GD}v1.0{RS}')
    print(f'  {DM}Custom File Injector  |  Termux{RS}')
    print(f'  {GD}{now.strftime("%d-%m-%Y")}{RS}  {CY}{now.strftime("%H:%M:%S")}{RS}')
    print()

def _list_pak_contents(pak_files):
    if not pak_files:
        console.print("[red]❌ No PAK files found in BASE_DIR![/red]")
        flush_stdin()
        safe_input("\nPress Enter to continue...")
        return

    console.print("\n[cyan]Select PAK file to list:[/cyan]")
    for i, p in enumerate(pak_files, 1):
        console.print(f"  [{i}] {p.name} ({human_size(p.stat().st_size)})")
    try:
        choice = int(safe_input("> ").strip())
        flush_stdin()
        if 1 <= choice <= len(pak_files):
            pak_path = pak_files[choice - 1]
        else:
            console.print("[red]Invalid choice.[/red]")
            return
    except:
        console.print("[red]Invalid input.[/red]")
        return

    console.print(f"\n[cyan]📦 Loading {pak_path.name}...[/cyan]")
    try:
        pak = TencentPakFile(PurePath(pak_path))
        paths = pak.list_existing_paths()
        console.print(f"[green]✅ {len(paths):,} file(s) found[/green]")

        table = Table(title=f"PAK Contents: {pak_path.name}", show_lines=False, box=None)
        table.add_column("#", style="dim", width=6)
        table.add_column("Internal Path", style="#00CCFF")

        for idx, p in enumerate(paths, 1):
            table.add_row(str(idx), p)

        console.print(table)

        console.print(f"\n[dim]Total: {len(paths):,} files[/dim]")
    except Exception as e:
        console.print(f"[red]❌ Error loading PAK: {e}[/red]")

    flush_stdin()
    safe_input("\nPress Enter to continue...")

def _clean_workspaces(star_dirs):
    if not star_dirs:
        console.print("[yellow]⚠ No STARx* workspace folders found.[/yellow]")
    else:
        console.print(f"[cyan]Found {len(star_dirs)} workspace folder(s):[/cyan]")
        for d in star_dirs:
            console.print(f"  [dim]• {d.name}[/dim]")
        console.print("\n[yellow]Delete all? (y/N):[/yellow]")
        confirm = safe_input("> ").strip().lower()
        flush_stdin()
        if confirm == "y":
            removed = 0
            for d in star_dirs:
                try:
                    shutil.rmtree(d)
                    console.print(f"  [green]✓ Removed {d.name}[/green]")
                    removed += 1
                except Exception as e:
                    console.print(f"  [red]✗ Error removing {d.name}: {e}[/red]")
            console.print(f"\n[green]✔ Cleaned {removed} workspace(s).[/green]")
        else:
            console.print("[dim]Cancelled.[/dim]")

    flush_stdin()
    safe_input("\nPress Enter to continue...")

# ==============================================================================
# LUA TOOL — merged from tool.py (BGMI Lua Decompile / Recompile)
# ==============================================================================

# ── Themes ──────────────────────────────────────────────────────────────────

NEON = "bright_white"
ERR = "red"
WARN = "yellow"
ACCENT = "cyan"
MUTED = "dim white"
SUCCESS = "green"

# ── ANIMATED BORDER ENGINE ──────────────────────────────────────────────────

class AnimatedBorder:
    _instance = None
    def __init__(self):
        self._start_time = time.time()
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    def get_rainbow_color(self, offset=0, speed=1.0):
        hue = (time.time() * speed + offset) % 1.0
        r, g, b = colorsys.hsv_to_rgb(hue, 0.9, 1.0)
        return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"
    def get_moving_border_style(self, position=0, speed=0.8):
        offset = (position / 8.0) + (time.time() * speed * 0.1)
        return self.get_rainbow_color(offset % 1.0, speed)

# ==============================================================================
# HEXA CORE UI - PROFESSIONAL
# ==============================================================================

def get_rainbow_color(offset=0, speed=1.0):
    return AnimatedBorder.get_instance().get_rainbow_color(offset, speed)

def hexa_alert(message: str, kind: str = "info") -> None:
    tags = {
        "success": ("✓", SUCCESS),
        "error": ("✗", ERR),
        "warning": ("⚠", WARN),
        "info": ("▶", ACCENT),
    }
    tag, color = tags.get(kind, tags["info"])
    console.print(f"  {tag}  {message}", style=color)

def hexa_prompt(label: str) -> str:
    console.print(f"  {label}", style=f"bold {NEON}")
    return safe_input("  └─> ").strip()

def print_main_banner(title=""):
    os.system('cls' if os.name == 'nt' else 'clear')
    try:
        term_width = shutil.get_terminal_size().columns
    except:
        term_width = 80
    BOX_WIDTH = 60
    padding = max(0, (term_width - BOX_WIDTH) // 2)
    pad = " " * padding
    ab = AnimatedBorder.get_instance()
    top_line = "╔" + "═" * (BOX_WIDTH - 2) + "╗"
    sep_line = "╠" + "═" * (BOX_WIDTH - 2) + "╣"
    sep2_line = "╟" + "─" * (BOX_WIDTH - 2) + "╢"
    bot_line = "╚" + "═" * (BOX_WIDTH - 2) + "╝"
    c1 = ab.get_moving_border_style(0, 0.6)
    c2 = ab.get_moving_border_style(4, 0.6)
    c3 = ab.get_moving_border_style(8, 0.6)
    def make_center_line(text):
        content_len = len(text)
        total_pad = BOX_WIDTH - 2 - content_len
        left_pad = total_pad // 2
        right_pad = total_pad - left_pad
        return "║" + " " * left_pad + text + " " * right_pad + "║"
    title_text = "STAR LUA TOOL"
    console.print(pad + f"[{c1}]{top_line}[/{c1}]")
    console.print(pad + make_center_line(title_text), style="bold green")
    console.print(pad + f"[{c2}]{sep_line}[/{c2}]")
    console.print(pad + make_center_line("NOOB COPY PASTER DEVELOPER @Youmeanu"), style="bold green")
    console.print(pad + f"[{c3}]{bot_line}[/{c3}]")
    console.print()
    if title:
        console.print(f"  {title}", style=f"bold {ACCENT}")
        console.print(f"  {'─' * len(title)}", style=MUTED)

# ==============================================================================
# SHARED DIRECTORY CONFIGURATION
# ==============================================================================

LUA_PAK_ROOT = Path("LUA ENC TOOL")
SOURCE_DIR = LUA_PAK_ROOT / "SOURCE"
REAL_DIR   = LUA_PAK_ROOT / "LUA_ORIGINAL"
UNPACK_DIR = LUA_PAK_ROOT / "LUA_EDIT"
EDIT_DIR   = LUA_PAK_ROOT / "COMPILED"
CONFIG_FILE_PATH = LUA_PAK_ROOT / "config.json"
REPORTS_DIR = LUA_PAK_ROOT / "reports"

FORCE_COMPILE = True
SKIP_ALL_FIXES = True

def setup_directories():
    for d in [REAL_DIR, UNPACK_DIR, EDIT_DIR, SOURCE_DIR, REPORTS_DIR]:
        try: d.mkdir(parents=True, exist_ok=True)
        except OSError as e: console.print(f"Error creating {d}: {e}")

def get_real_files():
    return [f for f in os.listdir(REAL_DIR) if f.lower().endswith((".lua",".luac",".slua"))] if REAL_DIR.exists() else []

def get_unpack_files():
    return [f for f in os.listdir(UNPACK_DIR) if f.endswith(".lua")] if UNPACK_DIR.exists() else []

# ==============================================================================
# TOOLCHAIN — LUA CORE (FULL)
# ==============================================================================

def _load_xor_key() -> bytes:
    env_key = os.environ.get('BGMI_XOR_KEY')
    if env_key:
        try:
            key_bytes = bytes.fromhex(env_key.replace(' ', '').replace(':', '').replace('-', ''))
            if len(key_bytes) == 32: return key_bytes
        except ValueError: pass
    return bytes([0x11, 0x21, 0x36, 0x47, 0x46, 0x57, 0xA7, 0x8D, 0x9D, 0x84, 0x90, 0xD8, 0xAB, 0x00, 0x8C, 0x35, 0x26, 0x1A, 0xF7, 0xE4, 0x58, 0x05, 0xB8, 0xB3, 0x15, 0x07, 0xD0, 0x2C, 0x1E, 0x8F, 0xF6, 0xC8])

STRING_XOR_KEY = _load_xor_key()

_BGMI_TO_STD = [13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,0,1,2,3,4,5,6,7,8,9,10,11,12,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46]
BGMI_TO_STD = _BGMI_TO_STD + [i for i in range(len(_BGMI_TO_STD), 64)]
STD_TO_BGMI = {v: k for k, v in enumerate(BGMI_TO_STD) if k < len(BGMI_TO_STD)}
STD_FMT = [0,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,2,0,0,0,0,0,0,0,0,2,2,0,2,0,1,0,3]
iABC, iABx, iAsBx, iAx = 0, 1, 2, 3
HEADER_SIZE = 33

class BinaryReader:
    def __init__(self, data: bytes, sizet: int = 4, body_key: bytes = None, key_base: int = 0):
        self.data = bytearray(data); self.pos = 0; self.sizet = sizet
        self.body_key = body_key; self.key_base = key_base
    def _bx(self, idx: int) -> int:
        if not self.body_key: return 0
        i = idx - self.key_base
        if i < 0: return 0
        return self.body_key[i % len(self.body_key)]
    def read(self, n: int) -> bytes:
        if self.pos + n > len(self.data): raise EOFError()
        v = self.data[self.pos:self.pos+n]
        self.pos += n
        if self.body_key:
            v = bytes(b ^ self._bx(self.pos - n + k) for k, b in enumerate(v))
        return v
    def byte(self) -> int:
        if self.pos >= len(self.data): raise EOFError()
        v = self.data[self.pos] ^ self._bx(self.pos)
        self.pos += 1
        return v
    def int32(self) -> int:
        return struct.unpack_from('<i', self.read(4))[0]
    def uint32(self) -> int:
        return struct.unpack_from('<I', self.read(4))[0]
    def uint64(self) -> int:
        return struct.unpack_from('<Q', self.read(8))[0]
    def size(self) -> int:
        return self.uint64() if self.sizet == 8 else self.uint32()
    def double(self) -> float:
        return struct.unpack_from('<d', self.read(8))[0]
    def int64(self) -> int:
        return struct.unpack_from('<q', self.read(8))[0]
    def bytes(self, n: int) -> bytes:
        return self.read(n)
    def pubg_string(self) -> Optional[str]:
        sz = self.byte()
        if sz == 0xFF: sz = self.uint32()
        if sz == 0: return None
        sz -= 1
        enc = self.bytes(sz)
        dec = bytes(enc[i] ^ STRING_XOR_KEY[i % 32] for i in range(len(enc)))
        try: return dec.decode('utf-8', errors='replace')
        except Exception: return dec.decode('latin-1')
    def std_string(self) -> Optional[str]:
        sz = self.byte()
        if sz == 0xFF:
            if self.sizet == 8:
                if self.pos + 8 > len(self.data): raise EOFError()
                sz = struct.unpack_from('<Q', self.data, self.pos)[0]; self.pos += 8
            else: sz = self.uint32()
        if sz == 0: return None
        sz -= 1
        raw = self.bytes(sz)
        try: return raw.decode('utf-8', errors='replace')
        except Exception: return raw.decode('latin-1')

class BinaryWriter:
    def __init__(self): self.buf = bytearray()
    def byte(self, v): self.buf.append(v & 0xFF)
    def int32(self, v): self.buf.extend(struct.pack('<i', v))
    def uint32(self, v): self.buf.extend(struct.pack('<I', v))
    def int64(self, v): self.buf.extend(struct.pack('<q', v))
    def double(self, v): self.buf.extend(struct.pack('<d', v))
    def raw(self, data): self.buf.extend(data)
    def lua_string(self, s: Optional[str], is_pubg: bool = False):
        if s is None: self.byte(0); return
        e = s.encode('utf-8') if isinstance(s, str) else s
        sz = len(e) + 1
        if sz < 0xFF: self.byte(sz)
        else: self.byte(0xFF); self.uint32(sz)
        if is_pubg:
            enc = bytes(e[i] ^ STRING_XOR_KEY[i % 32] for i in range(len(e)))
            self.raw(enc)
        else: self.raw(e)
    def lua_inst(self, op, A, B, C, Bx, sBx, Ax, fmt):
        op &= 0x3F
        if   fmt == iABC:  r = op | ((A & 0xFF)<<6) | ((C & 0x1FF)<<14) | ((B & 0x1FF)<<23)
        elif fmt == iABx:  r = op | ((A & 0xFF)<<6) | ((Bx & 0x3FFFF)<<14)
        elif fmt == iAsBx: r = op | ((A & 0xFF)<<6) | (((sBx+131071) & 0x3FFFF)<<14)
        elif fmt == iAx:   r = op | ((Ax & 0x3FFFFFF)<<6)
        else: r = 0
        self.uint32(r)
    def get_data(self) -> bytes: return bytes(self.buf)

def _convert_function(reader: BinaryReader, writer: BinaryWriter, to_std: bool = True, opmap: list = None, inst64: bool = False):
    if opmap is None:
        opmap = BGMI_TO_STD if to_std else STD_TO_BGMI
    src = reader.pubg_string() if to_std else reader.std_string()
    writer.lua_string(src, is_pubg=(not to_std))
    linedefined = reader.int32(); writer.int32(linedefined)
    writer.int32(reader.int32())
    writer.byte(reader.byte()); writer.byte(reader.byte()); writer.byte(reader.byte())
    csz = reader.size(); writer.uint32(csz)
    if csz > 2_000_000: raise ValueError("code size")
    for _ in range(csz):
        if inst64:
            raw = reader.uint64()
            bop = raw & 0x3F; A = (raw >> 6) & 0xFF; B = (raw >> 23) & 0x1FF; C = (raw >> 14) & 0x1FF
            Bx = (raw >> 32) & 0xFFFFFFFF
            sBx = Bx - 0x100000000 if Bx >= 0x80000000 else Bx
            Ax = (raw >> 32) & 0xFFFFFFFF
        else:
            raw = reader.uint32()
            bop = raw & 0x3F; A = (raw >> 6) & 0xFF; B = (raw >> 23) & 0x1FF; C = (raw >> 14) & 0x1FF
            Bx = (raw >> 14) & 0x3FFFF; sBx = Bx - 131071; Ax = (raw >> 6) & 0x3FFFFFF
        sop = opmap[bop] if bop < len(opmap) else bop
        fmt = STD_FMT[sop] if sop < len(STD_FMT) else iABC
        writer.lua_inst(sop, A, B, C, Bx, sBx, Ax, fmt)
    nk = reader.size(); writer.uint32(nk)
    if nk > 2_000_000: raise ValueError("consts")
    for _ in range(nk):
        t = reader.byte(); writer.byte(t)
        if t == 0: pass
        elif t == 1: writer.byte(reader.byte())
        elif t == 3: writer.double(reader.double())
        elif t == 19: writer.int64(reader.int64())
        elif t in (4, 20):
            s = reader.pubg_string() if to_std else reader.std_string()
            writer.lua_string(s, is_pubg=(not to_std))
        else: raise ValueError(f"Unknown constant type 0x{t:02X}")
    nups = reader.size(); writer.uint32(nups)
    if nups > 1_000_000: raise ValueError("nups")
    for _ in range(nups): writer.byte(reader.byte()); writer.byte(reader.byte())
    npts = reader.size(); writer.uint32(npts)
    if npts > 200_000: raise ValueError("protos")
    for _ in range(npts): _convert_function(reader, writer, to_std, opmap, inst64)
    nln = reader.size()
    if nln > 10_000_000: raise ValueError("lines")
    if to_std:
        lines = []; cur = linedefined
        for _ in range(nln):
            d = reader.byte()
            cur += d if d <= 127 else d - 256
            lines.append(cur)
        writer.uint32(len(lines))
        for ln in lines: writer.int32(ln)
        nab = reader.size()
        writer.uint32(nab)
        for _ in range(nab):
            writer.uint32(reader.uint32())
            writer.uint32(reader.uint32())
    else:
        lines = [reader.int32() for _ in range(nln)]
        writer.uint32(len(lines))
        prev = linedefined
        for ln in lines:
            delta = ln - prev
            if -128 <= delta <= 127: writer.byte(delta & 0xFF)
            else: writer.byte(0x00); writer.int32(delta)
            prev = ln
        nab = reader.size()
        writer.uint32(nab)
        for _ in range(nab):
            writer.uint32(reader.uint32())
            writer.uint32(reader.uint32())
    nloc = reader.size(); writer.uint32(nloc)
    for _ in range(nloc):
        s = reader.pubg_string() if to_std else reader.std_string()
        writer.lua_string(s, is_pubg=(not to_std))
        writer.int32(reader.int32()); writer.int32(reader.int32())
    nupn = reader.size(); writer.uint32(nupn)
    for _ in range(nupn):
        s = reader.pubg_string() if to_std else reader.std_string()
        writer.lua_string(s, is_pubg=(not to_std))

STD_HEADER = b'\x1bLua\x53\x00\x19\x93\x0d\x0a\x1a\x0a\x04\x04\x04\x08\x08'
IDENTITY_OPMAP = list(range(64))

def bgmi_to_std(data: bytes, opmap: list = None, use_std_header: bool = True, inst64: bool = False, sizet: int = 4, func_offset: int = None, body_key: bytes = None) -> bytes:
    if data[:4] != b'\x1bLua': raise ValueError("Not a valid Lua bytecode file")
    if opmap is None: opmap = BGMI_TO_STD
    reader = BinaryReader(data, sizet=sizet, body_key=body_key, key_base=34); writer = BinaryWriter()
    if use_std_header:
        writer.raw(STD_HEADER)
    else:
        hdr = bytearray(data[:HEADER_SIZE]); hdr[13] = 4
        writer.raw(hdr)
    if func_offset is None:
        reader.pos = HEADER_SIZE
        nibble_flag = reader.byte()
        if not use_std_header:
            writer.byte(nibble_flag)
    else:
        reader.pos = func_offset
    _convert_function(reader, writer, to_std=True, opmap=opmap, inst64=inst64)
    return writer.get_data()

def _validate_std(data: bytes) -> bool:
    try:
        r = BinaryReader(data, sizet=4)
        r.pos = len(STD_HEADER)
        def walk(depth=0):
            if depth > 100: return False
            r.std_string()
            r.int32(); r.int32()
            r.byte(); r.byte(); r.byte()
            csz = r.uint32()
            if csz > 10_000_000: raise ValueError()
            for _ in range(csz):
                if (r.uint32() & 0x3F) > 46: raise ValueError("opcode")
            nk = r.uint32()
            if nk > 10_000_000: raise ValueError()
            for _ in range(nk):
                t = r.byte()
                if t == 0: pass
                elif t == 1: r.byte()
                elif t == 3: r.double()
                elif t == 19: r.int64()
                elif t in (4, 20): r.std_string()
                else: raise ValueError("const")
            nups = r.uint32()
            for _ in range(nups): r.byte(); r.byte()
            npts = r.uint32()
            if npts > 10_000_000: raise ValueError()
            for _ in range(npts):
                if not walk(depth + 1): return False
            nln = r.uint32()
            for _ in range(nln): r.int32()
            nab = r.uint32()
            for _ in range(nab): r.uint32(); r.uint32()
            nloc = r.uint32()
            for _ in range(nloc):
                r.std_string(); r.int32(); r.int32()
            nupn = r.uint32()
            for _ in range(nupn): r.std_string()
            return True
        return walk()
    except Exception:
        return False

def std_to_bgmi(data: bytes) -> bytes:
    if data[:4] != b'\x1bLua': raise ValueError("Not a valid Lua bytecode file")
    sizet = data[13] if data[13] in (4, 8) else 4
    reader = BinaryReader(data, sizet=sizet); writer = BinaryWriter()
    hdr = bytearray(data[:HEADER_SIZE]); hdr[13] = 4
    writer.raw(hdr); reader.pos = HEADER_SIZE
    nibble_flag = reader.byte(); writer.byte(nibble_flag)
    _convert_function(reader, writer, to_std=False)
    return writer.get_data()

def convert_file(inp: str, outp: str = None) -> Tuple[bool, str]:
    if not outp: outp = os.path.splitext(inp)[0] + '.std.luac'
    try:
        with open(inp, 'rb') as f: data = f.read()
    except Exception as e: return False, f"Cannot read input file: {e}"
    if len(data) < 34 or data[:4] != b'\x1bLua':
        try: shutil.copy2(inp, outp); return True, outp
        except: return False, "Failed to copy non-Lua file"
    nibble_flag = data[33]
    if nibble_flag > 2: nibble_flag = 0; data = bytearray(data); data[33] = 0; data = bytes(data)
    if nibble_flag > 1:
        fixed = bytearray(data[:34])
        for i in range(34, len(data)):
            b = data[i]; fixed.append(((b << 4) & 0xF0) | ((b >> 4) & 0x0F))
        data = bytes(fixed)
    try:
        std_data = bgmi_to_std(data)
        with open(outp, 'wb') as f: f.write(std_data)
        return True, outp
    except Exception:
        try: shutil.copy2(inp, outp); return True, outp
        except: return False, "Conversion failed"

def repack_to_pubg(std_luac_path: str, original_pubg_path: str, outp: str = None, pad_to_size: int = None) -> Tuple[bool, str]:
    if not outp: outp = os.path.splitext(std_luac_path)[0] + '.pubg.luac'
    try:
        with open(original_pubg_path, 'rb') as f: orig_data = f.read()
    except Exception as e: return False, f"Cannot read original: {e}"
    if len(orig_data) < 34 or orig_data[:4] != b'\x1bLua': return False, "Original not valid Lua bytecode"
    header = orig_data[:33]; nibble_flag = orig_data[33]
    if nibble_flag > 2: nibble_flag = 0
    try:
        with open(std_luac_path, 'rb') as f: std_data = f.read()
    except Exception as e: return False, f"Cannot read std luac: {e}"
    try:
        bgmi_data = std_to_bgmi(std_data)
        bgmi_data = header + bytes([nibble_flag]) + bgmi_data[34:]
        if nibble_flag > 1:
            data_list = bytearray(bgmi_data[:34])
            for i in range(34, len(bgmi_data)):
                b = bgmi_data[i]; data_list.append(((b << 4) & 0xF0) | ((b >> 4) & 0x0F))
            bgmi_data = bytes(data_list)
        if pad_to_size is not None and len(bgmi_data) < pad_to_size:
            bgmi_data += b'\x00' * (pad_to_size - len(bgmi_data))
        with open(outp, 'wb') as f: f.write(bgmi_data)
        return True, outp
    except Exception as e: return False, f"Repack failed: {e}"

UNLUAC_JAR = None
for _cand in [
    SOURCE_DIR / "unluac_patched.jar",
    SOURCE_DIR / "unluac.jar",
    LUA_PAK_ROOT / "unluac_patched.jar",
    LUA_PAK_ROOT / "unluac.jar",
]:
    if _cand.exists():
        UNLUAC_JAR = str(_cand)
        break
if UNLUAC_JAR is None:
    UNLUAC_JAR = str(SOURCE_DIR / "unluac_patched.jar")
JAVA_CMD = "java"
BUNDLED_JDK_CANDIDATES = list(SOURCE_DIR.glob("jdk*/bin/java.exe")) + list(SOURCE_DIR.glob("jdk*/bin/java"))
if BUNDLED_JDK_CANDIDATES: JAVA_CMD = str(BUNDLED_JDK_CANDIDATES[0])

LUADEC_BIN = None
for _cand in [
    Path(__file__).resolve().parent / "luadec",
    SOURCE_DIR / "luadec",
    LUA_PAK_ROOT / "luadec",
]:
    if _cand.exists():
        LUADEC_BIN = str(_cand)
        break
if LUADEC_BIN is None:
    LUADEC_BIN = shutil.which("luadec") or ""

def get_luac_cmd() -> str:
    for name in ["luac5.3", "luac53", "luac5.3.exe", "luac53.exe"]:
        p = SOURCE_DIR / name
        if p.exists(): return str(p)
    for name in ["luac5.3", "luac53.exe"]:
        w = shutil.which(name)
        if w: return w
    return "luac5.3"

LUAC_PATH = get_luac_cmd()
STRIP_DEBUG = True

_BODY_KEYS = (
    (None, "plain"),
    (b'\x78\x56', "x7856"),
    (b'\x56\x78', "x5678"),
    (b'\x78\x56\x34\x12', "x78563412"),
    (b'\x56\x78\x12\x34', "x56781234"),
    (b'\x12\x34\x56\x78', "x12345678"),
    (b'\x34\x12\x78\x56', "x34127856"),
    (b'\x28\x40', "x2840"),
    (b'\x40\x28', "x4028"),
    (b'\x01', "x01"),
    (STRING_XOR_KEY, "strkey"),
)

LUA_MAGIC = b'\x1bLua'

def _nibble(data: bytes) -> bytes:
    b = bytearray(data[:34])
    for i in range(34, len(data)):
        v = data[i]
        b.append(((v << 4) & 0xF0) | ((v >> 4) & 0x0F))
    return bytes(b)

def _xor_bytes(buf: bytes, key: bytes, start: int = 0) -> bytes:
    b = bytearray(buf)
    for i in range(start, len(b)):
        b[i] ^= key[i % len(key)]
    return bytes(b)

def _find_lua_magic_offsets(data: bytes) -> List[int]:
    """Find every plausible Lua bytecode signature in the buffer.

    Encrypted / junked files often prepend garbage to the real bytecode,
    so the magic may live at offset > 0 instead of at the start.
    """
    offsets = []
    idx = 0
    while True:
        idx = data.find(LUA_MAGIC, idx)
        if idx == -1:
            break
        if idx + 34 <= len(data):
            ver = data[idx + 4]
            if 0x40 <= ver <= 0x5F:  # Lua 4.x / 5.x version nibble
                offsets.append(idx)
        idx += 1
    return offsets

def _make_base_candidates(data: bytes) -> List[Tuple[str, bytes, bytes]]:
    out = []
    for key, kname in _BODY_KEYS:
        for name, buf in (("raw", data), ("nib", _nibble(data))):
            if key is None:
                out.append((f"{kname}-{name}", None, buf))
            else:
                b = bytearray(buf)
                for i in range(34, len(b)):
                    b[i] ^= key[i % len(key)]
                out.append((f"{kname}-{name}", key, bytes(b)))
    return out

def _sweep_std_variants(label: str, buf: bytes, out: List[Tuple[str, bytes]], seen: set) -> None:
    for kname, key, b in _make_base_candidates(buf):
        for off in range(23, 49):
            for iw in (8, 4):
                for st in (4, 8):
                    for opname, opmap in (("id", IDENTITY_OPMAP), ("bg", BGMI_TO_STD)):
                        try:
                            conv = bgmi_to_std(
                                b, opmap=opmap, use_std_header=True,
                                inst64=(iw == 8), sizet=st,
                                func_offset=off, body_key=key,
                            )
                            if not _validate_std(conv):
                                continue
                            digest = hashlib.md5(conv).hexdigest()
                            if digest in seen:
                                continue
                            seen.add(digest)
                            out.append((f"{label}-{kname}-s{off}-i{iw}-t{st}-{opname}", conv))
                        except Exception:
                            pass

def _sweep_predec_variants(label: str, buf: bytes, out: List[Tuple[str, bytes]], seen: set) -> None:
    """Sweep for buffers whose metadata is already plain (code pre-decrypted).

    Used for the 'plain metadata + encrypted code region' protection where the
    header tail hides the XOR key (e.g. lia.lua).
    """
    for off in (33, 34, 35, 44, 45):
        for iw in (8, 4):
            for st in (4, 8):
                for opname, opmap in (("id", IDENTITY_OPMAP), ("bg", BGMI_TO_STD)):
                    try:
                        conv = bgmi_to_std(
                            buf, opmap=opmap, use_std_header=True,
                            inst64=(iw == 8), sizet=st,
                            func_offset=off, body_key=None,
                        )
                        if not _validate_std(conv):
                            continue
                        digest = hashlib.md5(conv).hexdigest()
                        if digest in seen:
                            continue
                        seen.add(digest)
                        out.append((f"{label}-s{off}-i{iw}-t{st}-{opname}", conv))
                    except Exception:
                        pass

def _header_key_candidates(data: bytes) -> List[Tuple[str, bytes]]:
    """Candidate XOR keys embedded in the header tail (bytes 17-32).

    Some protections stash the key right after the standard header fields
    (lia.lua has 0x78 0x56 at 17-18 and 0x28 0x77 0x40 at 30-32).
    """
    tail = bytes(data[17:33])
    out = []
    seen = set()
    for start in range(len(tail)):
        for end in range(start + 1, len(tail) + 1):
            key = tail[start:end]
            if not any(key):
                continue
            compact = bytes(b for b in key if b != 0)
            for name, k in (
                (f"hdr{start}-{end}", key),
                (f"hdr{start}-{end}c", compact),
            ):
                if not k or k.hex() in seen:
                    continue
                seen.add(k.hex())
                out.append((name, k))
    return out

def _code_region_starts(data: bytes) -> List[int]:
    """Find where the encrypted code region begins by parsing the plain
    main-function metadata. In this protection scheme the header + function
    metadata stay plaintext; only the code onward is encrypted."""
    starts = []
    for meta in (34, 44):
        try:
            reader = BinaryReader(data, sizet=4)
            reader.pos = meta
            reader.pubg_string()
            reader.int32(); reader.int32()
            reader.byte(); reader.byte(); reader.byte()
            csz = reader.size()
            if 0 < csz < 10_000_000:
                starts.append(reader.pos)
        except Exception:
            pass
    return sorted(set(starts))

def _code_region_ends(data: bytes) -> List[int]:
    """Where the code region ends (= where the constants/protos begin) under
    both the 32-bit and 64-bit instruction assumptions."""
    ends = []
    for meta in (34, 44):
        try:
            reader = BinaryReader(data, sizet=4)
            reader.pos = meta
            reader.pubg_string()
            reader.int32(); reader.int32()
            reader.byte(); reader.byte(); reader.byte()
            csz = reader.size()
            if 0 < csz < 10_000_000:
                for iw in (4, 8):
                    ends.append(reader.pos + csz * iw)
        except Exception:
            pass
    return sorted(set(ends))

def _code_xor_buffers(data: bytes, keys: List[Tuple[str, bytes]]) -> List[Tuple[str, bytes]]:
    """XOR only the encrypted code region (metadata stays plain) with each key."""
    out = []
    for code_start in _code_region_starts(data):
        for kname, key in keys:
            try:
                b = bytearray(data)
                klen = len(key)
                for i in range(code_start, len(b)):
                    b[i] ^= key[(i - code_start) % klen]
                out.append((f"codex@{code_start}-{kname}", bytes(b)))
            except Exception:
                pass
    return out

def _code_aes_buffers(data: bytes) -> List[Tuple[str, bytes]]:
    """Try AES-ECB on the encrypted code region with header-derived keys."""
    out = []
    if len(data) < 50:
        return out
    tail_key = bytes(data[17:33])
    meta_key = bytes(data[34:50])
    for code_start in _code_region_starts(data):
        for kname, key in (("aes-hdr", tail_key), ("aes-meta", meta_key)):
            try:
                n = (len(data) - code_start) // 16 * 16
                if n <= 0:
                    continue
                dec = AES.new(key, AES.MODE_ECB).decrypt(bytes(data[code_start:code_start + n]))
                buf = data[:code_start] + dec + data[code_start + n:]
                out.append((f"{kname}@{code_start}", buf))
            except Exception:
                pass
    return out

def _tail_xor_buffers(data: bytes, keys: List[Tuple[str, bytes]]) -> List[Tuple[str, bytes]]:
    """Code region stays plain (possibly 64-bit instructions) and only the
    constants/protos section after it is XOR-encrypted."""
    out = []
    for code_end in _code_region_ends(data):
        for kname, key in keys:
            try:
                b = bytearray(data)
                klen = len(key)
                for i in range(code_end, len(b)):
                    b[i] ^= key[(i - code_end) % klen]
                out.append((f"tailx@{code_end}-{kname}", bytes(b)))
            except Exception:
                pass
    return out

def _probe_plain_parse(data: bytes, inst64: bool, meta: int) -> str:
    """Walk the original bytes exactly like the plain BGMI->std conversion
    (no body key) and report the exact offset where parsing breaks, plus a
    hex context window so the raw bytes at the failure can be inspected."""
    def walk(reader, depth):
        r = reader
        r.pubg_string()
        r.int32(); r.int32()
        r.byte(); r.byte(); r.byte()
        csz = r.size()
        if csz > 2_000_000: return f"csz={csz}@{r.pos}"
        for _ in range(csz):
            if inst64: r.uint64()
            else: r.uint32()
        nk = r.size()
        if nk > 2_000_000: return f"nk={nk}@{r.pos}"
        for _ in range(nk):
            t = r.byte()
            if t == 0: pass
            elif t == 1: r.byte()
            elif t == 3: r.double()
            elif t == 19: r.int64()
            elif t in (4, 20): r.pubg_string()
            else: return f"const-type-0x{t:02X}@{r.pos - 1}"
        nups = r.size()
        if nups > 1_000_000: return f"nups={nups}@{r.pos}"
        for _ in range(nups): r.byte(); r.byte()
        npts = r.size()
        if npts > 200_000: return f"npts={npts}@{r.pos}"
        for _ in range(npts):
            res = walk(r, depth + 1)
            if res: return res
        nln = r.size()
        if nln > 10_000_000: return f"nln={nln}@{r.pos}"
        for _ in range(nln): r.byte()
        nab = r.size()
        if nab > 10_000_000: return f"nab={nab}@{r.pos}"
        for _ in range(nab): r.uint32(); r.uint32()
        nloc = r.size()
        if nloc > 10_000_000: return f"nloc={nloc}@{r.pos}"
        for _ in range(nloc): r.pubg_string(); r.int32(); r.int32()
        nupn = r.size()
        for _ in range(nupn): r.pubg_string()
        return None
    try:
        r = BinaryReader(data, sizet=4)
        r.pos = meta
        res = walk(r, 0)
        if res is None:
            return f"ok@eof({len(data)})"
        ctx = data[max(0, r.pos - 16):r.pos + 48]
        return f"fail:{res} ctx=" + ctx.hex()
    except EOFError:
        ctx = data[max(0, r.pos - 16):r.pos + 48]
        return f"eof@{r.pos} ctx=" + ctx.hex()
    except Exception as e:
        p = getattr(r, 'pos', 0)
        ctx = data[max(0, p - 16):p + 48]
        return f"err:{type(e).__name__}:{e}@{p} ctx=" + ctx.hex()

def _probe_std_parse(data: bytes) -> str:
    """Walk converted (standard-format) bytes exactly like _validate_std but
    report the exact offset where parsing breaks, plus a hex context window."""
    r = BinaryReader(data, sizet=4)
    r.pos = len(STD_HEADER)
    def walk(depth=0):
        r.std_string()
        r.int32(); r.int32()
        r.byte(); r.byte(); r.byte()
        csz = r.uint32()
        if csz > 10_000_000: return f"csz={csz}@{r.pos}"
        for _ in range(csz):
            w = r.uint32()
            if (w & 0x3F) > 46: return f"badop={w & 0x3F}@{r.pos - 4}"
        nk = r.uint32()
        if nk > 10_000_000: return f"nk={nk}@{r.pos}"
        for _ in range(nk):
            t = r.byte()
            if t == 0: pass
            elif t == 1: r.byte()
            elif t == 3: r.double()
            elif t == 19: r.int64()
            elif t in (4, 20): r.std_string()
            else: return f"const-type-0x{t:02X}@{r.pos - 1}"
        nups = r.uint32()
        if nups > 1_000_000: return f"nups={nups}@{r.pos}"
        for _ in range(nups): r.byte(); r.byte()
        npts = r.uint32()
        if npts > 200_000: return f"npts={npts}@{r.pos}"
        for _ in range(npts):
            res = walk(depth + 1)
            if res: return res
        nln = r.uint32()
        if nln > 10_000_000: return f"nln={nln}@{r.pos}"
        for _ in range(nln): r.int32()
        nab = r.uint32()
        if nab > 10_000_000: return f"nab={nab}@{r.pos}"
        for _ in range(nab): r.uint32(); r.uint32()
        nloc = r.uint32()
        if nloc > 10_000_000: return f"nloc={nloc}@{r.pos}"
        for _ in range(nloc): r.std_string(); r.int32(); r.int32()
        nupn = r.uint32()
        for _ in range(nupn): r.std_string()
        return None
    try:
        res = walk(0)
        if res is None: return f"ok@eof({len(data)})"
        ctx = data[max(0, r.pos - 16):r.pos + 32]
        return f"fail:{res} ctx=" + ctx.hex()
    except EOFError:
        ctx = data[max(0, r.pos - 16):r.pos + 32]
        return f"eof@{r.pos} ctx=" + ctx.hex()
    except Exception as e:
        p = getattr(r, 'pos', 0)
        ctx = data[max(0, p - 16):p + 32]
        return f"err:{type(e).__name__}:{e}@{p} ctx=" + ctx.hex()

_LIA_DEBUG: List[str] = []

def build_std_variants(inp: str) -> List[Tuple[str, bytes]]:
    try:
        with open(inp, 'rb') as f: data = f.read()
    except Exception:
        return []
    variants = []
    seen = set()
    if len(data) < 34:
        variants.append(("copy", data))
        return variants

    # 0) lia.lua-style fast path: standard Lua 5.3 header + BGMI tail (bytes
    #    17-33), function metadata at 34, 4-byte instructions, strings XOR'd with
    #    STRING_XOR_KEY.  Everything except strings is plaintext, so no body-key
    #    sweep is needed — we only remap opcodes (identity or BGMI) and rebuild a
    #    clean standard 17-byte header so the stock unluac.jar / luadec can read
    #    it.  The code region itself may additionally be XOR'd with a key stashed
    #    in the header tail (bytes 17-32) or one of the known body keys — try all
    #    of those combinations too.  These candidates are inserted first because
    #    they are the most likely to be correct for this layout.  Progress is
    #    logged to _LIA_DEBUG so the failure report shows exactly what happened.
    try:
        _LIA_DEBUG.append(f"lia-fastpath: enter size={len(data)}")
        _rp = BinaryReader(data, sizet=4)
        _rp.pos = 34
        _src = _rp.pubg_string()
        _LIA_DEBUG.append(f"lia-fastpath: src={_src!r} pos={_rp.pos}")
        _rp.int32(); _rp.int32()
        _rp.byte(); _rp.byte(); _rp.byte()
        _csz = _rp.size()
        _flag33 = data[33] if len(data) > 33 else -1
        _code_start = _rp.pos
        _LIA_DEBUG.append(f"lia-fastpath: csz={_csz} flag33={_flag33} code_start={_code_start}")
        if 0 < _csz < 2_000_000 and _flag33 <= 2:
            fbufs = [("plain", data)]
            for kname, key in _header_key_candidates(data):
                b = bytearray(data)
                klen = len(key)
                for i in range(_code_start, len(b)):
                    b[i] ^= key[(i - _code_start) % klen]
                fbufs.append((f"codex-{kname}", bytes(b)))
            for kname, key in _BODY_KEYS:
                if key is None:
                    continue
                b = bytearray(data)
                klen = len(key)
                for i in range(_code_start, len(b)):
                    b[i] ^= key[(i - _code_start) % klen]
                fbufs.append((f"codex-{kname}", bytes(b)))
            for bname, fbuf in fbufs:
                for opname, opmap in (("id", IDENTITY_OPMAP), ("bg", BGMI_TO_STD)):
                    try:
                        conv = bgmi_to_std(fbuf, opmap=opmap, use_std_header=True,
                                           inst64=False, sizet=4, func_offset=34, body_key=None)
                    except Exception as e:
                        _LIA_DEBUG.append(f"lia-fastpath: {bname}/{opname} convert err {type(e).__name__}:{e}")
                        continue
                    ok = _validate_std(conv)
                    probe = _probe_std_parse(conv)
                    _LIA_DEBUG.append(f"lia-fastpath: {bname}/{opname} validate={ok} probe={probe} convlen={len(conv)}")
                    if ok:
                        digest = hashlib.md5(conv).hexdigest()
                        if digest not in seen:
                            seen.add(digest)
                            variants.append((f"lia-{bname}-{opname}", conv))
                            _LIA_DEBUG.append(f"lia-fastpath: added lia-{bname}-{opname}")
        else:
            _LIA_DEBUG.append("lia-fastpath: guard rejected")
    except Exception as e:
        _LIA_DEBUG.append(f"lia-fastpath: guard err {type(e).__name__}:{e}")

    raw_sources = []        # buffers needing the full body-key sweep
    predec_sources = []     # buffers with plain metadata + decrypted code
    seen_sources = set()

    # 1) Plain files: the real bytecode may sit behind a junk/header prefix.
    for off in _find_lua_magic_offsets(data)[:6]:
        buf = data[off:]
        digest = hashlib.md5(buf).hexdigest()
        if digest in seen_sources:
            continue
        seen_sources.add(digest)
        raw_sources.append((f"off{off}", buf))

    # 2) Encryption hides the magic entirely: XOR the whole file (header
    #    included) with each known key, then look for the magic again.
    if not raw_sources:
        for key, kname in _BODY_KEYS:
            if key is None:
                continue
            dec = _xor_bytes(data, key, start=0)
            for off in _find_lua_magic_offsets(dec)[:1]:
                buf = dec[off:]
                digest = hashlib.md5(buf).hexdigest()
                if digest in seen_sources:
                    continue
                seen_sources.add(digest)
                raw_sources.append((f"wfx-{kname}-off{off}", buf))

    # 3) Plain metadata + encrypted code region (lia.lua style). The key is
    #    embedded in the header tail — try every window of it as an XOR key,
    #    plus AES-ECB with the 16-byte tail / metadata block as the key.
    hkeys = _header_key_candidates(data)
    body_keys = [(n, k) for k, n in _BODY_KEYS if k]
    codex = _code_xor_buffers(data, body_keys) + _code_aes_buffers(data) + _code_xor_buffers(data, hkeys)
    tailx = _tail_xor_buffers(data, body_keys) + _tail_xor_buffers(data, hkeys)
    for label, buf in codex + tailx:
        digest = hashlib.md5(buf).hexdigest()
        if digest in seen_sources:
            continue
        seen_sources.add(digest)
        predec_sources.append((label, buf))

    for label, buf in raw_sources[:6]:
        _sweep_std_variants(label, buf, variants, seen)
        if len(variants) >= 12:
            break
    if len(variants) < 16:
        for label, buf in predec_sources[:48]:
            _sweep_predec_variants(label, buf, variants, seen)
            if len(variants) >= 16:
                break

    if not variants:
        variants.append(("orig", data))
    return variants

def _build_failure_diag(inp: str, variants) -> str:
    try:
        with open(inp, 'rb') as f: orig = f.read()
    except Exception as e:
        return f"diag error: {e}"
    lines = []
    lines.append(f"size={len(orig)} magic={orig[:4]!r} ver={orig[4]}.{orig[5]} flag33={orig[33] if len(orig) > 33 else 'N/A'}")
    lines.append("lua-magic-at=" + ",".join(map(str, _find_lua_magic_offsets(orig)[:10])) or "none")
    lines.append("hdr-tail=" + orig[17:33].hex() if len(orig) >= 33 else "hdr-tail=n/a")
    starts = _code_region_starts(orig)
    lines.append("code-region-starts=" + ",".join(map(str, starts)) if starts else "code-region-starts=none")
    ends = _code_region_ends(orig)
    lines.append("code-region-ends=" + ",".join(map(str, ends)) if ends else "code-region-ends=none")
    for e in ends[:4]:
        if e + 64 <= len(orig):
            lines.append(f"post-code@{e}=" + orig[e:e + 64].hex())
    lines.append("head=" + orig[:64].hex())
    if len(orig) > 256:
        lines.append("head256=" + orig[64:256].hex())
    for meta in (34, 44):
        for iw in (False, True):
            lines.append(f"probe-meta{meta}-inst64{int(iw)}: " + _probe_plain_parse(orig, iw, meta))
    for dl in _LIA_DEBUG:
        lines.append("lia-fastpath: " + dl)
    try:
        diag_dir = UNPACK_DIR / "_failed_variants"
        diag_dir.mkdir(parents=True, exist_ok=True)
        shown = variants[:6]
        for vname, data in shown:
            p = diag_dir / f"{os.path.basename(inp)}_{vname}.luac"
            p.write_bytes(data)
            hist = Counter()
            for i in range(23, min(len(data), 23 + 2048), 4):
                hist[struct.unpack_from('<I', data, i)[0] & 0x3F] += 1
            top = ','.join(f"{k}:{v}" for k, v in sorted(hist.items()))
            lines.append(f"  {vname}: saved={p.name} opcodes={top}")
        if len(variants) > len(shown):
            lines.append(f"  ... and {len(variants) - len(shown)} more validated variants (not shown)")
    except Exception as e:
        lines.append(f"diag save error: {e}")
    return "\n".join(lines)

def _write_failure_report(inp: str, variants, errors, diag: str) -> Optional[Path]:
    """Write a manifest.json report for failed decompiles into the reports/ folder.

    Includes the raw bytes (base64) of the original file and the top variants so
    the encryption can be analysed without re-uploading the file.
    """
    try:
        with open(inp, 'rb') as f:
            orig = f.read()
    except Exception:
        return None
    import base64
    report = {
        'tool': 'STARxINJECT_1_0',
        'type': 'decompile_failure_report',
        'generated_at': datetime.now().isoformat(),
        'file': {
            'name': os.path.basename(inp),
            'size': len(orig),
            'magic': orig[:4].hex(),
            'version': f"{orig[4]}.{orig[5]}" if len(orig) > 5 else 'N/A',
            'flag33': orig[33] if len(orig) > 33 else None,
            'lua_magic_offsets': _find_lua_magic_offsets(orig)[:10],
            'head_hex': orig[:128].hex(),
            'data_base64': base64.b64encode(orig).decode('ascii'),
        },
        'variants': [],
        'errors': errors,
        'diag': diag,
    }
    for vname, data in variants[:6]:
        report['variants'].append({
            'name': vname,
            'size': len(data),
            'head_hex': data[:64].hex(),
            'data_base64': base64.b64encode(data).decode('ascii'),
        })
    try:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        safe_stem = re.sub(r'[^\w\-.]', '_', os.path.splitext(os.path.basename(inp))[0]) or 'file'
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_path = REPORTS_DIR / f"{safe_stem}_report_{stamp}.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        return report_path
    except Exception:
        return None

def robust_decompile(encrypted_path: str, output_dir: str, tmp_dir: str) -> Tuple[bool, str, List[str]]:
    name = os.path.basename(encrypted_path); base = os.path.splitext(name)[0]
    out_path = os.path.join(output_dir, base + ".lua")
    if not os.path.exists(UNLUAC_JAR): return False, "unluac_patched.jar not found", []
    variants = build_std_variants(encrypted_path)
    if not variants:
        return False, "Cannot read input file", []
    errors = []
    for vname, std_data in variants:
        temp_std = os.path.join(tmp_dir, f"{base}_{vname}.std.luac")
        try:
            with open(temp_std, 'wb') as f: f.write(std_data)
        except Exception as e:
            errors.append(f"{vname}: write error {e}")
            continue
        decoders = [("unluac", [JAVA_CMD, "-jar", UNLUAC_JAR, temp_std])]
        if LUADEC_BIN:
            decoders.append(("luadec", [LUADEC_BIN, temp_std]))
        for dec_name, cmd in decoders:
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                out_text = result.stdout or result.stderr
                if not out_text and os.path.exists(temp_std + ".out"):
                    with open(temp_std + ".out", 'r', encoding='utf-8', errors='replace') as f:
                        out_text = f.read()
                if result.returncode == 0 and out_text and "Exception" not in out_text[:200]:
                    with open(out_path, 'w', encoding='utf-8') as f: f.write(out_text)
                    return True, out_path, [f"{vname}({dec_name})"]
                errors.append(f"{vname}/{dec_name}: {(result.stderr or result.stdout or 'no output').strip()[:100]}")
            except subprocess.TimeoutExpired:
                errors.append(f"{vname}/{dec_name}: timed out")
            except Exception as e:
                errors.append(f"{vname}/{dec_name}: {e}")
    diag = _build_failure_diag(encrypted_path, variants)
    report_path = _write_failure_report(encrypted_path, variants, errors, diag)
    msg = "All variants failed.\n" + diag
    if report_path:
        msg += f"\n📋 Report saved: {report_path}"
    return False, msg, []

def select_files_interactive(files: List[str], source_dir: str, action_name: str) -> List[str]:
    if not files: return []
    if len(files) == 1:
        console.print(f"Only 1 file found: {files[0]}")
        confirm = hexa_prompt("Process this file? (Y/n): ").strip().lower()
        return files if confirm != 'n' else []
    console.print(f"\nSelect files to {action_name}:")
    for idx, f in enumerate(files, 1):
        sz = os.path.getsize(os.path.join(source_dir, f))
        console.print(f"  [{idx}] {f} ({sz:,} bytes)")
    console.print("  [A] ALL FILES")
    console.print("  [0] Cancel")
    while True:
        choice = hexa_prompt("Your choice: ").strip().upper()
        if choice == 'A': return files
        if choice == '0': return []
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(files): return [files[idx-1]]
        console.print("Invalid selection!")

def action_unpack():
    files = get_real_files()
    if not files: hexa_alert("LUA_ORIGINAL folder is empty!", "error"); safe_input('\nPress Enter...'); return
    selected = select_files_interactive(files, str(REAL_DIR), "UNPACK")
    if not selected: return
    success = 0
    with tempfile.TemporaryDirectory(prefix='bgmi_dec_') as tmp_dir:
        for idx, f in enumerate(selected, 1):
            console.print(f"[{idx}/{len(selected)}] {f}")
            inp = REAL_DIR / f
            ok, result, variant = robust_decompile(str(inp), str(UNPACK_DIR), tmp_dir)
            if ok:
                vtxt = f" [dim](via {variant[0]})[/dim]" if variant else ""
                console.print(f"Decompiled: {os.path.basename(result)}{vtxt}"); success += 1
            else:
                console.print(f"Failed: {result}")
                fallback_path = UNPACK_DIR / (os.path.splitext(f)[0] + ".luac")
                ok2, _ = convert_file(str(inp), str(fallback_path))
                if ok2: console.print(f"Saved raw bytecode as {fallback_path}")
    hexa_alert(f"Unpack Complete! {success}/{len(selected)} files decompiled.", "success")
    safe_input('\nPress Enter...')

def recompile_lua_files(selected: List[str], quiet: bool = False) -> Tuple[int, List[str]]:
    success = 0; failed = []
    for idx, f in enumerate(selected, 1):
        name = os.path.splitext(f)[0]
        inp = UNPACK_DIR / f
        out = EDIT_DIR / (name + ".lua")
        console.print(f"[{idx}/{len(selected)}] {f}")
        if FORCE_COMPILE:
            console.print(f"[bold yellow]FORCE COMPILE POWER FULL TOOL[/bold yellow]")
        temp_std = str(LUA_PAK_ROOT / f"{name}_temp_std.luac")
        cmd = [LUAC_PATH, "-s", "-o", temp_std, str(inp)] if STRIP_DEBUG else [LUAC_PATH, "-o", temp_std, str(inp)]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            console.print("Compilation timed out")
            failed.append(f)
            continue
        if res.returncode == 0 and os.path.exists(temp_std):
            orig = None
            for ext in ['.luac', '.slua', '.lua']:
                p = REAL_DIR / (name + ext)
                if p.exists():
                    orig = str(p)
                    break
            if not orig:
                console.print("Original file not found in LUA_ORIGINAL")
                failed.append(f)
            else:
                ok2, msg = repack_to_pubg(temp_std, orig, str(out), pad_to_size=os.path.getsize(orig))
                if ok2:
                    console.print(f"Recompiled: {out.name} ({out.stat().st_size:,} bytes)")
                    success += 1
                else:
                    console.print(f"Recompile failed: {msg}")
                    failed.append(f)
            if os.path.exists(temp_std):
                os.remove(temp_std)
        else:
            console.print(f"Compilation failed: {res.stderr.strip() if res.stderr else 'Unknown error'}")
            failed.append(f)
    return success, failed

def action_repack_unpack():
    files = get_unpack_files()
    if not files: hexa_alert("LUA_EDIT folder is empty!", "error"); safe_input('\nPress Enter...'); return
    selected = select_files_interactive(files, str(UNPACK_DIR), "REPACK")
    if not selected: return
    if FORCE_COMPILE and SKIP_ALL_FIXES:
        console.print("[bold cyan] 🚀 FAST COMPILE MODE — Raw Build Execution[/bold cyan]")
        console.print("[bold cyan]Launching high-speed compilation...[/bold cyan]")
    success, failed = recompile_lua_files(selected)
    hexa_alert(f"Repack Complete! {success}/{len(selected)} successful.", "success")
    if failed: hexa_alert(f"Failed files: {', '.join(failed)}", "error")
    safe_input('\nPress Enter...')

# ==============================================================================
# LUA TOOL MENU
# ==============================================================================

def lua_tool_menu():
    setup_directories()
    ab = AnimatedBorder.get_instance()

    while True:
        print_main_banner()

        menu_table = Table(box=ROUNDED, show_header=False, padding=(0, 2), border_style="red")
        menu_table.add_column(justify="right", style="bold green", width=4)
        menu_table.add_column(justify="left", style=f"bold {NEON}", min_width=18)
        menu_table.add_column(justify="left", style=MUTED)

        menu_table.add_row("1.", "DECOMPILE", "LUA_ORIGINAL → LUA_EDIT")
        menu_table.add_row("2.", "RECOMPILE", "LUA_EDIT → COMPILED")
        menu_table.add_row("3.", "BACK", "return to STARxINJECT menu")

        border_color = ab.get_moving_border_style(2, 0.5)
        console.print(Panel(menu_table, title="[bold white]═══ LUA TOOL ═══[/bold white]",
                            border_style=border_color, box=HEAVY, padding=(1, 2)))
        console.print()

        choice = hexa_prompt("Enter your choice")

        if choice == '1':
            action_unpack()

        elif choice == '2':
            action_repack_unpack()

        elif choice == '3':
            return
        else:
            hexa_alert("Invalid choice", "error")

def main_menu():
    while True:
        print_inject_banner()

        pak_files = sorted(
            [f for f in BASE_DIR.iterdir() if f.is_file() and f.name.lower().endswith('.pak')],
            key=lambda x: x.name
        )
        star_dirs = sorted(
            [d for d in BASE_DIR.iterdir() if d.is_dir() and d.name.startswith('STARx')],
            key=lambda x: x.name
        )

        pak_info = f'[green]{len(pak_files)} PAK file(s)[/green]' if pak_files else '[yellow]No PAK files[/yellow]'
        ws_info = f'[cyan]{len(star_dirs)} workspace(s)[/cyan]' if star_dirs else '[dim]no workspaces[/dim]'

        console.print(f'  [white]PAK Files  : {pak_info}[/white]')
        console.print(f'  [white]Workspaces : {ws_info}[/white]')
        console.print()
        console.print(f'  [bold #00FF88][1] 💉 CUSTOM INJECT[/bold #00FF88]   [dim]inject mod files into PAK[/dim]')
        console.print(f'  [bold #00CCFF][2] 📋 LIST CONTENTS[/bold #00CCFF]   [dim]view files inside a PAK[/dim]')
        console.print(f'  [bold #FFAA00][3] 🧹 CLEAN WORKSPACES[/bold #FFAA00] [dim]remove STARx* folders[/dim]')
        console.print(f'  [bold #FF8800][4] 🔧 LUA TOOL[/bold #FF8800]       [dim]decompile / recompile Lua files[/dim]')
        console.print(f'  [bold #FF0055][0] EXIT[/bold #FF0055]')

        choice = safe_input('[bold white]Select (0-4):[/bold white] ').strip()
        flush_stdin()

        if choice == '1':
            run_inject()
        elif choice == '2':
            _list_pak_contents(pak_files)
        elif choice == '3':
            _clean_workspaces(star_dirs)
        elif choice == '4':
            lua_tool_menu()
        elif choice == '0':
            console.print()
            time.sleep(0.5)
            break
        else:
            console.print('[red]Invalid choice.[/red]')
            time.sleep(1)

if __name__ == '__main__':
    try:
        install_dependencies()
        create_folders()
        main_menu()
    except KeyboardInterrupt:
        print(f'\n{RED}Interrupted.{RESET}')
    except Exception as e:
        print(f'\n{RED}Fatal error: {e}{RESET}')
        import traceback
        traceback.print_exc()
