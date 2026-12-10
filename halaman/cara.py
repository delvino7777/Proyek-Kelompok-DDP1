"""Penjelasan cara kerja SIGAP (E8). Dipakai di tab "Cara kerja" dan di halaman panduan."""

import streamlit as st

from halaman.komponen import IKON, ribuan, tampil
from halaman.spaget import keterangan_spaget, svg_spaget
from sigap.analisis import AMBANG_LAYAK, AMBANG_PIKIR_ULANG, contoh_garis_kas


def _alur(n_bulan: int, n_skenario: int) -> str:
    langkah = [
        ("Baca data", "Lima CSV diperiksa dan disusun menjadi data usaha."),
        ("Laba per porsi", "Harga jual dikurangi biaya bahan dari resep dan biaya lain."),
        ("Acak 3 hal", "Performa cabang, 30 hari penjualan, dan harga bahan per bulan."),
        (f"Kas {n_bulan} bulan", "Minus modal awal, lalu ditambah laba bersih setiap bulan."),
        ("Ringkas", f"Peluang, median, persentil, dan kesimpulan dari {ribuan(n_skenario)} skenario."),
    ]
    isi = "".join(
        f'<li><span class="no">{n}</span><strong>{judul}</strong><p>{teks}</p></li>'
        for n, (judul, teks) in enumerate(langkah, start=1)
    )
    return f'<ol class="alur-lima" aria-label="Lima tahap cara kerja SIGAP">{isi}</ol>'


def _rumus_dan_ambang() -> tuple[str, str]:
    rumus = [
        ("Biaya bahan per porsi", "Σ gram ÷ 1.000 × harga per kg"),
        ("Laba per porsi", "harga jual − biaya bahan − biaya lain"),
        ("Laba bulan", "Σ porsi × laba per porsi − biaya bulanan"),
        ("Kas bulan ke-n", "−modal awal + Σ laba sampai bulan ke-n"),
    ]
    baris_rumus = "".join(f'<tr style="--i: {i}"><td>{a}</td><td class="kanan">{b}</td></tr>'
                          for i, (a, b) in enumerate(rumus, start=1))
    layak, pikir = round(AMBANG_LAYAK * 100), round(AMBANG_PIKIR_ULANG * 100)
    ambang = [
        ("sukses", "Layak", f"peluang {layak}% atau lebih"),
        ("waspada", "Pikir ulang", f"{pikir}% sampai di bawah {layak}%"),
        ("bahaya", "Belum layak", f"di bawah {pikir}%"),
    ]
    baris_ambang = "".join(
        f'<tr style="--i: {i}"><td><span class="lencana {kelas}">{nama}</span></td><td class="kanan">{teks}</td></tr>'
        for i, (kelas, nama, teks) in enumerate(ambang, start=1)
    )
    kartu_rumus = (
        '<section class="kartu tinggi-penuh"><h2 class="judul-kecil">Rumus inti per bulan</h2>'
        f'<div class="tabel-bungkus"><table class="tabel rumus"><tbody>{baris_rumus}</tbody></table></div></section>'
    )
    kartu_ambang = (
        '<section class="kartu tinggi-penuh"><h2 class="judul-kecil">Ambang kesimpulan</h2>'
        f'<div class="tabel-bungkus"><table class="tabel"><tbody>{baris_ambang}</tbody></table></div>'
        '<p class="catatan-grafik">Median dipakai, bukan rata-rata, karena tidak mudah tertarik oleh '
        "segelintir skenario yang sangat baik atau sangat buruk.</p></section>"
    )
    return kartu_rumus, kartu_ambang


def tampilkan_isi(hasil, modal_awal: float, n_bulan: int, n_skenario: int) -> None:
    """Isi penjelasan: alur lima tahap, contoh garis kas, rumus, ambang, dan batasan."""
    kas_contoh, balik = contoh_garis_kas(hasil, jumlah=30)
    tampil(
        '<section class="kartu kartu-cara">'
        + _alur(n_bulan, n_skenario)
        + '<div class="cara-spaget">'
        + svg_spaget(kas_contoh, balik, modal_awal, mulai=0.3, jarak=0.06)
        + keterangan_spaget(modal_awal, n_bulan)
        + "</div></section>"
    )
    kartu_rumus, kartu_ambang = _rumus_dan_ambang()
    kiri, kanan = st.columns([1.15, 1], gap="medium")
    with kiri:
        tampil(kartu_rumus)
    with kanan:
        tampil(kartu_ambang)
    tampil(
        f'<div class="pesan"><span class="pesan-ikon">{IKON["info"]}</span><div><strong>Batasan model</strong>'
        '<ul class="daftar-titik"><li>Hasil sangat bergantung pada asumsi performa cabang baru, input yang paling tidak pasti.</li>'
        "<li>Belum memperhitungkan pesaing, perbedaan lokasi, musim, inflasi biaya tetap, dan pajak.</li>"
        "<li>SIGAP adalah alat bantu keputusan, bukan ramalan pasti.</li></ul></div></div>"
    )


def tampilkan_tab(data, sim: dict) -> None:
    """Tab "Cara kerja" di halaman hasil, memakai hasil simulasi yang sedang tampil."""
    tampil(
        '<span class="eyebrow">Cara kerja</span><h1 class="judul">Dari lima file CSV menjadi satu kesimpulan</h1>'
        '<p class="sub">SIGAP memakai simulasi Monte Carlo. Hal yang tidak pasti diacak berulang kali '
        "berdasarkan pola data asli, lalu hasilnya diringkas.</p>",
        "kepala-tab",
    )
    asumsi = sim["asumsi"]
    tampilkan_isi(sim["hasil"], data.modal_awal, asumsi.n_bulan, asumsi.n_skenario)
