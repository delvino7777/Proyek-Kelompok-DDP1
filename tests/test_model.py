"""Tes dasar untuk dataclass di sigap/model.py."""

import numpy as np
import pandas as pd

from sigap.model import (
    AsumsiSimulasi,
    DataUsaha,
    HasilSimulasi,
    Menu,
    Ringkasan,
)


def test_asumsi_nilai_default():
    asumsi = AsumsiSimulasi()
    assert asumsi.faktor_min == 0.5
    assert asumsi.faktor_max == 0.9
    assert asumsi.n_skenario == 10_000
    assert asumsi.n_bulan == 24
    assert asumsi.seed == 42
    assert asumsi.pengali_harga == {}
    assert asumsi.pengali_penjualan == 1.0
    assert asumsi.pengali_biaya_bulanan == 1.0


def test_pengali_harga_tidak_dipakai_bersama():
    """Dua objek AsumsiSimulasi harus punya dict sendiri-sendiri."""
    a = AsumsiSimulasi()
    b = AsumsiSimulasi()
    a.pengali_harga["cabai"] = 2.0
    assert b.pengali_harga == {}


def test_buat_menu_dan_data_usaha():
    menu = Menu("ayam geprek", 20_000, 1_500, {"ayam": 120.0, "cabai": 30.0})
    data = DataUsaha(
        menu=[menu],
        penjualan_harian=pd.DataFrame(columns=["tanggal", "menu", "porsi"]),
        harga_bahan=pd.DataFrame(columns=["tanggal", "bahan", "harga_per_kg"]),
        modal_awal=60_000_000,
        biaya_bulanan=9_900_000,
    )
    assert data.menu[0].nama == "ayam geprek"
    assert data.menu[0].resep_gram["ayam"] == 120.0
    assert data.modal_awal == 60_000_000


def test_buat_hasil_dan_ringkasan():
    hasil = HasilSimulasi(kas=np.zeros((3, 4)), laba=np.zeros((3, 4)))
    assert hasil.kas.shape == (3, 4)

    ringkasan = Ringkasan(0.75, None, -1.0, 2.0, 3.0, "Layak", "contoh")
    assert ringkasan.median_bulan_balik_modal is None
    assert ringkasan.peluang_balik_modal == 0.75
