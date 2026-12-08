"""Halaman hasil (E4): kesimpulan, angka utama, grafik kipas, dan sebaran kas akhir.

Halaman ini punya empat tab. Tab selain "Ringkasan" ada di file sendiri:
uji.py (uji skenario), faktor.py (faktor berpengaruh), dan cara.py (cara kerja).
Hitungan tab itu baru dijalankan saat tabnya dibuka, supaya halaman tetap cepat.
"""

import pandas as pd
import streamlit as st

from halaman import cara, faktor, uji
from halaman.keadaan import data_siap, hasil_basi
from halaman.komponen import IKON, bulan_singkat, latar, persen_bulat, ribuan, rupiah_jt, tampil, tanggal_singkat
from halaman.panel import panel_hasil
from sigap.analisis import AMBANG_LAYAK, AMBANG_PIKIR_ULANG, format_bulan
from sigap.grafik import grafik_kipas, histogram_kas_akhir

KONFIGURASI_GRAFIK = {"displayModeBar": False}
TAB = ["Ringkasan", "Uji skenario", "Faktor berpengaruh", "Cara kerja"]

# Tampilan untuk tiap kesimpulan: (kelas warna, judul kartu)
TAMPILAN_KESIMPULAN = {
    "Layak": ("st-layak", "Cabang baru layak dibuka"),
    "Pikir ulang": ("st-pikir", "Pertimbangkan ulang sebelum membuka cabang"),
    "Belum layak": ("st-belum", "Cabang baru belum layak dibuka"),
}


def chip_asumsi(asumsi) -> str:
    bawah, atas = round(asumsi.faktor_min * 100), round(asumsi.faktor_max * 100)
    return (
        f'<div class="chip-baris"><span class="chip">Performa cabang {bawah}–{atas}%</span>'
        f'<span class="chip">{ribuan(asumsi.n_skenario)} skenario</span>'
        f'<span class="chip">{asumsi.n_bulan} bulan</span></div>'
    )


def _kartu_vonis(r, asumsi) -> str:
    kelas, judul = TAMPILAN_KESIMPULAN[r.kesimpulan]
    persen = persen_bulat(r.peluang_balik_modal)
    kalimat = r.penjelasan
    if r.kesimpulan == "Pikir ulang":
        kalimat += " Risiko rugi masih cukup besar."
    elif r.kesimpulan == "Belum layak" and r.kas_akhir_p50 < 0:
        kalimat += (f" Di skenario tengah, kas masih minus {rupiah_jt(-r.kas_akhir_p50).replace(' jt', ' juta')} "
                    f"pada bulan ke-{asumsi.n_bulan}.")
    batas_pikir, batas_layak = round(AMBANG_PIKIR_ULANG * 100), round(AMBANG_LAYAK * 100)
    return (
        f'<section class="kartu vonis {kelas}" aria-label="Kesimpulan: {r.kesimpulan}">'
        '<div class="vonis-atas"><div class="teks">'
        f'<span class="lencana status">{IKON["centang"] if r.kesimpulan == "Layak" else IKON["peringatan"]}{r.kesimpulan}</span>'
        f'<h1 class="judul">{judul}</h1><p class="kalimat">{kalimat}</p>{chip_asumsi(asumsi)}</div>'
        f'<div class="cincin" style="--p: {persen}"><svg viewBox="0 0 36 36" aria-hidden="true">'
        '<circle class="trek" cx="18" cy="18" r="16" pathLength="100"/>'
        '<circle class="isi" cx="18" cy="18" r="16" pathLength="100"/></svg>'
        f'<div class="cincin-teks"><strong>{persen}%</strong><span>peluang balik modal</span></div></div></div>'
        f'<div class="skala"><div class="skala-trek"><i class="z-belum"></i><i class="z-pikir"></i><i class="z-layak"></i>'
        f'<span class="skala-penanda" style="--p: {persen}"><span>{persen}%</span></span></div>'
        f'<div class="skala-label"><span><strong>Belum layak</strong>di bawah {batas_pikir}%</span>'
        f"<span><strong>Pikir ulang</strong>{batas_pikir}% sampai {batas_layak - 1}%</span>"
        f"<span><strong>Layak</strong>{batas_layak}% ke atas</span></div></div></section>"
    )


def _kartu_metrik(r) -> str:
    median = r.median_bulan_balik_modal
    nilai_bulan = "Belum balik modal" if median is None else f"Bulan ke-{format_bulan(median)}"
    isi = [
        ("kalender", "Perkiraan balik modal", nilai_bulan, "umumnya, dari skenario yang balik modal", True),
        ("turun", "Kas akhir, skenario buruk", rupiah_jt(r.kas_akhir_p5), "hanya 5% skenario yang lebih buruk", False),
        ("naik", "Kas akhir, skenario tengah", rupiah_jt(r.kas_akhir_p50), "separuh skenario di atas angka ini", False),
    ]
    kartu = "".join(
        f'<div class="metrik{" sorot" if sorot else ""}" style="--i: {i}">'
        f'<span class="metrik-label">{IKON[ikon]}{label}</span>'
        f'<span class="metrik-nilai">{nilai}</span><span class="metrik-ket">{ket}</span></div>'
        for i, (ikon, label, nilai, ket, sorot) in enumerate(isi, start=1)
    )
    return f'<div class="kisi-metrik" style="--min: 240px">{kartu}</div>'


def _tabel_persentil(pita: pd.DataFrame, n_bulan: int) -> str:
    akhir = pita.iloc[-1]
    baris = [
        ("Buruk", "hanya 5% yang lebih rendah", "p5", ""),
        ("Agak buruk", "25% yang lebih rendah", "p25", ""),
        ("Tengah", "separuh di atas, separuh di bawah", "p50", "sorot"),
        ("Agak baik", "25% yang lebih tinggi", "p75", ""),
        ("Baik", "hanya 5% yang lebih tinggi", "p95", ""),
    ]
    isi = "".join(
        f'<tr class="{kelas}" style="--i: {i}"><td class="{"tebal" if kelas else ""}">{nama}</td>'
        f'<td>{arti}</td><td class="kanan{" tebal" if kelas else ""}">{rupiah_jt(akhir[kolom])}</td></tr>'
        for i, (nama, arti, kolom, kelas) in enumerate(baris, start=1)
    )
    return (
        '<section class="kartu tinggi-penuh"><div class="kartu-kepala"><div><h2>Kas akhir, dari buruk sampai baik</h2>'
        f"<p>Kas di bulan ke-{n_bulan} pada lima titik sebaran.</p></div></div>"
        '<div class="tabel-bungkus"><table class="tabel"><thead><tr><th scope="col">Skenario</th>'
        '<th scope="col">Artinya</th><th scope="col" class="kanan">Kas akhir</th></tr></thead>'
        f"<tbody>{isi}</tbody></table></div></section>"
    )


def csv_ringkasan(sim: dict, sumber: str) -> bytes:
    """Isi file "Unduh ringkasan CSV": asumsi, hasil, dan kas per bulan (tiga kolom)."""
    r, a, pita = sim["ringkasan"], sim["asumsi"], sim["pita"]
    baris = [
        ("asumsi", "Sumber data", sumber),
        ("asumsi", "Performa cabang minimum (%)", round(a.faktor_min * 100)),
        ("asumsi", "Performa cabang maksimum (%)", round(a.faktor_max * 100)),
        ("asumsi", "Jumlah skenario", a.n_skenario),
        ("asumsi", "Jangka waktu (bulan)", a.n_bulan),
        ("hasil", "Kesimpulan", r.kesimpulan),
        ("hasil", "Peluang balik modal (%)", round(r.peluang_balik_modal * 100, 2)),
        ("hasil", "Median bulan balik modal", r.median_bulan_balik_modal),
        ("hasil", "Kas akhir p5 (Rp)", round(r.kas_akhir_p5)),
        ("hasil", "Kas akhir p50 (Rp)", round(r.kas_akhir_p50)),
        ("hasil", "Kas akhir p95 (Rp)", round(r.kas_akhir_p95)),
    ]
    for b in pita.itertuples(index=False):
        for kolom in ["p5", "p25", "p50", "p75", "p95"]:
            baris.append(("kas per bulan", f"Bulan {b.bulan} {kolom} (Rp)", round(getattr(b, kolom))))
    tabel = pd.DataFrame(baris, columns=["bagian", "ukuran", "nilai"])
    return tabel.to_csv(index=False).encode("utf-8")


def _data_dipakai(data, asumsi, contoh: bool) -> None:
    tanggal = data.penjualan_harian["tanggal"]
    bulan_harga = sorted(data.harga_bahan["tanggal"].unique())[-12:]
    sumber = "data contoh" if contoh else "unggahan"
    with st.expander(f"Data yang dipakai · 5 file, {sumber}"):
        bawah, atas = round(asumsi.faktor_min * 100), round(asumsi.faktor_max * 100)
        isi = [
            ("Performa cabang baru", f"{bawah}–{atas}% dari outlet lama"),
            ("Penjualan harian", f"{tanggal.nunique()} hari, {tanggal_singkat(tanggal.min(), tahun=False)} "
                                 f"sampai {tanggal_singkat(tanggal.max())}"),
            ("Harga bahan", f"{len(bulan_harga)} bulan terakhir, {bulan_singkat(bulan_harga[0])} "
                            f"sampai {bulan_singkat(bulan_harga[-1])}"),
            ("Modal awal dan biaya bulanan", f"{rupiah_jt(data.modal_awal, desimal=True)} dan "
                                             f"{rupiah_jt(data.biaya_bulanan, desimal=True)} per bulan"),
        ]
        tampil('<dl class="daftar-data">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in isi) + "</dl>")


def _ringkasan(sim: dict, data, contoh: bool) -> None:
    r, asumsi, pita = sim["ringkasan"], sim["asumsi"], sim["pita"]
    tampil(_kartu_vonis(r, asumsi))
    tampil(_kartu_metrik(r))

    with st.container(key="kartu_kipas"):
        tampil(
            '<div class="kartu-kepala"><div>'
            f"<h2>Perjalanan kas cabang selama {asumsi.n_bulan} bulan</h2>"
            f"<p>Dimulai dari minus modal awal {rupiah_jt(data.modal_awal, desimal=True).replace(' jt', ' juta')}. "
            "Makin tebal warnanya, makin mungkin terjadi.</p></div>"
            '<div class="legenda"><span><i class="l-median"></i>Skenario tengah</span>'
            '<span><i class="l-dalam"></i>Separuh skenario</span>'
            '<span><i class="l-luar"></i>9 dari 10 skenario</span>'
            '<span><i class="l-nol"></i>Balik modal</span></div></div>'
        )
        fig = grafik_kipas(pita, modal_awal=data.modal_awal, bulan_balik=r.median_bulan_balik_modal)
        st.plotly_chart(fig, config=KONFIGURASI_GRAFIK, theme=None)

    kiri, kanan = st.columns(2, gap="medium")
    with kiri:
        with st.container(key="kartu_histo"):
            bawah, atas = round(asumsi.faktor_min * 100), round(asumsi.faktor_max * 100)
            tampil(
                f'<div class="kartu-kepala"><div><h2>Sebaran kas di bulan ke-{asumsi.n_bulan}</h2>'
                "<p>Makin tinggi batangnya, makin banyak skenario. Batang abu adalah skenario yang masih rugi.</p>"
                "</div></div>"
            )
            st.plotly_chart(histogram_kas_akhir(sim["hasil"]), config=KONFIGURASI_GRAFIK, theme=None)
            tampil(
                f'<p class="catatan-grafik">Bentuknya cenderung rata di bagian atas karena performa cabang diacak '
                f"merata antara {bawah}% dan {atas}%. Setiap tingkat penjualan dalam rentang itu sama mungkinnya.</p>"
            )
    with kanan:
        tampil(_tabel_persentil(pita, asumsi.n_bulan))

    _data_dipakai(data, asumsi, contoh)


def tampilkan() -> None:
    sim = st.session_state["hasil"]
    data = data_siap()
    contoh = st.session_state["sumber"] == "contoh"

    latar()
    panel_hasil()
    basi = hasil_basi()
    with st.container(key="isi_utama_basi" if basi else "isi_utama"):
        with st.container(key="baris_tab", horizontal=True, vertical_alignment="center"):
            tab = st.segmented_control(
                "Bagian hasil", TAB, default="Ringkasan", required=True, key="tab_hasil",
                label_visibility="collapsed", persist_state="session",
            )
            st.download_button(
                "Unduh ringkasan CSV",
                data=csv_ringkasan(sim, "data contoh" if contoh else "unggahan"),
                file_name="ringkasan-sigap.csv",
                mime="text/csv",
                key="unduh_ringkasan",
                icon=":material/download:",
                on_click="ignore",
            )
        if basi:
            tampil(
                f'<div class="pesan-basi">{IKON["info"]}<span><strong>Asumsi sudah diubah.</strong> '
                "Hasil di bawah masih memakai asumsi sebelumnya. Tekan Jalankan ulang untuk memperbarui.</span></div>"
            )

        if tab == "Uji skenario":
            uji.tampilkan(data, sim)
        elif tab == "Faktor berpengaruh":
            faktor.tampilkan(data, sim)
        elif tab == "Cara kerja":
            cara.tampilkan_tab(data, sim)
        else:
            _ringkasan(sim, data, contoh)

        catatan = "Angka contoh dari data sintetis, bukan data UMKM asli." if contoh else ""
        tampil(f'<p class="kaki"><span>{catatan}</span><span>SIGAP adalah alat bantu keputusan, bukan ramalan pasti.</span></p>')
