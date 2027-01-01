"""Modul minta_perbaikan: memungkinkan agen Hermes membuka komunikasi ke Antigravity (AGY) dan/atau Claude
saat mengalami kesulitan, error berulang, atau membutuhkan perbaikan kode/sistem.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

if __package__:
    from . import antigravity_grup, claude_grup, inti, perbaikan
else:
    import antigravity_grup
    import claude_grup
    import inti
    import perbaikan

BATAS_PER_JAM = 10


def _bersih(teks: str) -> str:
    t = str(teks or "").strip()
    for pola, ganti in perbaikan.RAHASIA:
        t = pola.sub(ganti, t)
    return t


def _kirim_satu(target: str, judul: str, isi_pesan: str) -> dict:
    mod, tabel = (antigravity_grup, "obrolan_antigravity") if target == "antigravity" else (claude_grup, "obrolan_claude")
    mod.siapkan()
    with inti.buka() as db:
        jml = db.execute(f"SELECT COUNT(*) FROM {tabel} WHERE oleh_id='hermes' AND waktu>?", (time.time() - 3600,)).fetchone()[0]
    if jml >= BATAS_PER_JAM:
        return {"tujuan": target, "terkirim": False, "alasan": f"batas {BATAS_PER_JAM} permintaan per jam tercapai"}
    grup, topik = mod.tempat()
    res = mod.tg("sendMessage", chat_id=grup, message_thread_id=topik, text=isi_pesan[:3500], link_preview_options={"is_disabled": True})
    msg_id = int(res["message_id"])
    sekarang = time.time()
    with inti.ubah() as db:
        cur = db.execute(
            f"INSERT OR IGNORE INTO {tabel}(pesan_id,oleh_id,oleh,teks,kutipan,waktu,diubah) VALUES(?,?,?,?,?,?,?)",
            (msg_id, "hermes", "Hermes", f"[Permintaan Perbaikan dari Hermes] {judul}", "", sekarang, sekarang),
        )
        nomor = cur.lastrowid
    return {"tujuan": target, "terkirim": True, "nomor": nomor, "message_id": msg_id, "sesi_aktif": mod.sesi_hidup()}


def ajukan(a: dict) -> dict:
    masalah = _bersih(a.get("masalah") or "")
    konteks = _bersih(a.get("konteks") or "")
    tujuan = str(a.get("tujuan") or "antigravity").strip().lower()
    if not masalah:
        raise inti.Salah("Jelaskan masalah atau perbaikan yang dibutuhkan di kolom 'masalah'.")
    if tujuan not in ("antigravity", "claude", "keduanya"):
        raise inti.Salah("Pilihan tujuan: antigravity, claude, atau keduanya.")
    target_list = ["antigravity", "claude"] if tujuan == "keduanya" else [tujuan]
    teks_tg = f"🛠️ *Permintaan Perbaikan dari Hermes*\n\n*Masalah:* {masalah[:1200]}"
    if konteks:
        teks_tg += f"\n\n*Konteks:* {konteks[:1800]}"
    judul_antre = masalah[:1200] + (f"\nKonteks: {konteks[:1800]}" if konteks else "")
    hasil = []
    for t in target_list:
        try:
            hasil.append(_kirim_satu(t, judul_antre, teks_tg))
        except Exception as e:
            hasil.append({"tujuan": t, "terkirim": False, "alasan": str(e)})
    return {"hasil": hasil}


SKEMA = {
    "type": "object",
    "required": ["masalah"],
    "properties": {
        "masalah": {"type": "string", "description": "Ringkasan kesulitan, error, atau perbaikan yang dibutuhkan Hermes."},
        "konteks": {"type": "string", "description": "Detail tambahan: alat yang gagal, pesan error, atau langkah yang sudah dicoba."},
        "tujuan": {"type": "string", "enum": ["antigravity", "claude", "keduanya"], "description": "Tujuan eskalasi perbaikan. Default: antigravity."},
    },
}
