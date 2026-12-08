"""Halaman laporan pemeriksaan (E5): tampil jika ada file yang belum sesuai format."""

import io
import re

import pandas as pd
import streamlit as st

from halaman.keadaan import NAMA_BERKAS, pakai_contoh, periksa_unggahan, pindah
from halaman.komponen import esc, latar, tampil
from halaman.panel import panel_galat

# Kolom wajib dan aturan yang diperiksa sigap/data_loader.py untuk tiap file (hanya untuk tampilan).
ATURAN = {
    "penjualan_harian.csv": (["tanggal", "menu", "porsi"], "kolom lengkap, minimal 14 hari, tidak ada baris ganda"),
    "menu.csv": (["menu", "harga_jual", "biaya_lain_per_porsi"], "kolom lengkap, harga jual lebih dari 0, nama menu tidak ganda"),
    "resep.csv": (["menu", "bahan", "gram_per_porsi"], "semua bahan ada di riwayat harga, gram lebih dari 0"),
    "harga_bahan.csv": (["tanggal", "bahan", "harga_per_kg"], "harga per kg lebih dari 0, 12 bulan terakhir lengkap"),
    "biaya_cabang.csv": (["komponen", "jenis", "nilai"], "jenis hanya modal_awal atau bulanan, nilai tidak negatif"),
}


def _sorot_kolom(pesan: str) -> str:
    """Tulis nama kolom di dalam pesan sebagai kode: 'harga_jual' menjadi <span class="kode">harga_jual</span>."""
    return re.sub(r"'([^']+)'", r'<span class="kode">\1</span>', esc(pesan).replace("&#x27;", "'"))


def _tabel_laporan(laporan: dict[str, str | None]) -> str:
    baris = []
    for nomor, nama in enumerate(NAMA_BERKAS, start=1):
        if nama not in laporan:
            isi, status, kelas = "belum diunggah", '<span class="lencana info">Belum ada</span>', ""
        elif laporan[nama] is None:
            isi, status, kelas = ATURAN[nama][1], '<span class="lencana sukses">Lolos</span>', ""
        else:
            isi, status, kelas = _sorot_kolom(laporan[nama]), '<span class="lencana bahaya">Perlu diperbaiki</span>', "galat"
        nama_tampil = f"<strong>{nama}</strong>" if kelas else nama
        baris.append(f'<tr class="{kelas}" style="--i: {nomor}"><td>{nama_tampil}</td><td>{isi}</td><td>{status}</td></tr>')
    return (
        '<section class="kartu"><div class="kartu-kepala"><div><h2>Laporan pemeriksaan</h2>'
        "<p>Semua aturan yang diperiksa sebelum simulasi dijalankan.</p></div></div>"
        '<div class="tabel-bungkus"><table class="tabel"><thead><tr><th scope="col">File</th>'
        '<th scope="col">Pemeriksaan</th><th scope="col">Status</th></tr></thead>'
        f'<tbody>{"".join(baris)}</tbody></table></div></section>'
    )


def _pratinjau(nama: str, isi: bytes, pesan: str) -> str:
    """Lima baris pertama file bermasalah. Kolom yang tidak dikenal atau disebut di pesan ditandai."""
    try:
        df = pd.read_csv(io.BytesIO(isi), encoding="utf-8-sig", nrows=5, dtype=str)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError):
        return (
            f'<section class="kartu tinggi-penuh"><div class="kartu-kepala"><div><h2>Isi {nama}</h2>'
            "<p>File ini tidak bisa dibaca sebagai tabel CSV.</p></div></div></section>"
        )
    df.columns = df.columns.str.strip()
    wajib = ATURAN[nama][0]
    disebut = set(re.findall(r"'([^']+)'", pesan))
    ditandai = [k for k in df.columns if k not in wajib or k in disebut]

    def sel(kolom: str, teks: str, tag: str = "td") -> str:
        kelas = ' class="tandai"' if kolom in ditandai else ""
        return f"<{tag}{kelas}>{esc(teks)}</{tag}>"

    kepala = "".join(sel(k, k, "th") for k in df.columns)
    baris = "".join(
        f'<tr style="--i: {i}">{"".join(sel(k, "" if pd.isna(v) else v) for k, v in zip(df.columns, row))}</tr>'
        for i, row in enumerate(df.itertuples(index=False), start=1)
    )
    keterangan = "Kolom yang ditandai belum sesuai." if ditandai else "Lima baris pertama file ini."
    return (
        f'<section class="kartu tinggi-penuh"><div class="kartu-kepala"><div><h2>Isi {nama}</h2><p>{keterangan}</p></div></div>'
        f'<div class="tabel-bungkus"><table class="tabel pratinjau"><thead><tr>{kepala}</tr></thead>'
        f"<tbody>{baris}</tbody></table></div></section>"
    )


def _cara_memperbaiki(nama: str, pesan: str) -> str:
    kolom = ", ".join(f'<span class="kode">{k}</span>' for k in ATURAN[nama][0])
    langkah = [
        (f"Buka {nama}", "Di Excel atau Google Sheets."),
        ("Perbaiki sesuai pesan", f"{_sorot_kolom(pesan)} Kolom yang dibutuhkan: {kolom}."),
        ("Simpan sebagai CSV", "Lalu unggah ulang lewat tombol di bawah."),
    ]
    isi = "".join(
        f'<li class="langkah"><span class="langkah-no">{n}</span><div><h3>{judul}</h3><p>{teks}</p></div></li>'
        for n, (judul, teks) in enumerate(langkah, start=1)
    )
    return f'<h2 class="judul-kecil">Cara memperbaiki</h2><ol class="cara-langkah">{isi}</ol>'


def tampilkan() -> None:
    laporan = periksa_unggahan()
    bermasalah = [nama for nama, pesan in laporan.items() if pesan]
    if not bermasalah:                       # tidak ada yang perlu dilaporkan
        pindah("unggah")
        st.rerun()

    latar()
    panel_galat(bermasalah, laporan)
    pertama = bermasalah[0]
    with st.container(key="isi_utama"):
        tampil(_tabel_laporan(laporan))
        kiri, kanan = st.columns(2, gap="medium")
        with kiri:
            tampil(_pratinjau(pertama, st.session_state["berkas"][pertama], laporan[pertama]))
        with kanan:
            with st.container(key="kartu_cara_perbaiki"):
                tampil(_cara_memperbaiki(pertama, laporan[pertama]))
                with st.container(horizontal=True):
                    st.button(f"Unggah ulang {pertama}", key="biru_unggah_ulang", on_click=pindah, args=("unggah",))
                    st.button("Pakai data contoh", key="kaca_contoh", on_click=pakai_contoh)
        tampil(
            '<p class="kaki"><span>Pemeriksaan berjalan otomatis setiap kali file diunggah.</span>'
            "<span>SIGAP adalah alat bantu keputusan, bukan ramalan pasti.</span></p>"
        )
