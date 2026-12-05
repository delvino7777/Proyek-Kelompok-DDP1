"""Perbandingan hasil simulasi dengan contoh hitungan manual bagian 5.9 (jalankan dari folder utama)."""
import time
import numpy as np
from sigap.data_loader import muat_data_contoh
from sigap.model import AsumsiSimulasi
from sigap.simulasi import jalankan_simulasi


def bulan_balik_modal(kas):
    """Bulan (1..B) pertama kas >= 0 per skenario; NaN jika tidak pernah."""
    sudah = kas >= 0
    bulan = sudah.argmax(axis=1) + 1
    return np.where(sudah.any(axis=1), bulan, np.nan)


data = muat_data_contoh()

print("== A. Samakan syarat 5.9: harga tetap di bulan terakhir, faktor tetap ==")
data_tetap = muat_data_contoh()
data_tetap.harga_bahan = data_tetap.harga_bahan[data_tetap.harga_bahan["tanggal"] == data_tetap.harga_bahan["tanggal"].max()]
for faktor, acuan in [(0.5, "0,8 jt"), (0.7, "5,1 jt"), (0.9, "9,4 jt")]:
    asumsi = AsumsiSimulasi(faktor_min=faktor, faktor_max=faktor, n_skenario=10_000)
    hasil = jalankan_simulasi(data_tetap, asumsi)
    bulan = bulan_balik_modal(hasil.kas)
    median = np.nanmedian(bulan) if (~np.isnan(bulan)).any() else None
    print(f"faktor {faktor}: laba rata-rata/bulan Rp{hasil.laba.mean()/1e6:.2f} jt (acuan {acuan}); "
          f"median bulan balik modal: {median}; peluang balik modal {np.mean(~np.isnan(bulan)):.0%}")

print("\n== B. Kondisi normal (harga diacak 12 bulan), 10.000 skenario x 24 bulan ==")
for nama, kw in [("faktor 0,5-0,9 (normal)", {}), ("faktor tetap 0,7", dict(faktor_min=0.7, faktor_max=0.7))]:
    mulai = time.perf_counter()
    hasil = jalankan_simulasi(data, AsumsiSimulasi(**kw))
    detik = time.perf_counter() - mulai
    bulan = bulan_balik_modal(hasil.kas)
    print(f"{nama}: {detik:.2f} detik | peluang {np.mean(~np.isnan(bulan)):.0%} | "
          f"median bulan {np.nanmedian(bulan):.0f} | kas akhir p50 Rp{np.percentile(hasil.kas[:, -1], 50)/1e6:.0f} jt")

print("\n== C. Uji skenario (seed sama) ==")
bahan = "cabai rawit merah"
for nama, kw in [("cabai rawit merah x2", dict(pengali_harga={bahan: 2.0})), ("penjualan -30%", dict(pengali_penjualan=0.7))]:
    hasil = jalankan_simulasi(data, AsumsiSimulasi(**kw))
    bulan = bulan_balik_modal(hasil.kas)
    print(f"{nama}: peluang {np.mean(~np.isnan(bulan)):.0%} | median bulan {np.nanmedian(bulan):.0f} | "
          f"kas akhir p50 Rp{np.percentile(hasil.kas[:, -1], 50)/1e6:.0f} jt")
