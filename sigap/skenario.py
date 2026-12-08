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
from sigap.model import AsumsiSimulasi, DataUsaha, HasilSimulasi, Ringkasan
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


def jalankan_skenario(data: DataUsaha, asumsi: AsumsiSimulasi, nama: str) -> HasilSimulasi:
    """Jalankan satu skenario uji (seed sama) dan kembalikan hasil mentahnya.

    Dipakai halaman uji skenario untuk menggambar grafik kipas skenario itu.
    nama "Normal" berarti tanpa perubahan.
    """
    if nama == "Normal":
        return jalankan_simulasi(data, asumsi)
    return jalankan_simulasi(data, replace(asumsi, **daftar_skenario(data)[nama]))


# ---------------------------------------------------------------------------
# Sensitivitas (bagian 8): faktor mana yang paling menentukan
# ---------------------------------------------------------------------------

PERUBAHAN_SENSITIVITAS = 0.2     # tiap faktor dinaikkan dan diturunkan 20%


def _peluang(data: DataUsaha, asumsi: AsumsiSimulasi) -> float:
    return ringkas(jalankan_simulasi(data, asumsi)).peluang_balik_modal


def sensitivitas(data: DataUsaha, asumsi: AsumsiSimulasi) -> pd.DataFrame:
    """Naikkan dan turunkan setiap faktor utama 20%, lalu catat peluang balik modal.

    Faktor: penjualan cabang, harga bahan baku, biaya bulanan, dan modal awal.
    Seed tetap sama, jadi perbedaan peluang murni karena faktor yang diubah.
    Hasilnya tabel urut dari faktor yang paling berpengaruh (rentang terbesar).
    """
    naik, turun = 1 + PERUBAHAN_SENSITIVITAS, 1 - PERUBAHAN_SENSITIVITAS
    semua_bahan = sorted({bahan for menu in data.menu for bahan in menu.resep_gram})

    def harga(pengali: float) -> dict[str, float]:
        return {bahan: pengali for bahan in semua_bahan}

    # Nama faktor -> (data dan asumsi saat naik 20%, data dan asumsi saat turun 20%)
    percobaan = {
        "Penjualan cabang": (
            (data, replace(asumsi, pengali_penjualan=naik)),
            (data, replace(asumsi, pengali_penjualan=turun)),
        ),
        "Harga bahan baku": (
            (data, replace(asumsi, pengali_harga=harga(naik))),
            (data, replace(asumsi, pengali_harga=harga(turun))),
        ),
        "Biaya bulanan": (
            (data, replace(asumsi, pengali_biaya_bulanan=naik)),
            (data, replace(asumsi, pengali_biaya_bulanan=turun)),
        ),
        "Modal awal": (
            (replace(data, modal_awal=data.modal_awal * naik), asumsi),
            (replace(data, modal_awal=data.modal_awal * turun), asumsi),
        ),
    }

    baris = []
    for nama, (saat_naik, saat_turun) in percobaan.items():
        peluang_naik = _peluang(*saat_naik)
        peluang_turun = _peluang(*saat_turun)
        if peluang_turun <= peluang_naik:       # arah buruk = arah yang menurunkan peluang
            arah_buruk, peluang_buruk, arah_baik, peluang_baik = "turun 20%", peluang_turun, "naik 20%", peluang_naik
        else:
            arah_buruk, peluang_buruk, arah_baik, peluang_baik = "naik 20%", peluang_naik, "turun 20%", peluang_turun
        baris.append(
            {
                "Faktor": nama,
                "Arah buruk": arah_buruk,
                "Peluang arah buruk": peluang_buruk,
                "Arah baik": arah_baik,
                "Peluang arah baik": peluang_baik,
                "Rentang": peluang_baik - peluang_buruk,
            }
        )
    return pd.DataFrame(baris).sort_values("Rentang", ascending=False, ignore_index=True)
