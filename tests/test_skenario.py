"""Tes uji skenario (spesifikasi bagian 8 dan bagian 9 nomor 7)."""

from sigap.analisis import ringkas
from sigap.data_loader import muat_data_contoh
from sigap.model import AsumsiSimulasi
from sigap.skenario import (
    cari_bahan_cabai,
    daftar_skenario,
    jalankan_skenario,
    jalankan_uji_skenario,
    sensitivitas,
    tabel_perbandingan,
)

# Skenario sedikit supaya tes cepat.
ASUMSI_TES = AsumsiSimulasi(n_skenario=2_000, n_bulan=24, seed=42)


def test_bahan_cabai_ditemukan_dari_resep():
    data = muat_data_contoh()
    assert cari_bahan_cabai(data) == ["cabai merah keriting", "cabai rawit merah"]


def test_daftar_skenario_berisi_tiga_skenario():
    data = muat_data_contoh()
    skenario = daftar_skenario(data)
    assert list(skenario) == ["Cabai naik 2x", "Penjualan turun 30%", "Biaya bulanan naik 15%"]
    assert skenario["Cabai naik 2x"]["pengali_harga"] == {
        "cabai merah keriting": 2.0,
        "cabai rawit merah": 2.0,
    }


def test_tanpa_cabai_skenario_cabai_tidak_muncul():
    data = muat_data_contoh()
    for menu in data.menu:
        menu.resep_gram = {b: g for b, g in menu.resep_gram.items() if "cabai" not in b}
    assert "Cabai naik 2x" not in daftar_skenario(data)


def test_skenario_buruk_tidak_menaikkan_peluang():
    # Bagian 9 nomor 7: kondisi yang diperburuk tidak boleh membuat peluang balik modal naik.
    hasil = jalankan_uji_skenario(muat_data_contoh(), ASUMSI_TES)
    normal = hasil["Normal"]
    for nama in ["Cabai naik 2x", "Penjualan turun 30%", "Biaya bulanan naik 15%"]:
        assert hasil[nama].peluang_balik_modal <= normal.peluang_balik_modal, nama
        assert hasil[nama].kas_akhir_p50 < normal.kas_akhir_p50, nama


def test_seed_sama_hasil_normal_sama():
    data = muat_data_contoh()
    pertama = jalankan_uji_skenario(data, ASUMSI_TES)["Normal"]
    kedua = jalankan_uji_skenario(data, ASUMSI_TES)["Normal"]
    assert pertama == kedua


def test_asumsi_asli_tidak_ikut_berubah():
    asumsi = AsumsiSimulasi(n_skenario=1_000, seed=7)
    jalankan_uji_skenario(muat_data_contoh(), asumsi)
    assert asumsi.pengali_harga == {}
    assert asumsi.pengali_penjualan == 1.0
    assert asumsi.pengali_biaya_bulanan == 1.0


def test_tabel_perbandingan():
    hasil = jalankan_uji_skenario(muat_data_contoh(), ASUMSI_TES)
    tabel = tabel_perbandingan(hasil)
    assert list(tabel["Skenario"]) == ["Normal", "Cabai naik 2x", "Penjualan turun 30%", "Biaya bulanan naik 15%"]
    assert list(tabel.columns) == [
        "Skenario",
        "Peluang balik modal",
        "Median bulan balik modal",
        "Kas akhir p50",
        "Kesimpulan",
    ]


def test_jalankan_skenario_sama_dengan_uji_skenario():
    """Grafik satu skenario harus cocok dengan angka di tabel uji skenario."""
    data = muat_data_contoh()
    ringkasan = jalankan_uji_skenario(data, ASUMSI_TES)
    for nama in ["Normal", "Cabai naik 2x", "Penjualan turun 30%"]:
        hasil = ringkas(jalankan_skenario(data, ASUMSI_TES, nama))
        assert hasil.peluang_balik_modal == ringkasan[nama].peluang_balik_modal


def test_sensitivitas_empat_faktor_urut_dari_paling_berpengaruh():
    tabel = sensitivitas(muat_data_contoh(), ASUMSI_TES)
    assert sorted(tabel["Faktor"]) == ["Biaya bulanan", "Harga bahan baku", "Modal awal", "Penjualan cabang"]
    assert list(tabel["Rentang"]) == sorted(tabel["Rentang"], reverse=True)
    assert (tabel["Peluang arah buruk"] <= tabel["Peluang arah baik"]).all()

    arah = tabel.set_index("Faktor")["Arah buruk"]
    assert arah["Penjualan cabang"] == "turun 20%"     # penjualan turun = peluang turun
    assert arah["Harga bahan baku"] == "naik 20%"
    assert arah["Biaya bulanan"] == "naik 20%"
    assert arah["Modal awal"] == "naik 20%"

