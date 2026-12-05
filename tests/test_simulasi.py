"""Tes untuk sigap/simulasi.py (bagian 9 nomor 1, 2, 3, ditambah beberapa tes pendukung)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sigap.data_loader import muat_data_contoh
from sigap.model import AsumsiSimulasi, DataUsaha, Menu
from sigap.simulasi import (
    _matriks_harga,
    _matriks_penjualan,
    _matriks_resep,
    _urutan_bahan,
    jalankan_simulasi,
    simulasikan_harga,
    simulasikan_porsi,
)

FOLDER_CONTOH = Path(__file__).parent.parent / "data" / "contoh"


def _buat_data(variasi: bool = False, n_bulan_harga: int = 1) -> DataUsaha:
    """Data kecil: 2 menu, 3 bahan, 14 hari penjualan.

    variasi=False -> porsi sama persis tiap hari dan harga tetap (tanpa ketidakpastian).
    variasi=True  -> porsi dan harga berbeda-beda, supaya pengacakan terlihat.
    """
    menu = [
        Menu("A", 20_000, 1_500, {"beras": 150.0, "cabai": 25.0}),
        Menu("B", 5_000, 500, {"gula": 20.0}),
    ]
    hari = pd.date_range("2026-09-01", periods=14)
    porsi_a = [50 + (3 * i % 17) if variasi else 50 for i in range(14)]
    porsi_b = [30 + (5 * i % 11) if variasi else 30 for i in range(14)]
    penjualan = pd.DataFrame(
        {
            "tanggal": list(hari) * 2,
            "menu": ["A"] * 14 + ["B"] * 14,
            "porsi": porsi_a + porsi_b,
        }
    )
    baris_harga = []
    for i, bulan in enumerate(pd.date_range("2026-01-01", periods=n_bulan_harga, freq="MS")):
        naik = 1 + (0.1 * i if variasi else 0)
        for nama, harga in {"beras": 15_000, "cabai": 60_000, "gula": 16_000}.items():
            baris_harga.append({"tanggal": bulan, "bahan": nama, "harga_per_kg": harga * naik})
    return DataUsaha(
        menu=menu,
        penjualan_harian=penjualan,
        harga_bahan=pd.DataFrame(baris_harga),
        modal_awal=45_000_000,
        biaya_bulanan=9_000_000,
    )


def _asumsi(**ganti) -> AsumsiSimulasi:
    dasar = dict(faktor_min=0.5, faktor_max=0.9, n_skenario=200, n_bulan=6, seed=1)
    return AsumsiSimulasi(**{**dasar, **ganti})


# ---------------------------------------------------------------------------
# Bagian 9 nomor 1: hitungan deterministik
# ---------------------------------------------------------------------------

def test_laba_sama_dengan_hitungan_manual():
    data = _buat_data()
    hasil = jalankan_simulasi(data, _asumsi(faktor_min=0.7, faktor_max=0.7))

    # Hitungan manual rumus 5.2 (faktor 0,7; harga: beras 15.000, cabai 60.000, gula 16.000):
    #   biaya bahan A = 0,150*15000 + 0,025*60000 = 3.750 -> margin A = 20000-3750-1500 = 14.750
    #   biaya bahan B = 0,020*16000 = 320              -> margin B =  5000-320-500   =  4.180
    #   porsi sebulan: A = 30*50*0,7 = 1.050 ; B = 30*30*0,7 = 630
    #   laba = 1050*14750 + 630*4180 - 9.000.000 = 9.120.900
    laba_manual = 1050 * 14_750 + 630 * 4_180 - 9_000_000
    assert laba_manual == 9_120_900
    assert hasil.laba == pytest.approx(laba_manual)           # semua skenario dan bulan
    assert hasil.kas[0, 0] == pytest.approx(-45_000_000 + laba_manual)
    assert hasil.kas[0, 5] == pytest.approx(-45_000_000 + 6 * laba_manual)


# ---------------------------------------------------------------------------
# Bagian 9 nomor 2: shape array
# ---------------------------------------------------------------------------

def test_bentuk_array():
    data = _buat_data(variasi=True, n_bulan_harga=3)
    asumsi = _asumsi(n_skenario=50, n_bulan=7)
    rng = np.random.default_rng(0)
    assert simulasikan_porsi(data, asumsi, rng).shape == (50, 7, 2)   # (N, B, M)
    assert simulasikan_harga(data, asumsi, rng).shape == (50, 7, 3)   # (N, B, K)
    hasil = jalankan_simulasi(data, asumsi)
    assert hasil.laba.shape == (50, 7)
    assert hasil.kas.shape == (50, 7)


# ---------------------------------------------------------------------------
# Bagian 9 nomor 3: seed
# ---------------------------------------------------------------------------

def test_seed_sama_hasil_identik():
    data = _buat_data(variasi=True, n_bulan_harga=3)
    hasil1 = jalankan_simulasi(data, _asumsi(seed=7))
    hasil2 = jalankan_simulasi(data, _asumsi(seed=7))
    assert np.array_equal(hasil1.kas, hasil2.kas)
    assert np.array_equal(hasil1.laba, hasil2.laba)


def test_seed_berbeda_hasil_berbeda():
    data = _buat_data(variasi=True, n_bulan_harga=3)
    hasil1 = jalankan_simulasi(data, _asumsi(seed=7))
    hasil2 = jalankan_simulasi(data, _asumsi(seed=8))
    assert not np.array_equal(hasil1.kas, hasil2.kas)


# ---------------------------------------------------------------------------
# Tes pendukung: sifat model
# ---------------------------------------------------------------------------

def test_faktor_tetap_dalam_satu_skenario_dan_dalam_rentang():
    data = _buat_data()                         # porsi A = 50 tiap hari -> sebulan 1.500 x faktor
    porsi = simulasikan_porsi(data, _asumsi(n_skenario=300), np.random.default_rng(0))
    faktor = porsi[:, :, 0] / 1500              # (N, B)
    assert np.allclose(faktor, faktor[:, :1])   # sama di semua bulan dalam satu skenario
    assert faktor.min() >= 0.5 and faktor.max() <= 0.9
    assert faktor[:, 0].std() > 0.05            # tetapi berbeda antarskenario


def test_pengali_penjualan_menggandakan_porsi_tepat():
    data = _buat_data(variasi=True)
    biasa = simulasikan_porsi(data, _asumsi(), np.random.default_rng(3))
    ganda = simulasikan_porsi(data, _asumsi(pengali_penjualan=2.0), np.random.default_rng(3))
    assert ganda == pytest.approx(2 * biasa)    # urutan angka acak tidak berubah


def test_pengali_harga_hanya_mengubah_bahan_yang_dipilih():
    data = _buat_data(variasi=True, n_bulan_harga=3)
    biasa = simulasikan_harga(data, _asumsi(), np.random.default_rng(3))
    naik = simulasikan_harga(data, _asumsi(pengali_harga={"cabai": 2.0}), np.random.default_rng(3))
    bahan = _urutan_bahan(data)                 # ['beras', 'cabai', 'gula']
    nomor_cabai = bahan.index("cabai")
    assert naik[:, :, nomor_cabai] == pytest.approx(2 * biasa[:, :, nomor_cabai])
    lain = [i for i in range(len(bahan)) if i != nomor_cabai]
    assert np.array_equal(naik[:, :, lain], biasa[:, :, lain])


def test_pengali_harga_bahan_tidak_dikenal_ditolak():
    data = _buat_data()
    with pytest.raises(ValueError, match="Bahan 'cabe' pada pengali_harga tidak dipakai"):
        simulasikan_harga(data, _asumsi(pengali_harga={"cabe": 2.0}), np.random.default_rng(0))


def test_pengali_biaya_bulanan():
    data = _buat_data(variasi=True)
    biasa = jalankan_simulasi(data, _asumsi())
    mahal = jalankan_simulasi(data, _asumsi(pengali_biaya_bulanan=1.5))
    assert (biasa.laba - mahal.laba) == pytest.approx(0.5 * 9_000_000)


def test_kas_adalah_modal_negatif_ditambah_laba_kumulatif():
    data = _buat_data(variasi=True, n_bulan_harga=3)
    hasil = jalankan_simulasi(data, _asumsi())
    assert hasil.kas == pytest.approx(-45_000_000 + np.cumsum(hasil.laba, axis=1))


# ---------------------------------------------------------------------------
# Tes fungsi bantu
# ---------------------------------------------------------------------------

def test_urutan_bahan_urut_abjad():
    assert _urutan_bahan(_buat_data()) == ["beras", "cabai", "gula"]


def test_matriks_resep_dalam_kilogram():
    data = _buat_data()
    resep = _matriks_resep(data, _urutan_bahan(data))
    assert resep.shape == (2, 3)
    assert resep[0] == pytest.approx([0.150, 0.025, 0.0])   # menu A: beras, cabai, gula
    assert resep[1] == pytest.approx([0.0, 0.0, 0.020])     # menu B


def test_matriks_penjualan_menu_tanpa_baris_dianggap_nol():
    data = _buat_data()
    data.penjualan_harian = data.penjualan_harian.iloc[:-1]   # hapus satu baris terakhir (menu B, hari ke-14)
    matriks = _matriks_penjualan(data)
    assert matriks.shape == (14, 2)
    assert matriks[-1].tolist() == [50.0, 0.0]


def test_matriks_harga_hanya_12_bulan_terakhir():
    data = _buat_data(variasi=True, n_bulan_harga=14)
    matriks = _matriks_harga(data, _urutan_bahan(data))
    assert matriks.shape == (12, 3)
    assert matriks[0, 0] == pytest.approx(15_000 * 1.2)       # bulan ke-3 (i = 2 -> naik 20%)


def test_matriks_harga_bolong_ditolak():
    data = _buat_data(n_bulan_harga=2)
    data.harga_bahan = data.harga_bahan.iloc[:-1]             # hapus harga gula bulan terakhir
    with pytest.raises(ValueError, match="tidak lengkap"):
        _matriks_harga(data, _urutan_bahan(data))


# ---------------------------------------------------------------------------
# Data contoh: bandingkan dengan hitungan manual bagian 5.9
# ---------------------------------------------------------------------------

def test_data_contoh_cocok_dengan_contoh_manual_5_9():
    data = muat_data_contoh(str(FOLDER_CONTOH))
    # Samakan syarat 5.9: harga bahan tetap di bulan terakhir, faktor tetap.
    bulan_akhir = data.harga_bahan["tanggal"].max()
    data.harga_bahan = data.harga_bahan[data.harga_bahan["tanggal"] == bulan_akhir]

    laba = {}
    for faktor in (0.5, 0.7, 0.9):
        asumsi = AsumsiSimulasi(faktor_min=faktor, faktor_max=faktor, n_skenario=4000, n_bulan=24, seed=42)
        laba[faktor] = jalankan_simulasi(data, asumsi).laba.mean()

    # Angka di spesifikasi 5.9: Rp0,8 juta; Rp5,1 juta; Rp9,4 juta per bulan.
    assert laba[0.5] == pytest.approx(0.8e6, abs=0.15e6)
    assert laba[0.7] == pytest.approx(5.1e6, rel=0.03)
    assert laba[0.9] == pytest.approx(9.4e6, rel=0.02)
