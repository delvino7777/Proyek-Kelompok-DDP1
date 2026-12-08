"""Halaman proses (E3): animasi simulasi yang sedang berjalan.

Simulasinya sudah selesai dihitung saat tombol "Jalankan simulasi" ditekan (hanya
sekitar 0,1 detik). Halaman ini memutar ulang prosesnya selama beberapa detik supaya
pengguna melihat apa yang dikerjakan SIGAP: garis kas contoh muncul satu per satu,
dan semuanya diambil dari hasil simulasi yang asli.

Animasinya murni CSS: setiap bagian diberi waktu mulai (animation-delay).
"""

import streamlit as st

from halaman.keadaan import data_siap
from halaman.komponen import IKON, latar, ribuan, tampil
from halaman.panel import panel_proses
from halaman.spaget import keterangan_spaget, svg_spaget
from sigap.analisis import contoh_garis_kas

DURASI = 3.4                 # lama animasi (detik)
JUMLAH_GARIS = 30
TAHAP = [                    # (teks, persen progres saat tahap dimulai)
    ("Membaca pola penjualan harian", 0),
    ("Mengacak performa, penjualan, dan harga bahan", 30),
    ("Menghitung kas {bulan} bulan per skenario", 65),
    ("Menyusun ringkasan dan kesimpulan", 95),
]


def _waktu(persen: float) -> float:
    """Detik saat progres mencapai persen tertentu. Progres cepat di awal lalu melambat."""
    return DURASI * (1 - (1 - persen / 100) ** (1 / 1.7))


def _teks_bertahap(daftar: list[tuple[float, str]]) -> str:
    """Beberapa teks di tempat yang sama, bergantian sesuai waktunya.

    daftar berisi (detik mulai tampil, teks). Teks terakhir tetap tampil.
    """
    isi = []
    for i, (mulai, teks) in enumerate(daftar):
        if i + 1 < len(daftar):
            lama = daftar[i + 1][0] - mulai
            isi.append(f'<span style="--t: {mulai:.2f}s; --lama: {lama:.2f}s">{teks}</span>')
        else:
            isi.append(f'<span class="akhir" style="--t: {mulai:.2f}s">{teks}</span>')
    return f'<span class="bertahap">{"".join(isi)}</span>'


def _daftar_tahap(n_bulan: int) -> str:
    isi = []
    for i, (teks, persen) in enumerate(TAHAP):
        selesai = TAHAP[i + 1][1] if i + 1 < len(TAHAP) else 100
        isi.append(
            f'<li class="cek" style="--mulai: {_waktu(persen):.2f}s; --akhir: {_waktu(selesai):.2f}s">'
            f'<span class="cek-ikon">{IKON["centang"]}</span>{teks.format(bulan=n_bulan)}</li>'
        )
    return f'<ol class="cek-daftar" aria-label="Tahap simulasi">{"".join(isi)}</ol>'


def tampilkan() -> None:
    sim = st.session_state["hasil"]
    asumsi = sim["asumsi"]
    n, bulan = asumsi.n_skenario, asumsi.n_bulan
    kas_contoh, balik = contoh_garis_kas(sim["hasil"], jumlah=JUMLAH_GARIS)
    data = data_siap()
    modal_awal = data.modal_awal
    n_hari = data.penjualan_harian["tanggal"].nunique()
    n_bulan_harga = min(12, data.harga_bahan["tanggal"].nunique())

    # Angka skenario dan persen naik bertahap 20 kali, mengikuti laju progres.
    tahap_angka = [(_waktu(k * 5), f"{ribuan(n * k / 20)}") for k in range(21)]
    tahap_persen = [(_waktu(k * 5), f"{k * 5}% selesai") for k in range(21)]
    # Garis contoh muncul satu per satu antara 5% dan 90% waktu animasi.
    mulai, jarak = DURASI * 0.05, DURASI * 0.85 / len(kas_contoh)
    tahap_hitung = [(0.0, "Menyiapkan skenario")] + [
        (mulai + i * jarak, f"{int(balik[: i + 1].sum())} dari {i + 1} contoh sudah balik modal")
        for i in range(len(kas_contoh))
    ]

    latar()
    panel_proses(n)
    with st.container(key="isi_utama"):
        tampil(
            f'<section class="kartu proses-b" style="--durasi: {DURASI}s" aria-live="polite">'
            '<div class="atas"><div class="kiri">'
            + '<span class="eyebrow">'
            + _teks_bertahap([(0, "Simulasi berjalan"), (DURASI, "Simulasi selesai")])
            + '</span><h1 class="judul" style="--ukuran-judul: 28px">'
            + _teks_bertahap([
                (0, f"Menghitung {ribuan(n)} kemungkinan untuk {bulan} bulan ke depan"),
                (DURASI, f"Selesai menghitung {ribuan(n)} kemungkinan untuk {bulan} bulan ke depan"),
            ])
            + '</h1><div><div class="angka-proses">' + _teks_bertahap(tahap_angka) + "</div>"
            + '<span class="sub">skenario selesai</span></div>'
            + '<div class="progres"><i></i></div><div class="proses-info">'
            + _teks_bertahap(tahap_persen)
            + _teks_bertahap([(0, "perkiraan kurang dari 5 detik"), (DURASI, "Hasil siap dilihat")])
            + "</div></div>"
            + _daftar_tahap(bulan)
            + '</div><div class="bawah"><div class="spaget-kepala"><div>'
            + "<h2>Perjalanan kas setiap skenario</h2>"
            + f"<p>Contoh {len(kas_contoh)} dari {ribuan(n)} skenario yang dihitung.</p></div>"
            + '<span class="spaget-hitung">' + _teks_bertahap(tahap_hitung) + "</span></div>"
            + svg_spaget(kas_contoh, balik, modal_awal, mulai=mulai, jarak=jarak)
            + keterangan_spaget(modal_awal, bulan)
            + "</div></section>"
        )
        bawah, atas = round(asumsi.faktor_min * 100), round(asumsi.faktor_max * 100)
        fakta = [
            ("Performa cabang", f"{bawah}–{atas}%", "diacak per skenario"),
            ("Penjualan harian", f"{n_hari} hari", "dipilih acak 30 hari per bulan"),
            ("Harga bahan", f"{n_bulan_harga} bulan", "satu bulan historis per bulan simulasi"),
            ("Hasil bisa diulang", "Ya", "angka sama setiap kali dijalankan"),
        ]
        tampil(
            '<ul class="fakta">'
            + "".join(f"<li><span>{a}</span><strong>{b}</strong><small>{c}</small></li>" for a, b, c in fakta)
            + "</ul>"
        )
