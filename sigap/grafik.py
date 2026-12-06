"""Grafik Plotly dan pemformatan angka untuk tampilan SIGAP."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from sigap.model import HasilSimulasi

JUTA = 1_000_000          # sumbu uang ditampilkan dalam Rp juta

# Warna mengikuti desain arah A "Kaca Langit" (lihat assets/gaya.css).
WARNA_GARIS = "#1559eb"                          # garis median dan batang histogram
WARNA_PITA_TERANG = "rgba(140, 182, 255, 0.32)"  # p5-p25 dan p75-p95
WARNA_PITA_GELAP = "rgba(47, 114, 255, 0.34)"    # p25-p75
WARNA_BALIK_MODAL = "#a8830f"                    # garis Rp0: emas, supaya menonjol tapi tidak terbaca "bahaya"
WARNA_TEKS_BALIK_MODAL = "#7d5f00"               # emas tua, supaya tulisan "balik modal" mudah dibaca
WARNA_BATANG = "#5b93ff"
WARNA_TEKS = "#4c5c75"
WARNA_JUDUL = "#0a1a42"
WARNA_GRID = "#e8edf5"
FONT = "Poppins, sans-serif"


# ---------------------------------------------------------------------------
# Format angka (gaya Indonesia: titik untuk ribuan, koma untuk desimal)
# ---------------------------------------------------------------------------

def format_rupiah(nilai: float) -> str:
    """Tulis rupiah dalam juta, contoh: 87000000 -> 'Rp87,0 juta', -11600000 -> '-Rp11,6 juta'."""
    juta = round(abs(nilai) / JUTA, 1)
    teks = f"{juta:,.1f}"                                        # '1,234.6' (gaya Inggris)
    teks = teks.replace(",", "#").replace(".", ",").replace("#", ".")   # '1.234,6'
    tanda = "-" if nilai < 0 and juta > 0 else ""                # hindari '-Rp0,0 juta'
    return f"{tanda}Rp{teks} juta"


def format_persen(peluang: float) -> str:
    """Tulis peluang (pecahan 0-1) sebagai persen satu desimal, dibulatkan ke bawah.

    Contoh: 0.898 -> '89,8%'. Dibulatkan ke bawah supaya 69,99% tidak tampil '70,0%'
    padahal kesimpulannya masih 'Pikir ulang'. Angka kecil 1e-9 menjaga 0,57 tetap '57,0%'.
    """
    persen = np.floor(peluang * 1000 + 1e-9) / 10
    return f"{persen:.1f}".replace(".", ",") + "%"


# ---------------------------------------------------------------------------
# Grafik
# ---------------------------------------------------------------------------

def _gaya_dasar(fig: go.Figure) -> None:
    """Gaya yang sama untuk semua grafik: latar transparan, font Poppins, garis bantu tipis."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=WARNA_TEKS),
        title_font=dict(family=FONT, color=WARNA_JUDUL, size=18),
    )
    fig.update_xaxes(gridcolor=WARNA_GRID, zeroline=False)
    fig.update_yaxes(gridcolor=WARNA_GRID, zeroline=False)


def _garis_persentil(pita: pd.DataFrame, kolom: str, nama: str, warna_isi: str | None) -> go.Scatter:
    """Satu garis persentil. Jika warna_isi ada, ruang di bawahnya sampai garis sebelumnya diwarnai."""
    return go.Scatter(
        x=pita["bulan"],
        y=pita[kolom] / JUTA,
        mode="lines",
        name=nama,
        line=dict(width=0),
        fill="tonexty" if warna_isi else None,
        fillcolor=warna_isi,
        hovertemplate="%{y:,.1f} juta<extra></extra>",
    )


def grafik_kipas(pita: pd.DataFrame) -> go.Figure:
    """Grafik kipas kas kumulatif: pita p5-p95 (terang), p25-p75 (gelap), dan garis median."""
    fig = go.Figure()
    # Urutan dari bawah ke atas; setiap pita diwarnai sampai garis sebelumnya ("tonexty").
    fig.add_trace(_garis_persentil(pita, "p5", "p5 (skenario buruk)", None))
    fig.add_trace(_garis_persentil(pita, "p25", "p25", WARNA_PITA_TERANG))
    fig.add_trace(_garis_persentil(pita, "p50", "p50 (median)", WARNA_PITA_GELAP))
    fig.add_trace(_garis_persentil(pita, "p75", "p75", WARNA_PITA_GELAP))
    fig.add_trace(_garis_persentil(pita, "p95", "p95 (skenario baik)", WARNA_PITA_TERANG))
    fig.data[2].line = dict(width=3, color=WARNA_GARIS)          # median: garis tebal

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_color=WARNA_BALIK_MODAL,
        annotation_text="balik modal",
        annotation_position="top left",               # di kiri atas garis, supaya tidak terpotong
        annotation_font_color=WARNA_TEKS_BALIK_MODAL,
    )
    fig.update_layout(
        title="Kas kumulatif per bulan<br><sup>Pita gelap: separuh skenario (p25-p75). "
              "Pita terang: 90% skenario (p5-p95).</sup>",
        xaxis_title="Bulan sejak cabang dibuka",
        yaxis_title="Kas kumulatif (Rp juta)",
        hovermode="x unified",
        showlegend=False,
        margin=dict(t=90),
    )
    _gaya_dasar(fig)
    return fig


def histogram_kas_akhir(hasil: HasilSimulasi) -> go.Figure:
    """Histogram kas di bulan terakhir dari seluruh skenario."""
    kas_akhir = hasil.kas[:, -1] / JUTA
    fig = go.Figure(
        go.Histogram(
            x=kas_akhir,
            nbinsx=40,
            marker_color=WARNA_BATANG,
            hovertemplate="Kas %{x} juta<br>%{y} skenario<extra></extra>",
        )
    )
    fig.add_vline(
        x=0,
        line_dash="dash",
        line_color=WARNA_BALIK_MODAL,
        annotation_text="balik modal",
        annotation_font_color=WARNA_TEKS_BALIK_MODAL,
    )
    fig.update_layout(
        title="Sebaran kas di bulan terakhir",
        xaxis_title="Kas kumulatif di bulan terakhir (Rp juta)",
        yaxis_title="Jumlah skenario",
        bargap=0.05,
    )
    _gaya_dasar(fig)
    return fig
