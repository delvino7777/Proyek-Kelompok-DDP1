"""Aplikasi Streamlit SIGAP (Simulasi Gerai dan Analisis Peluang).

File ini hanya memilih halaman mana yang ditampilkan. Tampilan tiap halaman ada di
folder halaman/, dan semua hitungan ada di folder sigap/.
Jalankan dengan:  streamlit run app.py

Urutan halaman:
    pembuka -> unggah -> data -> proses -> hasil
    panduan (penjelasan cara kerja) bisa dibuka dari pembuka.
    galat (laporan pemeriksaan) tampil jika ada file yang belum sesuai format.
"""

import streamlit as st

from halaman import data, galat, hasil, keadaan, panduan, pembuka, proses, unggah
from halaman.komponen import gulung_ke_atas, pasang_gaya

st.set_page_config(
    page_title="SIGAP · Simulasi kelayakan cabang",
    page_icon="assets/ikon.svg",
    layout="wide",
    initial_sidebar_state="collapsed",
)
pasang_gaya()
keadaan.siapkan()

# Halaman data, proses, dan hasil butuh data. Kalau belum ada, kembali ke unggah.
halaman_aktif = st.session_state["halaman"]
if halaman_aktif in ("data", "proses", "hasil") and keadaan.data_siap() is None:
    halaman_aktif = "galat" if keadaan.file_bermasalah() else "unggah"
if halaman_aktif in ("proses", "hasil") and st.session_state["hasil"] is None:
    halaman_aktif = "data"
st.session_state["halaman"] = halaman_aktif

DAFTAR_HALAMAN = {
    "pembuka": pembuka.tampilkan,
    "panduan": panduan.tampilkan,
    "unggah": unggah.tampilkan,
    "galat": galat.tampilkan,
    "data": data.tampilkan,
    "proses": proses.tampilkan,
    "hasil": hasil.tampilkan,
}
DAFTAR_HALAMAN[halaman_aktif]()

# Setelah pindah halaman, posisi gulir dikembalikan ke atas.
if st.session_state["gulung"]:
    halus = st.session_state["gulung"] == "halus"
    st.session_state["gulung"] = False
    gulung_ke_atas(halus)
