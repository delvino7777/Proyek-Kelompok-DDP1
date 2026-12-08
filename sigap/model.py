"""Model data SIGAP: wadah data yang dipakai oleh seluruh program."""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass
class Menu:
    """Satu menu beserta harga dan resepnya."""

    nama: str
    harga_jual: float                   # Rp per porsi
    biaya_lain_per_porsi: float         # kemasan, gas, bumbu kecil (Rp)
    resep_gram: dict[str, float]        # {nama_bahan: gram_per_porsi}


@dataclass
class DataUsaha:
    """Seluruh data usaha yang sudah dibaca dari file CSV."""

    menu: list[Menu]
    penjualan_harian: pd.DataFrame      # kolom: tanggal, menu, porsi
    harga_bahan: pd.DataFrame           # kolom: tanggal, bahan, harga_per_kg
    modal_awal: float                   # dibayar sekali di bulan 0 (Rp)
    biaya_bulanan: float                # dibayar tiap bulan (Rp)
    # Isi biaya_cabang.csv apa adanya (komponen, jenis, nilai), hanya untuk ditampilkan.
    rincian_biaya: pd.DataFrame | None = None


@dataclass
class AsumsiSimulasi:
    """Pengaturan simulasi yang bisa diubah pengguna."""

    faktor_min: float = 0.5
    faktor_max: float = 0.9
    n_skenario: int = 10_000
    n_bulan: int = 24
    seed: int = 42
    # Untuk uji skenario, contoh: {"cabai rawit merah": 2.0}
    pengali_harga: dict[str, float] = field(default_factory=dict)
    pengali_penjualan: float = 1.0
    pengali_biaya_bulanan: float = 1.0


@dataclass
class HasilSimulasi:
    """Hasil mentah simulasi: satu baris per skenario."""

    kas: np.ndarray                     # shape (N, B)
    laba: np.ndarray                    # shape (N, B)


@dataclass
class Ringkasan:
    """Statistik akhir yang ditampilkan ke pengguna."""

    # Pecahan 0-1 (0,75 berarti 75%). Diubah ke persen hanya saat ditampilkan.
    peluang_balik_modal: float
    median_bulan_balik_modal: float | None   # None jika tidak ada yang balik modal
    kas_akhir_p5: float
    kas_akhir_p50: float
    kas_akhir_p95: float
    kesimpulan: str                     # "Layak" / "Pikir ulang" / "Belum layak"
    penjelasan: str
