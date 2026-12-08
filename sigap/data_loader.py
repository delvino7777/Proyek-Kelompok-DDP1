"""Membaca 5 file CSV, memvalidasinya (bagian 4.6), lalu menyusunnya menjadi DataUsaha."""

from pathlib import Path
from typing import IO

import re

import numpy as np
import pandas as pd

from sigap.model import DataUsaha, Menu

# Sumber CSV boleh berupa path (teks atau Path) atau objek file dari st.file_uploader.
SumberCsv = str | Path | IO[bytes]

MIN_HARI_PENJUALAN = 14     # bagian 4.1: minimal 14 hari data penjualan
BULAN_HARGA_DIPAKAI = 12    # bagian 5.5: simulasi memakai 12 bulan harga terakhir
JENIS_BIAYA = ["modal_awal", "bulanan"]


# ---------------------------------------------------------------------------
# Fungsi bantu (awalan _ artinya hanya dipakai di dalam file ini)
# ---------------------------------------------------------------------------

def _baca_csv(sumber: SumberCsv, nama_file: str, kolom_wajib: list[str]) -> pd.DataFrame:
    """Baca satu CSV, pastikan ada isinya dan semua kolom wajib tersedia."""
    if hasattr(sumber, "seek"):
        sumber.seek(0)  # file unggahan bisa saja sudah pernah dibaca
    try:
        df = pd.read_csv(sumber, encoding="utf-8-sig")
    except FileNotFoundError:
        raise ValueError(f"File {nama_file} tidak ditemukan ({sumber}).")
    except pd.errors.EmptyDataError:
        raise ValueError(f"File {nama_file} kosong.")
    except (pd.errors.ParserError, UnicodeDecodeError):
        raise ValueError(f"File {nama_file} tidak bisa dibaca sebagai CSV.")

    df.columns = df.columns.str.strip()
    for kolom in kolom_wajib:
        if kolom not in df.columns:
            raise ValueError(f"File {nama_file} tidak punya kolom '{kolom}'.")
    if df.empty:
        raise ValueError(f"File {nama_file} tidak punya baris data.")
    return df[kolom_wajib].copy()


def _bersihkan_teks(df: pd.DataFrame, kolom: list[str], nama_file: str) -> None:
    """Buang spasi di awal/akhir teks, dan tolak teks yang kosong."""
    for k in kolom:
        teks = df[k].astype("string").str.strip()
        if teks.isna().any() or (teks == "").any():
            raise ValueError(f"File {nama_file}: kolom '{k}' ada isi yang kosong.")
        df[k] = teks.astype(str)


def _cek_angka(
    df: pd.DataFrame,
    kolom: str,
    nama_file: str,
    harus_positif: bool = False,
    harus_bulat: bool = False,
) -> None:
    """Pastikan kolom berisi angka valid, lalu ubah tipenya menjadi angka."""
    if df[kolom].isna().any():
        raise ValueError(f"File {nama_file}: kolom '{kolom}' ada isi yang kosong.")
    angka = pd.to_numeric(df[kolom], errors="coerce")
    if not np.isfinite(angka).all():
        raise ValueError(f"File {nama_file}: kolom '{kolom}' ada isi yang bukan angka.")
    if harus_positif and (angka <= 0).any():
        raise ValueError(f"File {nama_file}: kolom '{kolom}' harus lebih dari 0.")
    if not harus_positif and (angka < 0).any():
        raise ValueError(f"File {nama_file}: kolom '{kolom}' tidak boleh negatif.")
    if harus_bulat and (angka % 1 != 0).any():
        raise ValueError(f"File {nama_file}: kolom '{kolom}' harus bilangan bulat.")
    df[kolom] = angka.astype(int) if harus_bulat else angka.astype(float)


def _cek_tanggal(df: pd.DataFrame, nama_file: str) -> None:
    """Ubah kolom 'tanggal' menjadi tanggal sungguhan (format YYYY-MM-DD)."""
    try:
        df["tanggal"] = pd.to_datetime(df["tanggal"], format="%Y-%m-%d")
    except ValueError:
        raise ValueError(
            f"File {nama_file}: kolom 'tanggal' harus berformat YYYY-MM-DD "
            "(contoh 2026-09-01)."
        )


def _tampilkan(nilai) -> str:
    """Ubah nilai sel menjadi teks untuk pesan error (tanggal tanpa jam)."""
    if isinstance(nilai, pd.Timestamp):
        return nilai.strftime("%Y-%m-%d")
    return str(nilai)


def _cek_duplikat(df: pd.DataFrame, kolom_kunci: list[str], nama_file: str) -> None:
    """Tolak baris ganda berdasarkan kolom kunci."""
    ada_ganda = df.duplicated(subset=kolom_kunci, keep=False)
    if ada_ganda.any():
        baris = df[ada_ganda].iloc[0]
        rincian = ", ".join(f"{k} = {_tampilkan(baris[k])}" for k in kolom_kunci)
        raise ValueError(f"File {nama_file} punya baris ganda ({rincian}).")


def _cek_dikenal(
    dipakai: pd.Series,
    sah: set[str],
    nama_file: str,
    kolom: str,
    file_rujukan: str,
) -> None:
    """Pastikan semua nama yang dipakai tercatat di file rujukan."""
    asing = sorted(set(dipakai) - sah)
    if asing:
        daftar = ", ".join(f"'{nama}'" for nama in asing[:3])
        raise ValueError(f"File {nama_file}: {kolom} {daftar} tidak ada di {file_rujukan}.")


def _cek_harga_lengkap(harga: pd.DataFrame, bahan_resep: set[str]) -> None:
    """Di 12 bulan harga terakhir, setiap bahan resep harus punya harga."""
    bulan_dipakai = harga["tanggal"].drop_duplicates().sort_values().tail(BULAN_HARGA_DIPAKAI)
    tercatat = set(zip(harga["tanggal"], harga["bahan"]))
    for bulan in bulan_dipakai:
        for bahan in sorted(bahan_resep):
            if (bulan, bahan) not in tercatat:
                raise ValueError(
                    f"File harga_bahan.csv: harga '{bahan}' tidak tercatat di bulan "
                    f"{bulan.strftime('%Y-%m')}, padahal dipakai simulasi."
                )


# ---------------------------------------------------------------------------
# Membaca dan memvalidasi tiap file
# ---------------------------------------------------------------------------

def _muat_menu(sumber: SumberCsv) -> pd.DataFrame:
    nama = "menu.csv"
    df = _baca_csv(sumber, nama, ["menu", "harga_jual", "biaya_lain_per_porsi"])
    _bersihkan_teks(df, ["menu"], nama)
    _cek_angka(df, "harga_jual", nama, harus_positif=True)
    _cek_angka(df, "biaya_lain_per_porsi", nama)
    _cek_duplikat(df, ["menu"], nama)
    return df


def _muat_resep(sumber: SumberCsv) -> pd.DataFrame:
    nama = "resep.csv"
    df = _baca_csv(sumber, nama, ["menu", "bahan", "gram_per_porsi"])
    _bersihkan_teks(df, ["menu", "bahan"], nama)
    _cek_angka(df, "gram_per_porsi", nama, harus_positif=True)
    _cek_duplikat(df, ["menu", "bahan"], nama)
    return df


def _muat_penjualan(sumber: SumberCsv) -> pd.DataFrame:
    nama = "penjualan_harian.csv"
    df = _baca_csv(sumber, nama, ["tanggal", "menu", "porsi"])
    _bersihkan_teks(df, ["tanggal", "menu"], nama)
    _cek_tanggal(df, nama)
    _cek_angka(df, "porsi", nama, harus_bulat=True)
    _cek_duplikat(df, ["tanggal", "menu"], nama)
    n_hari = df["tanggal"].nunique()
    if n_hari < MIN_HARI_PENJUALAN:
        raise ValueError(
            f"File {nama} hanya punya {n_hari} hari data, "
            f"minimal {MIN_HARI_PENJUALAN} hari."
        )
    return df


def _muat_harga_bahan(sumber: SumberCsv) -> pd.DataFrame:
    nama = "harga_bahan.csv"
    df = _baca_csv(sumber, nama, ["tanggal", "bahan", "harga_per_kg"])
    _bersihkan_teks(df, ["tanggal", "bahan"], nama)
    _cek_tanggal(df, nama)
    _cek_angka(df, "harga_per_kg", nama, harus_positif=True)
    _cek_duplikat(df, ["tanggal", "bahan"], nama)
    return df


def _muat_biaya_cabang(sumber: SumberCsv) -> tuple[float, float, pd.DataFrame]:
    """Kembalikan (modal_awal, biaya_bulanan, tabel rincian) dari biaya_cabang.csv."""
    nama = "biaya_cabang.csv"
    df = _baca_csv(sumber, nama, ["komponen", "jenis", "nilai"])
    _bersihkan_teks(df, ["komponen", "jenis"], nama)
    _cek_angka(df, "nilai", nama)

    asing = sorted(set(df["jenis"]) - set(JENIS_BIAYA))
    if asing:
        raise ValueError(
            f"File {nama}: kolom 'jenis' hanya boleh 'modal_awal' atau 'bulanan', "
            f"ditemukan '{asing[0]}'."
        )
    for jenis in JENIS_BIAYA:
        if jenis not in set(df["jenis"]):
            raise ValueError(f"File {nama} tidak punya baris dengan jenis '{jenis}'.")

    modal_awal = float(df.loc[df["jenis"] == "modal_awal", "nilai"].sum())
    biaya_bulanan = float(df.loc[df["jenis"] == "bulanan", "nilai"].sum())
    return modal_awal, biaya_bulanan, df.reset_index(drop=True)


def _bangun_menu(df_menu: pd.DataFrame, df_resep: pd.DataFrame) -> list[Menu]:
    """Gabungkan menu.csv dan resep.csv menjadi daftar Menu."""
    resep_per_menu: dict[str, dict[str, float]] = {}
    for baris in df_resep.itertuples(index=False):
        resep_per_menu.setdefault(baris.menu, {})[baris.bahan] = float(baris.gram_per_porsi)

    daftar_menu = []
    for baris in df_menu.itertuples(index=False):
        daftar_menu.append(
            Menu(
                nama=baris.menu,
                harga_jual=float(baris.harga_jual),
                biaya_lain_per_porsi=float(baris.biaya_lain_per_porsi),
                resep_gram=resep_per_menu[baris.menu],
            )
        )
    return daftar_menu


# ---------------------------------------------------------------------------
# Fungsi utama (sesuai kontrak bagian 6.1)
# ---------------------------------------------------------------------------

def muat_data_usaha(
    penjualan: SumberCsv,
    menu: SumberCsv,
    resep: SumberCsv,
    harga_bahan: SumberCsv,
    biaya_cabang: SumberCsv,
) -> DataUsaha:
    """Baca 5 file CSV, validasi, dan kembalikan DataUsaha.

    Setiap argumen boleh berupa path file atau objek file hasil st.file_uploader.
    Jika ada masalah pada data, fungsi ini melempar ValueError berpesan Bahasa Indonesia.
    """
    # 1) Tiap file diperiksa sendiri-sendiri.
    df_menu = _muat_menu(menu)
    df_resep = _muat_resep(resep)
    df_penjualan = _muat_penjualan(penjualan)
    df_harga = _muat_harga_bahan(harga_bahan)
    modal_awal, biaya_bulanan, rincian_biaya = _muat_biaya_cabang(biaya_cabang)

    # 2) Lalu diperiksa hubungan antar-file.
    nama_menu = set(df_menu["menu"])
    _cek_dikenal(df_penjualan["menu"], nama_menu, "penjualan_harian.csv", "menu", "menu.csv")
    _cek_dikenal(df_resep["menu"], nama_menu, "resep.csv", "menu", "menu.csv")
    menu_tanpa_resep = sorted(nama_menu - set(df_resep["menu"]))
    if menu_tanpa_resep:
        raise ValueError(
            f"File resep.csv: menu '{menu_tanpa_resep[0]}' ada di menu.csv "
            "tapi belum punya resep."
        )
    bahan_resep = set(df_resep["bahan"])
    _cek_dikenal(df_resep["bahan"], set(df_harga["bahan"]), "resep.csv", "bahan", "harga_bahan.csv")
    _cek_harga_lengkap(df_harga, bahan_resep)

    # 3) Semua lolos: susun hasil akhir.
    return DataUsaha(
        menu=_bangun_menu(df_menu, df_resep),
        penjualan_harian=df_penjualan.reset_index(drop=True),
        harga_bahan=df_harga.reset_index(drop=True),
        modal_awal=modal_awal,
        biaya_bulanan=biaya_bulanan,
        rincian_biaya=rincian_biaya,
    )


def muat_data_contoh(folder: str = "data/contoh") -> DataUsaha:
    """Baca 5 file data contoh dari sebuah folder."""
    dasar = Path(folder)
    return muat_data_usaha(
        penjualan=dasar / "penjualan_harian.csv",
        menu=dasar / "menu.csv",
        resep=dasar / "resep.csv",
        harga_bahan=dasar / "harga_bahan.csv",
        biaya_cabang=dasar / "biaya_cabang.csv",
    )


def periksa_per_file(
    penjualan: SumberCsv | None,
    menu: SumberCsv | None,
    resep: SumberCsv | None,
    harga_bahan: SumberCsv | None,
    biaya_cabang: SumberCsv | None,
) -> dict[str, str | None]:
    """Periksa file satu per satu, untuk laporan pemeriksaan di layar.

    Hasilnya {nama_file: pesan galat, atau None jika lolos}. File yang belum diunggah
    (None) dilewati dan tidak masuk hasil. Pemeriksaan antar-file (misalnya menu di
    resep harus ada di menu.csv) baru dijalankan kalau kelima file ada dan lolos
    sendiri-sendiri. Galatnya dicatat pada file pertama yang disebut di pesan.
    """
    pemeriksa = [
        ("penjualan_harian.csv", _muat_penjualan, penjualan),
        ("menu.csv", _muat_menu, menu),
        ("resep.csv", _muat_resep, resep),
        ("harga_bahan.csv", _muat_harga_bahan, harga_bahan),
        ("biaya_cabang.csv", _muat_biaya_cabang, biaya_cabang),
    ]
    hasil: dict[str, str | None] = {}
    for nama_file, fungsi_muat, sumber in pemeriksa:
        if sumber is None:
            continue
        try:
            fungsi_muat(sumber)
            hasil[nama_file] = None
        except ValueError as galat:
            hasil[nama_file] = str(galat)

    if len(hasil) == len(pemeriksa) and all(pesan is None for pesan in hasil.values()):
        try:
            muat_data_usaha(penjualan, menu, resep, harga_bahan, biaya_cabang)
        except ValueError as galat:
            pesan = str(galat)
            disebut = re.search(r"File (\S+\.csv)", pesan)    # contoh: "File resep.csv: ..."
            nama_file = disebut.group(1) if disebut and disebut.group(1) in hasil else "resep.csv"
            hasil[nama_file] = pesan
    return hasil
