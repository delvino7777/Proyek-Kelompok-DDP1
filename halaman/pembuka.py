"""Halaman pembuka (E1a): satu kartu kaca dengan ajakan untuk mulai."""

import streamlit as st

from halaman.keadaan import pindah
from halaman.komponen import FOLDER_LOGO_UMKM, LOGO, esc, latar, tampil

# UMKM kuliner yang mengisi survei riset SIGAP dan mengizinkan nama serta logonya ditampilkan.
# (nama usaha, file di static/logo-umkm/). Bagian logo yang memuat nomor HP atau akun
# media sosial sudah dipotong atau ditutup, supaya kontak pemilik tidak ikut tampil.
UMKM_MITRA = [
    ("Amoria Bakery", "amoria-bakery.png"),
    ("Ayam Betutu Ibu Nia", "ayam-betutu-ibu-nia.png"),
    ("Baka Coffe dan Baka Restaurant", "baka.png"),
    ("Dapo Maklong", "dapo-maklong.png"),
    ("HUMI", "humi.png"),
    ("Ichzka's Project", "ichzka-s-project.png"),
    ("iQAaL Food", "iqaal-food.png"),
    ("Keripik Singkong Maharani", "keripik-singkong-maharani.png"),
    ("mood dessert", "mood-dessert.png"),
    ("Roti Nostalgia", "roti-nostalgia.png"),
    ("Rulita Kitchen", "rulita-kitchen.png"),
    ("ThingKue", "thingkue.png"),
    ("Triyaza's Home", "triyaza-s-home.png"),
    ("Zakia Crispy Chips", "zakia-crispy-chips.png"),
]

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


def _strip_mitra() -> None:
    """Pita logo UMKM peserta riset yang bergerak pelan di bawah halaman pembuka.

    Daftar logo ditulis dua kali berturut-turut. Animasi CSS menggeser pita sejauh
    setengah panjangnya lalu mengulang, jadi gerakannya terlihat tidak pernah putus.
    Salinan kedua diberi aria-hidden supaya pembaca layar tidak membacanya dua kali.
    """
    ada = [(nama, berkas) for nama, berkas in UMKM_MITRA if (FOLDER_LOGO_UMKM / berkas).exists()]
    if not ada:
        return
    ubin = "".join(
        f'<li class="logo-ubin"><img src="app/static/logo-umkm/{esc(berkas)}" alt="{esc(nama)}" '
        f'title="{esc(nama)}" loading="lazy"></li>'
        for nama, berkas in ada
    )
    tampil(
        '<section class="mitra" aria-label="UMKM yang berpartisipasi dalam riset SIGAP">'
        '<p class="mitra-judul"><i></i>UMKM yang berpartisipasi dalam riset SIGAP</p>'
        '<div class="mitra-pita"><div class="mitra-jalur">'
        f'<ul class="mitra-grup">{ubin}</ul>'
        f'<ul class="mitra-grup" aria-hidden="true">{ubin}</ul>'
        "</div></div></section>"
    )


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
    _strip_mitra()
