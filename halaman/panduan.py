"""Halaman panduan (E1e): penjelasan cara kerja sebelum pengguna mulai.

Contoh garis kas di halaman ini diambil dari simulasi kecil memakai data contoh,
supaya gambarnya tetap berasal dari hitungan asli.
"""

import streamlit as st

from halaman import cara
from halaman.keadaan import FOLDER_CONTOH, pakai_contoh, pindah
from halaman.komponen import LOGO, latar, tampil
from sigap.data_loader import muat_data_contoh
from sigap.model import AsumsiSimulasi, HasilSimulasi
from sigap.simulasi import jalankan_simulasi

N_SKENARIO_PANDUAN = 10_000
N_BULAN_PANDUAN = 24


@st.cache_data(show_spinner=False)
def _contoh_simulasi() -> tuple[HasilSimulasi, float]:
    data = muat_data_contoh(str(FOLDER_CONTOH))
    hasil = jalankan_simulasi(data, AsumsiSimulasi(n_skenario=N_SKENARIO_PANDUAN, n_bulan=N_BULAN_PANDUAN))
    return hasil, data.modal_awal


def tampilkan() -> None:
    latar()
    tampil(
        f'<header class="bilah-e1"><span class="logo-sigap">{LOGO}</span>'
        '<span class="meta">Panduan singkat sebelum mulai</span></header>'
    )
    with st.container(key="isi_panduan"):
        st.button("Kembali", key="kembali_panduan", icon=":material/arrow_back:", on_click=pindah, args=("pembuka",))
        tampil(
            '<div class="starter-kepala"><h1 class="judul">Dari lima file CSV menjadi satu kesimpulan.</h1>'
            '<p class="sub">SIGAP mencoba ribuan kemungkinan masa depan cabang berdasarkan pola data outlet '
            "yang sudah berjalan, lalu meringkasnya menjadi satu kesimpulan. Cara ini disebut simulasi Monte Carlo.</p></div>"
        )
        hasil, modal_awal = _contoh_simulasi()
        cara.tampilkan_isi(hasil, modal_awal, N_BULAN_PANDUAN, N_SKENARIO_PANDUAN)

        with st.container(key="panduan_ajak"):
            tampil(
                "<h2>Siap mencoba?</h2><p>Unggah lima file CSV dari outlet, atau coba dulu dengan data contoh "
                "sebuah warung ayam geprek.</p>",
                "ajak",
            )
            with st.container(horizontal=True):
                st.button("Pakai data contoh", key="putih_contoh", icon=":material/stacks:", on_click=pakai_contoh)
                st.button("Mulai sekarang", key="garis_mulai", icon=":material/arrow_forward:",
                          icon_position="right", on_click=pindah, args=("unggah",))
        tampil('<footer class="kaki kaki-tengah"><span>SIGAP adalah alat bantu keputusan, bukan ramalan pasti.</span></footer>')
