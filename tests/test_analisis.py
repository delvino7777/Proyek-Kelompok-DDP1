"""Tes untuk sigap/analisis.py (bagian 9 nomor 4 dan 5, ditambah tes pendukung)."""

from pathlib import Path

import numpy as np
import pytest

from sigap.analisis import (
    contoh_garis_kas,
    hitung_bulan_balik_modal,
    pita_kas,
    ringkas,
    ringkasan_data_usaha,
    tentukan_kesimpulan,
)
from sigap.data_loader import muat_data_contoh
from sigap.model import AsumsiSimulasi, HasilSimulasi
from sigap.simulasi import jalankan_simulasi

FOLDER_CONTOH = Path(__file__).parent.parent / "data" / "contoh"


def _hasil_dari_kas(kas) -> HasilSimulasi:
    """Bungkus array kas buatan tangan menjadi HasilSimulasi (laba tidak dipakai di analisis)."""
    kas = np.array(kas, dtype=float)
    return HasilSimulasi(kas=kas, laba=np.zeros_like(kas))


# ---------------------------------------------------------------------------
# Bagian 9 nomor 4: kesimpulan
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "peluang, label",
    [
        (0.75, "Layak"),
        (0.55, "Pikir ulang"),
        (0.20, "Belum layak"),
        # batas-batas ambang
        (0.70, "Layak"),
        (0.6999, "Pikir ulang"),
        (0.40, "Pikir ulang"),
        (0.3999, "Belum layak"),
        (1.0, "Layak"),
        (0.0, "Belum layak"),
    ],
)
def test_tentukan_kesimpulan(peluang, label):
    assert tentukan_kesimpulan(peluang) == label


# ---------------------------------------------------------------------------
# Bagian 9 nomor 5: bulan balik modal
# ---------------------------------------------------------------------------

def test_bulan_balik_modal_contoh_buatan_tangan():
    kas = np.array([[-10, -5, 2, 8]], dtype=float)
    assert hitung_bulan_balik_modal(kas).tolist() == [3]


def test_bulan_balik_modal_beberapa_skenario_sekaligus():
    kas = np.array(
        [
            [-10, -5, 2, 8],     # balik modal di bulan 3
            [-10, -8, -6, -4],   # tidak pernah
            [5, 6, 7, 8],        # sudah positif sejak bulan 1
        ],
        dtype=float,
    )
    hasil = hitung_bulan_balik_modal(kas)
    assert hasil[0] == 3
    assert np.isnan(hasil[1])
    assert hasil[2] == 1


def test_bulan_balik_modal_yang_dihitung_adalah_yang_pertama():
    kas = np.array([[-10, 2, -1, 5]], dtype=float)    # positif di bulan 2, turun, positif lagi
    assert hitung_bulan_balik_modal(kas).tolist() == [2]


def test_kas_tepat_nol_dianggap_balik_modal():
    kas = np.array([[-5, 0, 3]], dtype=float)
    assert hitung_bulan_balik_modal(kas).tolist() == [2]


# ---------------------------------------------------------------------------
# ringkas
# ---------------------------------------------------------------------------

def test_ringkas_hitungan_manual():
    hasil = _hasil_dari_kas(
        [
            [-10, -5, 2],     # balik modal bulan 3
            [-10, 1, 5],      # bulan 2
            [-10, -8, -6],    # tidak pernah
            [3, 4, 5],        # bulan 1
        ]
    )
    ringkasan = ringkas(hasil)
    assert ringkasan.peluang_balik_modal == 0.75                  # 3 dari 4 skenario
    assert ringkasan.median_bulan_balik_modal == 2.0              # median dari [3, 2, 1]
    # kas akhir = [2, 5, -6, 5] -> urut [-6, 2, 5, 5]
    assert ringkasan.kas_akhir_p5 == pytest.approx(-4.8)
    assert ringkasan.kas_akhir_p50 == pytest.approx(3.5)
    assert ringkasan.kas_akhir_p95 == pytest.approx(5.0)
    assert ringkasan.kesimpulan == "Layak"
    assert ringkasan.penjelasan == (
        "Dalam 75% skenario cabang balik modal dalam 3 bulan, umumnya (median) di bulan ke-2."
    )


def test_ringkas_tidak_ada_yang_balik_modal():
    ringkasan = ringkas(_hasil_dari_kas([[-10, -8, -6], [-9, -7, -5]]))
    assert ringkasan.peluang_balik_modal == 0.0
    assert ringkasan.median_bulan_balik_modal is None
    assert ringkasan.kesimpulan == "Belum layak"
    assert ringkasan.penjelasan == "Tidak ada skenario yang balik modal dalam 3 bulan."


def test_ringkas_median_setengah_bulan():
    ringkasan = ringkas(_hasil_dari_kas([[1, 2, 3], [-1, 1, 2]]))   # bulan 1 dan bulan 2
    assert ringkasan.median_bulan_balik_modal == 1.5
    assert "bulan ke-1,5." in ringkasan.penjelasan
    assert "100%" in ringkasan.penjelasan


def test_persen_dibulatkan_ke_bawah_dan_konsisten_dengan_ambang():
    # 6.999 dari 10.000 skenario balik modal -> 69,99%: kesimpulan "Pikir ulang", tertulis 69%.
    kas = np.full((10_000, 1), -1.0)
    kas[:6_999] = 1.0
    ringkasan = ringkas(_hasil_dari_kas(kas))
    assert ringkasan.kesimpulan == "Pikir ulang"
    assert "69%" in ringkasan.penjelasan

    # 57 dari 100 -> 0,57 * 100 = 56,99999... di komputer, tetap harus tertulis 57%.
    kas = np.full((100, 1), -1.0)
    kas[:57] = 1.0
    assert "57%" in ringkas(_hasil_dari_kas(kas)).penjelasan


# ---------------------------------------------------------------------------
# pita_kas
# ---------------------------------------------------------------------------

def test_pita_kas_nilai_manual():
    kas = [[1, 10], [2, 20], [3, 30], [4, 40], [5, 50]]
    pita = pita_kas(_hasil_dari_kas(kas))
    assert list(pita.columns) == ["bulan", "p5", "p25", "p50", "p75", "p95"]
    assert pita["bulan"].tolist() == [1, 2]
    assert pita.loc[0, ["p5", "p25", "p50", "p75", "p95"]].tolist() == pytest.approx([1.2, 2, 3, 4, 4.8])
    assert pita.loc[1, ["p5", "p25", "p50", "p75", "p95"]].tolist() == pytest.approx([12, 20, 30, 40, 48])


def test_pita_kas_bentuk_dan_urutan_persentil():
    kas = np.random.default_rng(0).normal(size=(200, 5))
    pita = pita_kas(_hasil_dari_kas(kas))
    assert pita.shape == (5, 6)                       # 5 bulan, 6 kolom
    assert pita["bulan"].tolist() == [1, 2, 3, 4, 5]
    assert (pita["p5"] <= pita["p25"]).all()
    assert (pita["p25"] <= pita["p50"]).all()
    assert (pita["p50"] <= pita["p75"]).all()
    assert (pita["p75"] <= pita["p95"]).all()


# ---------------------------------------------------------------------------
# Data contoh: kisaran tabel acuan bagian 5.10
# ---------------------------------------------------------------------------

def test_data_contoh_normal_dalam_kisaran_acuan_5_10():
    data = muat_data_contoh(str(FOLDER_CONTOH))
    ringkasan = ringkas(jalankan_simulasi(data, AsumsiSimulasi(n_skenario=5_000)))
    assert ringkasan.peluang_balik_modal == pytest.approx(0.90, abs=0.06)     # acuan: sekitar 90%
    assert ringkasan.median_bulan_balik_modal == pytest.approx(10, abs=1.5)   # acuan: sekitar 10
    assert ringkasan.kas_akhir_p50 == pytest.approx(84e6, abs=10e6)           # acuan: sekitar Rp84 juta
    assert ringkasan.kesimpulan == "Layak"


def test_data_contoh_penjualan_turun_30_persen_belum_layak():
    data = muat_data_contoh(str(FOLDER_CONTOH))
    asumsi = AsumsiSimulasi(n_skenario=5_000, pengali_penjualan=0.7)
    ringkasan = ringkas(jalankan_simulasi(data, asumsi))
    assert ringkasan.peluang_balik_modal == pytest.approx(0.33, abs=0.06)     # acuan: sekitar 33%
    assert ringkasan.kesimpulan == "Belum layak"



# ---------------------------------------------------------------------------
# Untuk tampilan: ringkasan data outlet dan contoh garis kas
# ---------------------------------------------------------------------------

def test_ringkasan_data_usaha_data_contoh():
    data = muat_data_contoh(str(FOLDER_CONTOH))
    r = ringkasan_data_usaha(data)
    assert r["n_hari"] == 60
    assert r["n_menu"] == len(data.menu) == 3
    assert r["porsi_terendah"] <= r["rata_porsi"] <= r["porsi_tertinggi"]
    assert r["porsi_per_hari"].sum() == data.penjualan_harian["porsi"].sum()

    tabel = r["tabel_menu"]
    assert list(tabel["Menu"]) == [menu.nama for menu in data.menu]
    laba = tabel["Harga jual"] - tabel["Biaya bahan"] - tabel["Biaya lain"]
    assert list(tabel["Laba per porsi"]) == pytest.approx(list(laba))
    assert r["laba_kotor_per_bulan"] == pytest.approx((laba * tabel["Terjual per hari"]).sum() * 30)


def test_contoh_garis_kas_sebanding_dengan_peluang():
    # 8 dari 10 skenario balik modal, jadi 4 dari 5 garis contoh juga balik modal.
    hasil = _hasil_dari_kas([[-5, 1]] * 8 + [[-5, -1]] * 2)
    kas, balik = contoh_garis_kas(hasil, jumlah=5)
    assert kas.shape == (5, 2)
    assert balik.sum() == 4
    assert list(balik) == list((kas >= 0).any(axis=1))


def test_contoh_garis_kas_tidak_melebihi_jumlah_skenario():
    hasil = _hasil_dari_kas([[-5, 1], [-5, -1], [-5, 2]])
    kas, balik = contoh_garis_kas(hasil, jumlah=30)
    assert len(kas) == len(balik) == 3

