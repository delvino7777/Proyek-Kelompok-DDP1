"""Tes untuk sigap/grafik.py."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest

from sigap.analisis import pita_kas
from sigap.grafik import format_persen, format_rupiah, grafik_kipas, histogram_kas_akhir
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
    hasil = _hasil_dari_kas([[-5e6, 2e6], [-4e6, 8e6], [-3e6, -1e6]])
    fig = histogram_kas_akhir(hasil)
    assert fig.data[0].type == "histogram"
    assert list(fig.data[0].x) == pytest.approx([2, 8, -1])           # kas bulan terakhir, Rp juta
    garis_nol = [s for s in fig.layout.shapes if s.x0 == 0 and s.x1 == 0]
    assert len(garis_nol) == 1
    assert any(a.text == "balik modal" for a in fig.layout.annotations)
    assert "Rp juta" in fig.layout.xaxis.title.text
