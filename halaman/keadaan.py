"""Keadaan aplikasi: halaman yang sedang dibuka, data, asumsi, dan hasil simulasi.

Semuanya disimpan di st.session_state, yaitu "ingatan" Streamlit selama satu sesi.
Tanpa itu, isi variabel hilang setiap kali halaman diperbarui (misalnya saat
tombol ditekan). Hitungan tetap dikerjakan oleh folder sigap/.
"""

import io
from pathlib import Path

import pandas as pd
import streamlit as st

from sigap.analisis import pita_kas, ringkas
from sigap.data_loader import muat_data_contoh, muat_data_usaha, periksa_per_file
from sigap.model import AsumsiSimulasi, DataUsaha
from sigap.simulasi import jalankan_simulasi

FOLDER_CONTOH = Path(__file__).parent.parent / "data" / "contoh"

# Lima file CSV: (nama file, judul kartu, isi file). Urutannya sama dengan argumen
# muat_data_usaha(), jadi jangan diubah.
BERKAS = [
    ("penjualan_harian.csv", "Penjualan harian", "Porsi terjual per menu per hari, minimal 14 hari"),
    ("menu.csv", "Menu dan harga jual", "Harga jual dan biaya lain per porsi"),
    ("resep.csv", "Resep per porsi", "Berat setiap bahan per porsi, dalam gram"),
    ("harga_bahan.csv", "Riwayat harga bahan", "Harga per kilogram, disarankan 12 bulan"),
    ("biaya_cabang.csv", "Biaya cabang baru", "Modal awal dan biaya bulanan cabang"),
]
NAMA_BERKAS = [nama for nama, _, _ in BERKAS]

# Pilihan asumsi di panel atas, dan nilai awalnya
PILIHAN_SKENARIO = [1_000, 5_000, 10_000]
PILIHAN_BULAN = [12, 24, 36]
PERFORMA_AWAL = (50, 90)          # persen penjualan outlet lama
SKENARIO_AWAL = 10_000
BULAN_AWAL = 24

# Isi awal session_state. "berkas" berisi {nama file: isi file dalam bytes}.
NILAI_AWAL = {
    "halaman": "pembuka",          # halaman yang sedang tampil
    "gulung": False,               # True: lompat ke atas, "halus": bergulir pelan ke atas
    "sumber": None,                # None, "contoh", atau "unggah"
    "berkas": {},
    "hasil": None,                 # hasil simulasi terakhir (dict), lihat jalankan()
    "putaran_unggah": 0,           # dinaikkan untuk mengosongkan kotak unggah
}


def siapkan() -> None:
    """Isi session_state dengan nilai awal (hanya untuk kunci yang belum ada)."""
    for kunci, nilai in NILAI_AWAL.items():
        if kunci not in st.session_state:
            st.session_state[kunci] = nilai.copy() if isinstance(nilai, dict) else nilai


def ke_atas() -> None:
    """Tombol "Ubah asumsi" di bilah ringkas: gulir pelan kembali ke panel asumsi."""
    st.session_state["gulung"] = "halus"


def pindah(halaman: str) -> None:
    """Pindah halaman. Dipakai sebagai on_click tombol, jadi berjalan sebelum halaman digambar."""
    st.session_state["halaman"] = halaman
    st.session_state["gulung"] = True


# ---------------------------------------------------------------------------
# Data
# st.cache_data mengingat hasil fungsi, jadi file tidak dibaca ulang setiap kali
# halaman diperbarui. Isi file dikirim sebagai bytes supaya bisa diingat.
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def _baca_contoh() -> DataUsaha:
    return muat_data_contoh(str(FOLDER_CONTOH))


@st.cache_data(show_spinner=False)
def _baca_unggahan(isi: tuple[bytes, ...]) -> DataUsaha:
    return muat_data_usaha(*[io.BytesIO(b) for b in isi])


@st.cache_data(show_spinner=False)
def _periksa_unggahan(isi: tuple[bytes | None, ...]) -> dict[str, str | None]:
    return periksa_per_file(*[None if b is None else io.BytesIO(b) for b in isi])


def isi_berkas() -> tuple[bytes | None, ...]:
    """Isi kelima file unggahan, urut seperti BERKAS. None jika belum diunggah."""
    return tuple(st.session_state["berkas"].get(nama) for nama in NAMA_BERKAS)


def periksa_unggahan() -> dict[str, str | None]:
    """{nama file: pesan galat atau None jika lolos}, hanya untuk file yang sudah diunggah."""
    return _periksa_unggahan(isi_berkas())


def laporan_periksa() -> dict[str, str | None]:
    """Seperti periksa_unggahan(), tetapi data contoh selalu dianggap lolos."""
    if st.session_state["sumber"] == "contoh":
        return {nama: None for nama in NAMA_BERKAS}
    return periksa_unggahan()


def file_bermasalah() -> list[str]:
    """Nama file yang tidak lolos pemeriksaan."""
    return [nama for nama, pesan in laporan_periksa().items() if pesan]


def data_siap() -> DataUsaha | None:
    """DataUsaha yang siap disimulasikan, atau None jika data belum lengkap atau belum lolos."""
    if st.session_state["sumber"] == "contoh":
        return _baca_contoh()
    isi = isi_berkas()
    if None in isi or file_bermasalah():
        return None
    return _baca_unggahan(isi)


def keterangan_berkas(nama_file: str, isi: bytes) -> str:
    """Keterangan singkat isi file untuk kartu, misalnya '60 hari' atau '3 menu'.

    Hanya dipanggil untuk file yang sudah lolos pemeriksaan, jadi kolomnya pasti ada.
    """
    df = pd.read_csv(io.BytesIO(isi), encoding="utf-8-sig")
    df.columns = df.columns.str.strip()
    if nama_file == "penjualan_harian.csv":
        return f"{df['tanggal'].nunique()} hari"
    if nama_file == "menu.csv":
        return f"{len(df)} menu"
    if nama_file == "resep.csv":
        return f"{len(df)} baris"
    if nama_file == "harga_bahan.csv":
        return f"{df['tanggal'].nunique()} bulan"
    return f"{len(df)} komponen"


def pakai_contoh() -> None:
    """Tombol "Pakai data contoh": pakai data warung ayam geprek, lalu buka halaman data."""
    st.session_state["sumber"] = "contoh"
    st.session_state["hasil"] = None
    pindah("data")


# ---------------------------------------------------------------------------
# Asumsi dan simulasi
# ---------------------------------------------------------------------------

def asumsi_sekarang() -> AsumsiSimulasi:
    """Asumsi dari panel atas. Nilai awal dipakai jika panel belum pernah tampil."""
    bawah, atas = st.session_state.get("performa", PERFORMA_AWAL)
    return AsumsiSimulasi(
        faktor_min=bawah / 100,
        faktor_max=atas / 100,
        n_skenario=st.session_state.get("n_skenario", SKENARIO_AWAL),
        n_bulan=st.session_state.get("n_bulan", BULAN_AWAL),
    )


def hasil_basi() -> bool:
    """True jika asumsi di panel sudah diubah setelah simulasi terakhir dijalankan.

    Yang dibandingkan hanya empat angka yang bisa diubah di panel.
    """
    hasil = st.session_state["hasil"]
    if hasil is None:
        return False
    lama, sekarang = hasil["asumsi"], asumsi_sekarang()
    return (lama.faktor_min, lama.faktor_max, lama.n_skenario, lama.n_bulan) != (
        sekarang.faktor_min, sekarang.faktor_max, sekarang.n_skenario, sekarang.n_bulan
    )


def jalankan(halaman_tujuan: str) -> None:
    """Tombol "Jalankan simulasi" dan "Jalankan ulang": hitung lalu simpan hasilnya.

    halaman_tujuan "proses": buka animasi proses (dari halaman data).
    halaman_tujuan "hasil": tetap di halaman hasil (Jalankan ulang).

    Simulasi 10.000 skenario hanya butuh sekitar 0,1 detik, jadi langsung dihitung
    di sini. Halaman proses hanya memutar animasi dari hasil yang sudah jadi.
    """
    data = data_siap()
    if data is None:
        return
    asumsi = asumsi_sekarang()
    hasil = jalankan_simulasi(data, asumsi)
    st.session_state["hasil"] = {
        "asumsi": asumsi,
        "hasil": hasil,
        "ringkasan": ringkas(hasil),
        "pita": pita_kas(hasil),
    }
    # Hasil uji skenario dan faktor lama tidak berlaku lagi untuk asumsi baru.
    st.session_state.pop("uji", None)
    st.session_state.pop("faktor", None)
    # Simulasi baru dari halaman data selalu dibuka di tab Ringkasan.
    # "Jalankan ulang" di halaman hasil tetap di tab yang sedang dibuka.
    if halaman_tujuan == "proses":
        st.session_state["tab_hasil"] = "Ringkasan"
        pindah("proses")
    else:
        # "Jalankan ulang" bisa ditekan dari bilah ringkas saat halaman sudah digulir jauh.
        # Gulir pelan ke atas supaya kesimpulan yang baru langsung terlihat.
        st.session_state["gulung"] = "halus"


def batalkan() -> None:
    """Tombol "Batalkan" di halaman proses: buang hasil, kembali ke halaman data."""
    st.session_state["hasil"] = None
    pindah("data")
