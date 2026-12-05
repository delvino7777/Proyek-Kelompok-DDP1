"""Mesin simulasi Monte Carlo SIGAP (bagian 5.3 sampai 5.6), memakai NumPy.

Singkatan bentuk array: N = jumlah skenario, B = jumlah bulan,
M = jumlah menu, K = jumlah bahan.
"""

import numpy as np
import pandas as pd

from sigap.data_loader import BULAN_HARGA_DIPAKAI
from sigap.model import AsumsiSimulasi, DataUsaha, HasilSimulasi

HARI_PER_BULAN = 30


# ---------------------------------------------------------------------------
# Fungsi bantu: mengubah tabel pandas menjadi matriks angka
# ---------------------------------------------------------------------------

def _urutan_bahan(data: DataUsaha) -> list[str]:
    """Daftar bahan yang dipakai resep, urut abjad (menentukan urutan kolom K)."""
    semua_bahan = set()
    for menu in data.menu:
        semua_bahan.update(menu.resep_gram)
    return sorted(semua_bahan)


def _matriks_penjualan(data: DataUsaha) -> np.ndarray:
    """Matriks (H, M): porsi tiap menu pada tiap hari historis. Kosong dianggap 0."""
    nama_menu = [menu.nama for menu in data.menu]
    tabel = data.penjualan_harian.pivot_table(
        index="tanggal", columns="menu", values="porsi", aggfunc="sum", fill_value=0
    )
    tabel = tabel.reindex(columns=nama_menu, fill_value=0)  # urutan kolom = urutan menu
    return tabel.to_numpy(dtype=float)


def _matriks_harga(data: DataUsaha, bahan: list[str]) -> np.ndarray:
    """Matriks (T, K): harga tiap bahan pada (maksimal) 12 bulan terakhir."""
    tabel = data.harga_bahan.pivot_table(
        index="tanggal", columns="bahan", values="harga_per_kg", aggfunc="mean"
    )
    tabel = tabel.sort_index().tail(BULAN_HARGA_DIPAKAI)
    matriks = tabel.reindex(columns=bahan).to_numpy(dtype=float)
    if np.isnan(matriks).any():
        raise ValueError("Harga bahan resep tidak lengkap pada bulan-bulan yang dipakai simulasi.")
    return matriks


def _matriks_resep(data: DataUsaha, bahan: list[str]) -> np.ndarray:
    """Matriks (M, K): kilogram bahan per porsi (gram dibagi 1000)."""
    nomor_bahan = {nama: i for i, nama in enumerate(bahan)}
    resep = np.zeros((len(data.menu), len(bahan)))
    for i, menu in enumerate(data.menu):
        for nama_bahan, gram in menu.resep_gram.items():
            resep[i, nomor_bahan[nama_bahan]] = gram / 1000
    return resep


# ---------------------------------------------------------------------------
# Tiga fungsi utama (kontrak bagian 6.1)
# ---------------------------------------------------------------------------

def simulasikan_porsi(data: DataUsaha, asumsi: AsumsiSimulasi, rng) -> np.ndarray:
    """Simulasikan porsi terjual per menu per bulan. Hasil berbentuk (N, B, M)."""
    n_skenario, n_bulan = asumsi.n_skenario, asumsi.n_bulan
    penjualan = _matriks_penjualan(data)            # (H, M)
    n_hari, n_menu = penjualan.shape

    # Satu faktor per skenario, tetap selama seluruh bulan (bagian 5.3).
    # Bentuk (N, 1, 1) supaya bisa dikalikan ke array (N, B, M).
    faktor = rng.uniform(asumsi.faktor_min, asumsi.faktor_max, size=(n_skenario, 1, 1))

    # Bootstrap: tiap bulan = jumlah 30 hari yang ditarik acak dari data (bagian 5.4).
    porsi = np.zeros((n_skenario, n_bulan, n_menu))
    for _ in range(HARI_PER_BULAN):
        nomor_hari = rng.integers(0, n_hari, size=(n_skenario, n_bulan))   # (N, B)
        porsi += penjualan[nomor_hari]              # tarik baris -> (N, B, M)

    porsi *= faktor
    porsi *= asumsi.pengali_penjualan               # uji skenario: SETELAH pengacakan
    return porsi


def simulasikan_harga(data: DataUsaha, asumsi: AsumsiSimulasi, rng) -> np.ndarray:
    """Simulasikan harga bahan (Rp/kg) per bulan. Hasil berbentuk (N, B, K)."""
    bahan = _urutan_bahan(data)
    harga_historis = _matriks_harga(data, bahan)    # (T, K)

    # Tiap bulan simulasi: pilih satu bulan historis, pakai harga semua bahannya (bagian 5.5).
    nomor_bulan = rng.integers(0, harga_historis.shape[0], size=(asumsi.n_skenario, asumsi.n_bulan))
    harga = harga_historis[nomor_bulan]             # (N, B, K), hasil salinan

    # Uji skenario, mis. {"cabai rawit merah": 2.0}: SETELAH pengacakan.
    for nama_bahan, pengali in asumsi.pengali_harga.items():
        if nama_bahan not in bahan:
            raise ValueError(
                f"Bahan '{nama_bahan}' pada pengali_harga tidak dipakai di resep. "
                f"Bahan yang tersedia: {', '.join(bahan)}."
            )
        harga[:, :, bahan.index(nama_bahan)] *= pengali
    return harga


def jalankan_simulasi(data: DataUsaha, asumsi: AsumsiSimulasi) -> HasilSimulasi:
    """Jalankan seluruh simulasi dan kembalikan laba dan kas, masing-masing (N, B)."""
    rng = np.random.default_rng(asumsi.seed)        # satu rng untuk semua pengacakan
    porsi = simulasikan_porsi(data, asumsi, rng)    # (N, B, M)
    harga = simulasikan_harga(data, asumsi, rng)    # (N, B, K)

    resep = _matriks_resep(data, _urutan_bahan(data))               # (M, K)
    biaya_bahan = harga @ resep.T                                   # (N, B, M)
    margin_dasar = np.array(
        [menu.harga_jual - menu.biaya_lain_per_porsi for menu in data.menu]
    )                                                               # (M,)
    margin = margin_dasar - biaya_bahan                             # (N, B, M)

    biaya_bulanan = data.biaya_bulanan * asumsi.pengali_biaya_bulanan
    laba = (porsi * margin).sum(axis=2) - biaya_bulanan             # (N, B)
    kas = -data.modal_awal + np.cumsum(laba, axis=1)                # (N, B)
    return HasilSimulasi(kas=kas, laba=laba)
