"""Uji skenario (bagian 8): ulangi simulasi dengan satu kondisi yang dibuat lebih buruk.

Idenya: pemilik usaha bertanya "bagaimana kalau ...?". Misalnya, bagaimana kalau
harga cabai naik dua kali lipat? Kita jalankan simulasi yang SAMA persis (seed sama),
hanya satu hal yang diubah, lalu hasilnya dibandingkan dengan hasil normal.
Karena seed-nya sama, perbedaan hasil hanya berasal dari perubahan itu, bukan dari
keberuntungan pengacakan.
"""

from dataclasses import replace

import pandas as pd

from sigap.analisis import ringkas
from sigap.model import AsumsiSimulasi, DataUsaha, Ringkasan
from sigap.simulasi import jalankan_simulasi

# Besar perubahan tiap skenario. Cukup ubah angka di sini kalau ingin diganti.
PENGALI_CABAI = 2.0          # harga cabai menjadi 2 kali lipat
PENGALI_PENJUALAN = 0.7      # penjualan turun 30%
PENGALI_BIAYA = 1.15         # biaya bulanan naik 15%


def cari_bahan_cabai(data: DataUsaha) -> list[str]:
    """Kembalikan nama semua bahan di resep yang mengandung kata 'cabai'."""
    semua_bahan = set()
    for menu in data.menu:
        semua_bahan.update(menu.resep_gram.keys())
    return sorted(bahan for bahan in semua_bahan if "cabai" in bahan.lower())


def daftar_skenario(data: DataUsaha) -> dict[str, dict]:
    """Daftar skenario uji beserta perubahan asumsinya.

    Kunci = nama skenario yang tampil di layar.
    Nilai = isian AsumsiSimulasi yang diubah, misalnya {"pengali_penjualan": 0.7}.
    Skenario cabai hanya muncul kalau resep memang memakai cabai.
    """
    skenario = {}
    bahan_cabai = cari_bahan_cabai(data)
    if bahan_cabai:
        skenario["Cabai naik 2x"] = {
            "pengali_harga": {bahan: PENGALI_CABAI for bahan in bahan_cabai}
        }
    skenario["Penjualan turun 30%"] = {"pengali_penjualan": PENGALI_PENJUALAN}
    skenario["Biaya bulanan naik 15%"] = {"pengali_biaya_bulanan": PENGALI_BIAYA}
    return skenario


def jalankan_uji_skenario(data: DataUsaha, asumsi: AsumsiSimulasi) -> dict[str, Ringkasan]:
    """Jalankan simulasi normal dan semua skenario, dengan seed yang sama.

    Hasilnya dict: {"Normal": Ringkasan, "Cabai naik 2x": Ringkasan, ...}.
    """
    hasil = {"Normal": ringkas(jalankan_simulasi(data, asumsi))}
    for nama, perubahan in daftar_skenario(data).items():
        # replace() membuat salinan asumsi dengan beberapa isian diganti.
        # Seed ikut tersalin, jadi pengacakannya sama dengan simulasi normal.
        asumsi_skenario = replace(asumsi, **perubahan)
        hasil[nama] = ringkas(jalankan_simulasi(data, asumsi_skenario))
    return hasil


def tabel_perbandingan(hasil: dict[str, Ringkasan]) -> pd.DataFrame:
    """Susun hasil uji skenario menjadi tabel, satu baris per skenario.

    Angka dibiarkan mentah (pecahan dan rupiah) supaya mudah dites.
    Pemformatan untuk layar dilakukan di app.py.
    """
    baris = []
    for nama, ringkasan in hasil.items():
        baris.append(
            {
                "Skenario": nama,
                "Peluang balik modal": ringkasan.peluang_balik_modal,
                "Median bulan balik modal": ringkasan.median_bulan_balik_modal,
                "Kas akhir p50": ringkasan.kas_akhir_p50,
                "Kesimpulan": ringkasan.kesimpulan,
            }
        )
    return pd.DataFrame(baris)
