"""Grafik Plotly dan pemformatan angka untuk tampilan SIGAP."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from sigap.model import HasilSimulasi

JUTA = 1_000_000          # sumbu uang ditampilkan dalam Rp juta

# Warna mengikuti desain E "Langit Presisi" (lihat assets/gaya.css).
WARNA_GARIS = "#1559eb"                          # garis skenario tengah (median)
WARNA_PITA_LUAR = "rgba(21, 89, 235, 0.10)"      # p5-p25 dan p75-p95: 9 dari 10 skenario
WARNA_PITA_DALAM = "rgba(21, 89, 235, 0.26)"     # p25-p75: separuh skenario
WARNA_BALIK_MODAL = "#BC9313"                    # garis Rp0: emas, menonjol tapi tidak terbaca "bahaya"
WARNA_TEKS_BALIK_MODAL = "#7d5f00"               # emas tua, supaya tulisan mudah dibaca
WARNA_PEMBANDING = "#0A1A42"                     # garis titik-titik kondisi normal
WARNA_BATANG_UNTUNG = "#5B8DEF"                  # batang histogram, kas akhir >= 0
WARNA_BATANG_RUGI = "#C9D1DC"                    # batang histogram, kas akhir < 0
WARNA_PENJUALAN = "#2f5b85"
WARNA_TEKS = "#4c5c75"
WARNA_JUDUL = "#0a1a42"
WARNA_GRID = "rgba(10, 26, 66, 0.07)"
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


def label_juta(juta: float) -> str:
    """Label sumbu dalam juta: 50 -> 'Rp50 jt', -60 -> '−Rp60 jt', 0 -> 'Rp0'."""
    if round(juta) == 0:
        return "Rp0"
    tanda = "−" if juta < 0 else ""
    return f"{tanda}Rp{abs(round(juta)):,}".replace(",", ".") + " jt"


def langkah_rapi(rentang: float, maks_garis: int = 6) -> float:
    """Jarak antar-garis sumbu yang rapi (10, 20, 25, 50, 100, ...) supaya garisnya tidak terlalu banyak."""
    for pangkat in range(0, 7):                  # 1, 10, 100, ... juta
        for dasar in [1, 2, 2.5, 5]:
            langkah = dasar * 10**pangkat
            if rentang / langkah <= maks_garis:
                return langkah
    return 10**7


def _sumbu_rupiah(nilai_min: float, nilai_maks: float) -> tuple[list[float], list[str]]:
    """Posisi dan label garis sumbu uang (dalam juta), selalu termasuk Rp0."""
    langkah = langkah_rapi(max(nilai_maks, 0) - min(nilai_min, 0))
    bawah = np.floor(min(nilai_min, 0) / langkah) * langkah
    atas = np.ceil(max(nilai_maks, 0) / langkah) * langkah
    posisi = list(np.arange(bawah, atas + langkah / 2, langkah))
    return posisi, [label_juta(p) for p in posisi]


def _sumbu_bulan(n_bulan: int) -> tuple[list[int], list[str]]:
    """Garis sumbu bulan: 0, 6, 12, 18, 24 (per 3 bulan jika jangka waktunya 12)."""
    langkah = 3 if n_bulan <= 12 else 6
    posisi = list(range(0, n_bulan + 1, langkah))
    label = [str(b) for b in posisi]
    label[-1] = f"{posisi[-1]} bulan"
    return posisi, label


# ---------------------------------------------------------------------------
# Gaya bersama
# ---------------------------------------------------------------------------

def _gaya_dasar(fig: go.Figure, tinggi: int = 420) -> None:
    """Gaya yang sama untuk semua grafik: latar transparan, font Poppins, garis bantu tipis."""
    fig.update_layout(
        height=tinggi,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=WARNA_TEKS, size=12),
        title_font=dict(family=FONT, color=WARNA_JUDUL, size=16),
        margin=dict(l=8, r=28, t=16, b=8),
        separators=",.",                         # desimal koma, ribuan titik
        hoverlabel=dict(font_family=FONT, bgcolor="#ffffff", bordercolor="#E3E6EB", font_color=WARNA_JUDUL),
        showlegend=False,
    )
    fig.update_xaxes(gridcolor=WARNA_GRID, zeroline=False, showline=False, ticks="", fixedrange=True, automargin=True)
    fig.update_yaxes(gridcolor=WARNA_GRID, zeroline=False, showline=False, ticks="", fixedrange=True, automargin=True)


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
        customdata=[format_rupiah(v) for v in pita[kolom]],
        hovertemplate=f"{nama}: %{{customdata}}<extra></extra>",
    )


# ---------------------------------------------------------------------------
# Grafik
# ---------------------------------------------------------------------------

def grafik_kipas(
    pita: pd.DataFrame,
    modal_awal: float | None = None,
    bulan_balik: float | None = None,
    pembanding: pd.DataFrame | None = None,
) -> go.Figure:
    """Grafik kipas kas kumulatif: pita p5-p95 (terang), p25-p75 (lebih gelap), dan garis median.

    modal_awal  : jika diisi, grafik dimulai dari bulan 0 dengan kas = minus modal awal.
    bulan_balik : jika diisi, bulan itu ditandai bulatan di garis Rp0.
    pembanding  : pita kas kondisi normal; mediannya digambar sebagai garis titik-titik.
    """
    if modal_awal is not None:
        bulan_nol = {"bulan": 0, **{k: -modal_awal for k in ["p5", "p25", "p50", "p75", "p95"]}}
        pita = pd.concat([pd.DataFrame([bulan_nol]), pita], ignore_index=True)

    fig = go.Figure()
    # Urutan dari bawah ke atas; setiap pita diwarnai sampai garis sebelumnya ("tonexty").
    fig.add_trace(_garis_persentil(pita, "p5", "Buruk (p5)", None))
    fig.add_trace(_garis_persentil(pita, "p25", "Agak buruk (p25)", WARNA_PITA_LUAR))
    fig.add_trace(_garis_persentil(pita, "p50", "Tengah (p50)", WARNA_PITA_DALAM))
    fig.add_trace(_garis_persentil(pita, "p75", "Agak baik (p75)", WARNA_PITA_DALAM))
    fig.add_trace(_garis_persentil(pita, "p95", "Baik (p95)", WARNA_PITA_LUAR))
    fig.data[2].line = dict(width=2.5, color=WARNA_GARIS)          # median: garis tebal

    if pembanding is not None:
        if modal_awal is not None:
            awal = pd.DataFrame([{"bulan": 0, "p50": -modal_awal}])
            pembanding = pd.concat([awal, pembanding[["bulan", "p50"]]], ignore_index=True)
        fig.add_trace(
            go.Scatter(
                x=pembanding["bulan"],
                y=pembanding["p50"] / JUTA,
                mode="lines",
                line=dict(width=2.5, color=WARNA_PEMBANDING, dash="dot"),
                customdata=[format_rupiah(v) for v in pembanding["p50"]],
                hovertemplate="Tengah, kondisi normal: %{customdata}<extra></extra>",
            )
        )

    if bulan_balik is not None:
        fig.add_trace(
            go.Scatter(
                x=[bulan_balik],
                y=[0],
                mode="markers",
                marker=dict(size=13, color="#ffffff", line=dict(width=2.5, color=WARNA_PEMBANDING)),
                hovertemplate="Perkiraan balik modal: bulan ke-%{x}<extra></extra>",
            )
        )

    fig.add_hline(
        y=0,
        line_dash="dash",
        line_width=1.5,
        line_color=WARNA_BALIK_MODAL,
        annotation_text="balik modal",
        annotation_position="top right",
        annotation_font=dict(color=WARNA_TEKS_BALIK_MODAL, size=13),
    )
    n_bulan = int(pita["bulan"].max())
    posisi_y, label_y = _sumbu_rupiah(pita["p5"].min() / JUTA, pita["p95"].max() / JUTA)
    posisi_x, label_x = _sumbu_bulan(n_bulan)
    _gaya_dasar(fig)
    fig.update_layout(hovermode="x unified")
    fig.update_xaxes(
        title_text="Bulan sejak cabang dibuka", title_standoff=8, title_font_size=12,
        tickvals=posisi_x, ticktext=label_x, range=[pita["bulan"].min(), n_bulan + 0.3],
        showgrid=False,
    )
    fig.update_yaxes(
        title_text="Kas kumulatif (Rp juta)", title_standoff=8, title_font_size=12,
        tickvals=posisi_y, ticktext=label_y,
    )
    return fig


def histogram_kas_akhir(hasil: HasilSimulasi) -> go.Figure:
    """Histogram kas di bulan terakhir. Batang rugi (kas < 0) abu, batang untung biru.

    Batas kelompok dipilih supaya Rp0 selalu menjadi batas, jadi satu batang tidak
    pernah berisi campuran skenario rugi dan untung.
    """
    kas_akhir = hasil.kas[:, -1] / JUTA
    lebar = langkah_rapi(kas_akhir.max() - kas_akhir.min(), maks_garis=24)
    bawah = np.floor(kas_akhir.min() / lebar) * lebar
    atas = np.ceil(kas_akhir.max() / lebar) * lebar
    if atas == bawah:
        atas = bawah + lebar
    batas = np.arange(bawah, atas + lebar / 2, lebar)
    jumlah, batas = np.histogram(kas_akhir, bins=batas)
    tengah = (batas[:-1] + batas[1:]) / 2

    fig = go.Figure(
        go.Bar(
            x=tengah,
            y=jumlah,
            width=lebar * 0.9,
            marker_color=[WARNA_BATANG_RUGI if t < 0 else WARNA_BATANG_UNTUNG for t in tengah],
            marker_line_width=0,
            customdata=[f"{label_juta(a)} sampai {label_juta(b)}" for a, b in zip(batas[:-1], batas[1:])],
            hovertemplate="%{customdata}<br>%{y} skenario<extra></extra>",
        )
    )
    fig.add_vline(
        x=0, line_dash="dash", line_width=1.5, line_color=WARNA_BALIK_MODAL,
        annotation_text="Rp0", annotation_position="top right",
        annotation_font=dict(color=WARNA_TEKS_BALIK_MODAL, size=12),
    )
    median = float(np.median(kas_akhir))
    fig.add_vline(
        x=median, line_width=1.5, line_color=WARNA_PEMBANDING,
        annotation_text="Tengah", annotation_position="top right",
        annotation_font=dict(color=WARNA_JUDUL, size=12),
    )
    posisi_x, label_x = _sumbu_rupiah(batas[0], batas[-1])
    _gaya_dasar(fig, tinggi=300)
    fig.update_layout(bargap=0.08)
    fig.update_xaxes(title_text="Kas di bulan terakhir (Rp juta)", title_font_size=12,
                     tickvals=posisi_x, ticktext=label_x, showgrid=False)
    fig.update_yaxes(title_text="Jumlah skenario", title_font_size=12, showgrid=True)
    return fig


def grafik_penjualan(porsi_per_hari: pd.Series) -> go.Figure:
    """Garis total porsi per hari di outlet lama, dengan garis rata-rata."""
    rata = float(porsi_per_hari.mean())
    tanggal = pd.to_datetime(porsi_per_hari.index)
    fig = go.Figure(
        go.Scatter(
            x=tanggal,
            y=porsi_per_hari.values,
            mode="lines",
            line=dict(width=1.8, color=WARNA_PENJUALAN),
            fill="tozeroy",
            fillcolor="rgba(47, 91, 133, 0.10)",
            hovertemplate="%{x|%d/%m/%Y}: %{y} porsi<extra></extra>",
        )
    )
    fig.add_hline(y=rata, line_dash="dash", line_width=1, line_color="rgba(47, 91, 133, 0.55)")
    _gaya_dasar(fig, tinggi=300)
    fig.update_xaxes(showgrid=False, tickformat="%d/%m", nticks=6)
    fig.update_yaxes(rangemode="tozero")
    return fig
