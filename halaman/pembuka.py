"""Halaman pembuka (E1a): satu kartu kaca dengan ajakan untuk mulai."""

import streamlit as st

from halaman.keadaan import pindah
from halaman.komponen import LOGO, latar, tampil

TIGA_LANGKAH = [
    (
        "Masukkan data outlet",
        "Lima file CSV dari outlet yang sudah berjalan: penjualan harian, menu, resep, harga bahan, "
        "dan biaya cabang. Belum punya datanya? Pakai data contoh.",
    ),
    (
        "Atur asumsi cabang baru",
        "Perkirakan penjualan cabang dibanding outlet lama, misalnya 50 sampai 90 persen, "
        "lalu pilih jangka waktu.",
    ),
    (
        "Baca kesimpulan",
        "SIGAP menghitung ribuan kemungkinan, lalu menyimpulkan layak, pikir ulang, atau belum layak.",
    ),
]


def _mulai() -> None:
    pindah("unggah")


@st.dialog("Cara kerja SIGAP", width="medium")
def _lembar_cara_kerja() -> None:
    """Lembar singkat yang muncul di atas halaman pembuka."""
    langkah = "".join(
        f'<li class="langkah"><span class="langkah-no">{nomor}</span>'
        f"<div><h3>{judul}</h3><p>{isi}</p></div></li>"
        for nomor, (judul, isi) in enumerate(TIGA_LANGKAH, start=1)
    )
    tampil(f'<p class="sub">Tiga langkah, sekitar lima menit.</p><ol class="cara-langkah">{langkah}</ol>')
    kiri, kanan = st.columns(2)
    with kiri:
        if st.button("Mulai sekarang", key="biru_lembar_mulai", icon=":material/arrow_forward:",
                     icon_position="right", width="stretch"):
            _mulai()
            st.rerun()
    with kanan:
        if st.button("Baca penjelasan lengkap", key="kaca_lembar_panduan", width="stretch"):
            pindah("panduan")
            st.rerun()


def tampilkan() -> None:
    latar(foto=True)
    tampil(f'<header class="bilah-e1"><span class="logo-sigap">{LOGO}</span></header>')

    with st.container(key="kartu_pembuka"):
        tampil(
            '<h1 class="judul">Ukur kelayakan cabang baru sebelum mengambil keputusan.</h1>'
            '<p class="sub">SIGAP membantu UMKM kuliner menyimulasikan kinerja cabang baru '
            "berdasarkan data dari outlet yang sudah berjalan.</p>",
            "pembuka-teks",
        )
        with st.container(key="aksi_pembuka", horizontal=True, horizontal_alignment="center"):
            st.button("Mulai sekarang", key="biru_mulai", icon=":material/arrow_forward:",
                      icon_position="right", on_click=_mulai)
            if st.button("Lihat cara kerja SIGAP", key="kaca_cara", icon=":material/play_circle:"):
                _lembar_cara_kerja()
        tampil(
            '<p class="pembuka-catatan">Belum punya data? Data contoh sebuah warung ayam geprek '
            "tersedia di langkah berikutnya.</p>"
        )
    tampil('<p class="pembuka-kaki">SIGAP adalah alat bantu keputusan, bukan ramalan pasti.</p>')
