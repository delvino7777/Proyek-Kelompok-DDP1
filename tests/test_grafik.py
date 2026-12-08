"""Tes untuk sigap/grafik.py."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest

from sigap.analisis import pita_kas
from sigap.grafik import (
    WARNA_BATANG_RUGI,
    WARNA_BATANG_UNTUNG,
    format_persen,
    format_rupiah,
    grafik_kipas,
    grafik_penjualan,
    histogram_kas_akhir,
    label_juta,
    langkah_rapi,
)
from sigap.model import HasilSimulasi


def _hasil_dari_kas(kas) -> HasilSimulasi:
    kas = np.array(kas, dtype=float)
    return HasilSimulasi(kas=kas, laba=np.zeros_like(kas))


# ---------------------------------------------------------------------------
# Format angka
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "nilai, teks",
    [
        (87_000_000, "Rp87,0 juta"),
        (60_000_000, "Rp60,0 juta"),
        (-11_600_000, "-Rp11,6 juta"),
        (0, "Rp0,0 juta"),
        (-40_000, "Rp0,0 juta"),                 # pembulatan ke 0,0: tanpa tanda minus
        (1_234_567_890, "Rp1.234,6 juta"),        # titik untuk ribuan, koma untuk desimal
        (9_900_000, "Rp9,9 juta"),
    ],
)
def test_format_rupiah(nilai, teks):
    assert format_rupiah(nilai) == teks


@pytest.mark.parametrize(
    "peluang, teks",
    [
        (0.898, "89,8%"),
        (1.0, "100,0%"),
        (0.0, "0,0%"),
        (0.57, "57,0%"),                          # 0,57 * 1000 = 569,99999... tetap harus 57,0%
        (0.6999, "69,9%"),                        # dibulatkan ke bawah, bukan '70,0%'
        (0.40, "40,0%"),
    ],
)
def test_format_persen(peluang, teks):
    assert format_persen(peluang) == teks


# ---------------------------------------------------------------------------
# Grafik kipas
# ---------------------------------------------------------------------------

def _pita_contoh() -> pd.DataFrame:
    kas = [[1e6, 10e6], [2e6, 20e6], [3e6, 30e6], [4e6, 40e6], [5e6, 50e6]]
    return pita_kas(_hasil_dari_kas(kas))


def test_grafik_kipas_isi_dan_garis_balik_modal():
    pita = _pita_contoh()
    fig = grafik_kipas(pita)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) == 5                                         # p5, p25, p50, p75, p95
    assert list(fig.data[2].x) == [1, 2]
    assert list(fig.data[2].y) == pytest.approx(pita["p50"] / 1e6)    # median, dalam Rp juta
    assert list(fig.data[0].y) == pytest.approx(pita["p5"] / 1e6)
    assert list(fig.data[4].y) == pytest.approx(pita["p95"] / 1e6)
    assert fig.data[0].fill is None                                   # garis paling bawah tidak diisi
    assert all(trace.fill == "tonexty" for trace in fig.data[1:])     # pita diisi sampai garis sebelumnya

    garis_nol = [s for s in fig.layout.shapes if s.y0 == 0 and s.y1 == 0]
    assert len(garis_nol) == 1
    assert garis_nol[0].line.dash == "dash"
    assert any(a.text == "balik modal" for a in fig.layout.annotations)
    assert "Rp juta" in fig.layout.yaxis.title.text


# ---------------------------------------------------------------------------
# Histogram
# ---------------------------------------------------------------------------

def test_histogram_kas_akhir_isi_dan_garis_balik_modal():
    hasil = _hasil_dari_kas([[-5e6, 2e6], [-4e6, 8e6], [-3e6, -1e6]])   # kas akhir: 2, 8, -1 juta
    fig = histogram_kas_akhir(hasil)
    batang = fig.data[0]
    assert batang.type == "bar"
    assert sum(batang.y) == 3                                         # semua skenario terhitung
    # Rp0 selalu menjadi batas kelompok: batang rugi abu, batang untung biru, tidak ada campuran.
    for tengah, warna in zip(batang.x, batang.marker.color):
        assert warna == (WARNA_BATANG_RUGI if tengah < 0 else WARNA_BATANG_UNTUNG)
    assert batang.y[0] == 1 and batang.x[0] < 0                       # satu skenario rugi

    garis_nol = [s for s in fig.layout.shapes if s.x0 == 0 and s.x1 == 0]
    assert len(garis_nol) == 1
    teks = [a.text for a in fig.layout.annotations]
    assert "Rp0" in teks and "Tengah" in teks
    assert fig.layout.xaxis.title.text == "Kas di bulan terakhir (Rp juta)"


# ---------------------------------------------------------------------------
# Label dan jarak garis sumbu
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "juta, teks",
    [
        (50, "Rp50 jt"),
        (-60, "−Rp60 jt"),                       # tanda minus tipografi, bukan tanda hubung
        (0, "Rp0"),
        (0.4, "Rp0"),
        (1250, "Rp1.250 jt"),
    ],
)
def test_label_juta(juta, teks):
    assert label_juta(juta) == teks


@pytest.mark.parametrize(
    "rentang, maks_garis, langkah",
    [
        (5, 6, 1),
        (100, 6, 20),
        (300, 6, 50),
        (9, 24, 1),
        (250, 24, 20),
    ],
)
def test_langkah_rapi(rentang, maks_garis, langkah):
    assert langkah_rapi(rentang, maks_garis) == langkah
    assert rentang / langkah <= maks_garis


# ---------------------------------------------------------------------------
# Grafik kipas lengkap (halaman hasil dan uji skenario)
# ---------------------------------------------------------------------------

def test_grafik_kipas_mulai_dari_minus_modal_dengan_penanda_dan_pembanding():
    pita = _pita_contoh()
    fig = grafik_kipas(pita, modal_awal=60e6, bulan_balik=1.5, pembanding=pita)
    for trace in fig.data[:5]:                                        # kelima garis persentil
        assert trace.x[0] == 0 and trace.y[0] == pytest.approx(-60)  # bulan 0 = minus modal awal
    pembanding, penanda = fig.data[5], fig.data[6]
    assert pembanding.line.dash == "dot"
    assert list(pembanding.y) == pytest.approx([-60, 3, 30])
    assert penanda.mode == "markers"
    assert list(penanda.x) == [1.5] and list(penanda.y) == [0]


def test_grafik_penjualan_garis_dan_rata_rata():
    porsi = pd.Series([100, 120, 110], index=["2026-09-01", "2026-09-02", "2026-09-03"])
    fig = grafik_penjualan(porsi)
    assert list(fig.data[0].y) == [100, 120, 110]
    rata = [s for s in fig.layout.shapes if s.y0 == s.y1]
    assert len(rata) == 1 and rata[0].y0 == pytest.approx(110)
