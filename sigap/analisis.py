"""Statistik hasil simulasi dan kesimpulan (bagian 5.7 dan 5.8)."""

import numpy as np
import pandas as pd

from sigap.model import HasilSimulasi, Ringkasan

# Ambang batas kesimpulan (bagian 5.8). Peluang berupa pecahan 0-1 (0,70 = 70%).
# Cukup ubah dua angka ini kalau ambangnya ingin diganti.
AMBANG_LAYAK = 0.70
AMBANG_PIKIR_ULANG = 0.40


def hitung_bulan_balik_modal(kas: np.ndarray) -> np.ndarray:
    """Bulan pertama (1 sampai B) saat kas >= 0, per skenario.

    kas berbentuk (N, B). Hasil berbentuk (N,). Skenario yang tidak pernah
    balik modal diberi nilai NaN ("bukan angka") sebagai tanda kosong.
    """
    sudah_balik = kas >= 0                           # (N, B) berisi True/False
    bulan_pertama = sudah_balik.argmax(axis=1) + 1   # posisi True pertama, dihitung dari 1
    return np.where(sudah_balik.any(axis=1), bulan_pertama, np.nan)


def tentukan_kesimpulan(peluang: float) -> str:
    """Ubah peluang balik modal (pecahan 0-1) menjadi label kesimpulan."""
    if peluang >= AMBANG_LAYAK:
        return "Layak"
    if peluang >= AMBANG_PIKIR_ULANG:
        return "Pikir ulang"
    return "Belum layak"


def _persen_ke_bawah(peluang: float) -> int:
    """Peluang dalam persen, dibulatkan ke bawah (69,96% ditulis 69%, bukan 70%).

    Dengan begitu angka yang tampil tidak bertentangan dengan ambang kesimpulan.
    Angka kecil 1e-9 menjaga agar 0,57 * 100 = 56,99999... tetap terbaca 57.
    """
    return int(np.floor(peluang * 100 + 1e-9))


def _format_bulan(bulan: float) -> str:
    """Tulis nomor bulan: 12.0 menjadi '12', 10.5 menjadi '10,5'."""
    if float(bulan).is_integer():
        return str(int(bulan))
    return f"{bulan:.1f}".replace(".", ",")


def _susun_penjelasan(peluang: float, median_bulan: float | None, n_bulan: int) -> str:
    """Satu kalimat penjelas untuk kesimpulan."""
    if median_bulan is None:
        return f"Tidak ada skenario yang balik modal dalam {n_bulan} bulan."
    return (
        f"Dalam {_persen_ke_bawah(peluang)}% skenario cabang balik modal dalam "
        f"{n_bulan} bulan, umumnya (median) di bulan ke-{_format_bulan(median_bulan)}."
    )


def ringkas(hasil: HasilSimulasi) -> Ringkasan:
    """Hitung statistik utama dari seluruh skenario."""
    kas = hasil.kas                                   # (N, B)
    n_bulan = kas.shape[1]

    bulan_balik_modal = hitung_bulan_balik_modal(kas)  # (N,), NaN jika tidak pernah
    balik_modal = ~np.isnan(bulan_balik_modal)
    peluang = float(balik_modal.mean())               # rata-rata True/False = pecahan skenario
    if balik_modal.any():
        median_bulan = float(np.median(bulan_balik_modal[balik_modal]))
    else:
        median_bulan = None

    p5, p50, p95 = np.percentile(kas[:, -1], [5, 50, 95])   # kas di bulan terakhir
    return Ringkasan(
        peluang_balik_modal=peluang,
        median_bulan_balik_modal=median_bulan,
        kas_akhir_p5=float(p5),
        kas_akhir_p50=float(p50),
        kas_akhir_p95=float(p95),
        kesimpulan=tentukan_kesimpulan(peluang),
        penjelasan=_susun_penjelasan(peluang, median_bulan, n_bulan),
    )


def pita_kas(hasil: HasilSimulasi) -> pd.DataFrame:
    """Persentil 5, 25, 50, 75, 95 dari kas di setiap bulan (untuk grafik kipas).

    Kolom: bulan, p5, p25, p50, p75, p95. Satu baris per bulan (1 sampai B).
    """
    persentil = np.percentile(hasil.kas, [5, 25, 50, 75, 95], axis=0)   # (5, B)
    n_bulan = hasil.kas.shape[1]
    return pd.DataFrame(
        {
            "bulan": np.arange(1, n_bulan + 1),
            "p5": persentil[0],
            "p25": persentil[1],
            "p50": persentil[2],
            "p75": persentil[3],
            "p95": persentil[4],
        }
    )
