"""Panel biru di bagian atas halaman data, proses, dan hasil.

Isinya: logo, tiga langkah, tombol "Ganti data", lalu tiga pengaturan asumsi
(performa cabang, jumlah skenario, jangka waktu) dan tombol untuk menjalankan.

Saat halaman digulir ke bawah, panel ini hilang dari layar. Penggantinya adalah
bilah ringkas yang menempel di atas: asumsi yang dipakai dan tombol aksi utama.
"""

import streamlit as st

from halaman.keadaan import (
    BULAN_AWAL,
    PERFORMA_AWAL,
    PILIHAN_BULAN,
    PILIHAN_SKENARIO,
    SKENARIO_AWAL,
    batalkan,
    hasil_basi,
    jalankan,
    ke_atas,
    pindah,
)
from halaman.komponen import IKON, LOGO, esc, ribuan, tampil

# Isi lingkaran langkah: "selesai" (centang), "aktif" (emas), "perlu" (tanda seru), atau biasa
KEADAAN_LANGKAH = {
    "galat": ["perlu", "", ""],
    "data": ["selesai", "aktif", ""],
    "proses": ["selesai", "selesai", "aktif"],
    "hasil": ["selesai", "selesai", "aktif"],
}
NAMA_LANGKAH = ["Masukkan data", "Atur asumsi", "Baca kesimpulan"]


def _langkah(mode: str) -> str:
    isi = []
    for nomor, (nama, keadaan) in enumerate(zip(NAMA_LANGKAH, KEADAAN_LANGKAH[mode]), start=1):
        tanda = {"selesai": IKON["centang"], "perlu": "!"}.get(keadaan, str(nomor))
        isi.append(f'<li class="{keadaan}"><span>{tanda}</span>{nama}</li>')
    return f'<ol class="pa-langkah" aria-label="Langkah memakai SIGAP">{"".join(isi)}</ol>'


def _bilah(mode: str) -> None:
    """Baris paling atas: logo, langkah, dan tombol Ganti data."""
    with st.container(key="pa_bar"):
        kiri, tengah, kanan = st.columns([1, 3, 1], vertical_alignment="center")
        with kiri:
            tampil(f'<span class="logo-sigap">{LOGO}</span>', "pa-logo")
        with tengah:
            tampil(_langkah(mode))
        with kanan:
            st.button("Ganti data", key="garis_ganti", on_click=pindah, args=("unggah",))


def _alat(terkunci: bool) -> None:
    """Tiga pengaturan asumsi. persist_state="session": nilainya tetap diingat
    walaupun panel sedang tidak tampil (misalnya saat membuka halaman unggah)."""
    bawah, atas = st.session_state.get("performa", PERFORMA_AWAL)
    tampil(
        f'<div class="bidang-kepala"><span>Performa cabang baru</span><b>{bawah}–{atas}%</b></div>'
    )
    st.slider(
        "Performa cabang baru",
        min_value=10,
        max_value=150,
        value=PERFORMA_AWAL,
        step=5,
        format="%d%%",
        key="performa",
        disabled=terkunci,
        persist_state="session",
        help="Cabang baru diasumsikan menjual sekian persen dari outlet lama. "
             "Ini asumsi paling tidak pasti, jadi dipakai sebagai rentang.",
    )
    tampil(
        '<div class="geser-ujung"><span>10%</span>'
        "<span>Persentase penjualan dibanding outlet lama</span><span>150%</span></div>"
    )


def _pilihan_skenario(terkunci: bool) -> None:
    st.segmented_control(
        "Jumlah skenario",
        PILIHAN_SKENARIO,
        default=SKENARIO_AWAL,
        required=True,
        format_func=ribuan,
        key="n_skenario",
        disabled=terkunci,
        persist_state="session",
        width="stretch",
    )


def _pilihan_bulan(terkunci: bool) -> None:
    st.segmented_control(
        "Jangka waktu",
        PILIHAN_BULAN,
        default=BULAN_AWAL,
        required=True,
        format_func=lambda bulan: f"{bulan} bln",
        key="n_bulan",
        disabled=terkunci,
        persist_state="session",
        width="stretch",
    )


def _baris_alat(terkunci: bool, isi_aksi=None) -> None:
    """Baris pengaturan. isi_aksi (jika ada) mengisi kolom keempat, misalnya tombol."""
    with st.container(key="pa_alat"):
        lebar = [1.35, 1, 1, 0.85] if isi_aksi else [1.35, 1, 1]
        kolom = st.columns(lebar, vertical_alignment="center")
        with kolom[0]:
            _alat(terkunci)
        with kolom[1]:
            _pilihan_skenario(terkunci)
        with kolom[2]:
            _pilihan_bulan(terkunci)
        if isi_aksi:
            with kolom[3]:
                isi_aksi()


# ---------------------------------------------------------------------------
# Bilah ringkas: muncul setelah halaman digulir sekitar 300px (lihat gaya.css)
# ---------------------------------------------------------------------------

def _chip_asumsi() -> str:
    bawah, atas = st.session_state.get("performa", PERFORMA_AWAL)
    n_skenario = st.session_state.get("n_skenario", SKENARIO_AWAL)
    n_bulan = st.session_state.get("n_bulan", BULAN_AWAL)
    chip = [f"Performa {bawah}–{atas}%", f"{ribuan(n_skenario)} skenario", f"{n_bulan} bulan"]
    isi = "".join(f"<li>{teks}</li>" for teks in chip)
    return f'<ul class="ringkas-asumsi" aria-label="Asumsi yang dipakai">{isi}</ul>'


def _bilah_ringkas(isi_kanan, bisa_ubah: bool = True) -> None:
    """Bilah biru kecil yang menempel di atas layar.

    isi_kanan: fungsi yang menggambar status dan tombol aksi di sisi kanan.
    bisa_ubah: tampilkan tombol "Ubah asumsi" (tidak ada saat simulasi berjalan).
    """
    with st.container(key="bilah_ringkas", horizontal=True, vertical_alignment="center", gap=None):
        tampil(f'<span class="logo-sigap">{LOGO}</span>{_chip_asumsi()}', "ringkas-kiri")
        if bisa_ubah:
            st.button("Ubah asumsi", key="ringkas_ubah", on_click=ke_atas)
        with st.container(key="ringkas_kanan", horizontal=True, vertical_alignment="center", gap=None):
            isi_kanan()


# ---------------------------------------------------------------------------
# Panel untuk tiap halaman
# ---------------------------------------------------------------------------

def panel_data() -> None:
    """E2: data siap, asumsi bisa diatur, simulasi bisa dijalankan."""
    with st.container(key="panel_atas"):
        _bilah("data")
        kiri, kanan = st.columns([3, 1], vertical_alignment="bottom")
        with kiri:
            tampil(
                '<div class="pa-status"><i></i>5 dari 5 data siap</div>'
                '<h1 class="pa-judul">Data siap disimulasikan</h1>'
                '<p class="pa-sub">Atur asumsi cabang baru di bawah ini, lalu jalankan simulasi.</p>',
                "pa-teks",
            )
        with kanan:
            with st.container(key="pa_aksi"):
                st.button(
                    "Jalankan simulasi",
                    key="putih_jalankan",
                    icon=":material/play_arrow:",
                    on_click=jalankan,
                    args=("proses",),
                )
                tampil('<p class="pa-catatan">Perkiraan waktu kurang dari 5 detik.</p>')
        _baris_alat(terkunci=False)

    def aksi_ringkas():
        tampil('<span class="ringkas-status"><i></i>5 dari 5 data siap</span>')
        st.button("Jalankan simulasi", key="ringkas_jalankan", icon=":material/play_arrow:",
                  on_click=jalankan, args=("proses",))

    _bilah_ringkas(aksi_ringkas)


def panel_galat(bermasalah: list[str], laporan: dict[str, str | None]) -> None:
    """E5: ada file yang tidak lolos pemeriksaan, simulasi belum bisa dijalankan."""
    n_lolos = sum(1 for pesan in laporan.values() if pesan is None)
    pertama = bermasalah[0]
    if len(bermasalah) == 1:
        judul = f"{esc(pertama)} belum sesuai format"
        sub = f"{n_lolos} file lolos pemeriksaan. Simulasi bisa dijalankan setelah {esc(pertama)} diperbaiki."
    else:
        judul = f"{len(bermasalah)} file belum sesuai format"
        sub = f"{n_lolos} file lolos pemeriksaan. Simulasi bisa dijalankan setelah semua file diperbaiki."

    with st.container(key="panel_atas"):
        _bilah("galat")
        kiri, kanan = st.columns([3, 1], vertical_alignment="bottom")
        with kiri:
            tampil(
                f'<div class="pa-status galat"><i></i>{n_lolos} dari 5 data siap</div>'
                f'<h1 class="pa-judul">{judul}</h1><p class="pa-sub">{sub}</p>',
                "pa-teks",
            )
        with kanan:
            with st.container(key="pa_aksi"):
                st.button("Jalankan simulasi", key="putih_jalankan_mati", icon=":material/play_arrow:", disabled=True)
                tampil('<p class="pa-catatan">Aktif setelah semua data siap.</p>')
        with st.container(key="pa_notif"):
            kiri, kanan = st.columns([3, 1], vertical_alignment="center")
            with kiri:
                tampil(
                    f'<div class="pa-notif"><span class="ikon">{IKON["peringatan"]}</span>'
                    f"<span><strong>{esc(laporan[pertama])}</strong> Perbaiki file ini, lalu unggah ulang.</span></div>"
                )
            with kanan:
                st.button(f"Unggah ulang {pertama}", key="putih_unggah_ulang", on_click=pindah, args=("unggah",))
        _baris_alat(terkunci=False)

    def aksi_ringkas():
        tampil(
            f'<span class="ringkas-notif"><span class="ikon">{IKON["peringatan"]}</span>'
            f"<span><strong>{esc(pertama)} perlu diperbaiki.</strong> Simulasi belum bisa dijalankan.</span></span>"
        )
        st.button("Unggah ulang", key="ringkas_unggah", on_click=pindah, args=("unggah",))

    _bilah_ringkas(aksi_ringkas)


def panel_proses(n_skenario: int) -> None:
    """E3: simulasi berjalan. Pengaturan dikunci sampai pengguna membuka hasil."""

    def aksi():
        with st.container(key="pa_aksi_proses"):
            st.button("Batalkan", key="garis_batal", on_click=batalkan)
            st.button(
                "Lihat hasil",
                key="putih_lihat",
                icon=":material/arrow_forward:",
                icon_position="right",
                on_click=pindah,
                args=("hasil",),
            )
        tampil(
            '<p class="pa-catatan ganti"><span class="saat-jalan">Pengaturan dikunci sementara.</span>'
            f'<span class="saat-selesai">{ribuan(n_skenario)} skenario sudah dihitung.</span></p>'
        )

    with st.container(key="panel_atas"):
        _bilah("proses")
        _baris_alat(terkunci=True, isi_aksi=aksi)

    def aksi_ringkas():
        # Dua status bergantian lewat animasi CSS, sama seperti catatan di panel.
        tampil(
            '<span class="ganti"><span class="ringkas-status proses saat-jalan">'
            '<span class="putar-kecil"></span>Simulasi sedang berjalan</span>'
            '<span class="ringkas-status saat-selesai"><i></i>Simulasi selesai</span></span>'
        )
        st.button("Lihat hasil", key="ringkas_lihat", icon=":material/arrow_forward:",
                  icon_position="right", on_click=pindah, args=("hasil",))

    _bilah_ringkas(aksi_ringkas, bisa_ubah=False)


def panel_hasil() -> None:
    """E4 sampai E8: hasil tampil. Asumsi bisa diubah, lalu dijalankan ulang di tempat."""
    basi = hasil_basi()

    def aksi():
        with st.container(key="pa_aksi_ulang"):
            st.button(
                "Jalankan ulang",
                key="putih_ulang" if basi else "garis_ulang",
                icon=":material/refresh:",
                on_click=jalankan,
                args=("hasil",),
            )
        catatan = "Asumsi berubah, hasil perlu diperbarui." if basi else "Hasil sesuai asumsi di atas."
        tampil(f'<p class="pa-catatan">{catatan}</p>')

    with st.container(key="panel_atas"):
        _bilah("hasil")
        _baris_alat(terkunci=False, isi_aksi=aksi)

    def aksi_ringkas():
        if basi:
            tampil('<span class="ringkas-status basi"><i></i>Asumsi sudah diubah</span>')
        else:
            tampil('<span class="ringkas-status"><i></i>5 dari 5 data siap</span>')
        st.button("Jalankan ulang", key="ringkas_ulang_basi" if basi else "ringkas_ulang",
                  icon=":material/refresh:", on_click=jalankan, args=("hasil",))

    _bilah_ringkas(aksi_ringkas)
