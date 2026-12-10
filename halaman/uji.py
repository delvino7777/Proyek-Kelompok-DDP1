"""Tab uji skenario (E6): bagaimana jika satu kondisi memburuk?

Hitungannya ada di sigap/skenario.py. Hasilnya disimpan di session_state["uji"]
supaya tidak dihitung ulang setiap kali halaman diperbarui. Kunci itu dihapus
saat simulasi baru dijalankan (lihat keadaan.jalankan).
"""

import streamlit as st

from halaman.komponen import esc, persen_bulat, rupiah_jt, tampil, teks_bulan
from sigap.analisis import pita_kas
from sigap.grafik import grafik_kipas
from sigap.skenario import cari_bahan_cabai, jalankan_skenario, jalankan_uji_skenario

KONFIGURASI_GRAFIK = {"displayModeBar": False}
KELAS_KESIMPULAN = {"Layak": "sukses", "Pikir ulang": "waspada", "Belum layak": "bahaya"}


def _keterangan(nama: str, data, n_bulan: int) -> str:
    """Satu kalimat penjelas untuk tiap kejadian."""
    if nama.startswith("Cabai"):
        daftar = cari_bahan_cabai(data)
        bahan = daftar[0] if len(daftar) == 1 else ", ".join(daftar[:-1]) + " dan " + daftar[-1]
        return f"Harga {esc(bahan)} naik dua kali lipat selama {n_bulan} bulan."
    if nama.startswith("Penjualan"):
        return "Porsi terjual di cabang baru 30% lebih rendah dari perkiraan."
    return "Sewa, gaji, listrik, dan biaya tetap lain naik 15%."


def _selisih(teks: str, kelas: str) -> str:
    return f'<span class="selisih {kelas}">{teks}</span>'


def _selisih_peluang(normal: float, uji: float) -> str:
    poin = persen_bulat(uji) - persen_bulat(normal)
    if poin == 0:
        return _selisih("sama", "sama")
    return _selisih(f"{'+' if poin > 0 else '−'}{abs(poin)} poin", "buruk" if poin < 0 else "sama")


def _selisih_bulan(normal: float | None, uji: float | None) -> str:
    if normal is None or uji is None:
        return _selisih("berubah" if normal != uji else "sama", "sedang" if normal != uji else "sama")
    beda = uji - normal
    if beda == 0:
        return _selisih("sama", "sama")
    teks = f"{beda:+g} bulan".replace("-", "−").replace(".", ",")
    return _selisih(teks, "sedang" if beda > 0 else "sama")


def _selisih_rupiah(normal: float, uji: float) -> str:
    beda = uji - normal
    if abs(beda) < 500_000:
        return _selisih("sama", "sama")
    teks = rupiah_jt(beda) if beda < 0 else "+" + rupiah_jt(beda)
    return _selisih(teks, "buruk" if beda < 0 else "sama")


def _tabel_banding(normal, uji, nama: str) -> str:
    baris = [
        ("Peluang balik modal", f"{persen_bulat(normal.peluang_balik_modal)}%",
         f"{persen_bulat(uji.peluang_balik_modal)}%",
         _selisih_peluang(normal.peluang_balik_modal, uji.peluang_balik_modal)),
        ("Perkiraan balik modal", teks_bulan(normal.median_bulan_balik_modal), teks_bulan(uji.median_bulan_balik_modal),
         _selisih_bulan(normal.median_bulan_balik_modal, uji.median_bulan_balik_modal)),
        ("Kas akhir, skenario tengah", rupiah_jt(normal.kas_akhir_p50), rupiah_jt(uji.kas_akhir_p50),
         _selisih_rupiah(normal.kas_akhir_p50, uji.kas_akhir_p50)),
        ("Kas akhir, skenario buruk", rupiah_jt(normal.kas_akhir_p5), rupiah_jt(uji.kas_akhir_p5),
         _selisih_rupiah(normal.kas_akhir_p5, uji.kas_akhir_p5)),
    ]
    isi = "".join(
        f'<tr style="--i: {i}"><td>{ukuran}</td><td class="kanan">{a}</td>'
        f'<td class="kanan tebal">{b}</td><td class="kanan">{c}</td></tr>'
        for i, (ukuran, a, b, c) in enumerate(baris, start=1)
    )
    return (
        '<div class="tabel-bungkus"><table class="tabel"><thead><tr><th scope="col">Ukuran</th>'
        f'<th scope="col" class="kanan">Normal</th><th scope="col" class="kanan">{esc(nama)}</th>'
        f'<th scope="col" class="kanan">Selisih</th></tr></thead><tbody>{isi}</tbody></table></div>'
    )


def _tabel_semua(hasil_uji: dict, terpilih: str) -> str:
    isi = []
    for i, (nama, r) in enumerate(hasil_uji.items(), start=1):
        kelas = "sorot" if nama == terpilih else ""
        nama_tampil = "Kondisi normal" if nama == "Normal" else esc(nama)
        isi.append(
            f'<tr class="{kelas}" style="--i: {i}"><td>{nama_tampil}</td>'
            f'<td class="kanan">{persen_bulat(r.peluang_balik_modal)}%</td>'
            f'<td class="kanan">{teks_bulan(r.median_bulan_balik_modal)}</td>'
            f'<td class="kanan">{rupiah_jt(r.kas_akhir_p50)}</td>'
            f'<td><span class="lencana {KELAS_KESIMPULAN[r.kesimpulan]}">{r.kesimpulan}</span></td></tr>'
        )
    return (
        '<section class="kartu"><div class="kartu-kepala"><div><h2>Ringkasan semua uji</h2>'
        "<p>Baris yang disorot sedang ditampilkan di atas.</p></div></div>"
        '<div class="tabel-bungkus"><table class="tabel"><thead><tr><th scope="col">Kejadian</th>'
        '<th scope="col" class="kanan">Peluang</th><th scope="col" class="kanan">Balik modal</th>'
        '<th scope="col" class="kanan">Kas akhir tengah</th><th scope="col">Kesimpulan</th></tr></thead>'
        f'<tbody>{"".join(isi)}</tbody></table></div></section>'
    )


def tampilkan(data, sim: dict) -> None:
    asumsi = sim["asumsi"]
    if "uji" not in st.session_state:
        with st.spinner("Menjalankan uji skenario..."):
            st.session_state["uji"] = {"ringkasan": jalankan_uji_skenario(data, asumsi), "pita": {}}
    hasil_uji = st.session_state["uji"]["ringkasan"]
    nama_kejadian = [nama for nama in hasil_uji if nama != "Normal"]

    tampil(
        '<span class="eyebrow">Uji skenario</span><h1 class="judul">Bagaimana jika kondisinya memburuk?</h1>'
        '<p class="sub">Pilih satu kejadian. Simulasi dihitung ulang dengan angka acak yang sama, '
        "jadi selisihnya murni karena kejadian itu.</p>",
        "kepala-tab",
    )
    terpilih = st.segmented_control(
        "Kejadian", nama_kejadian, default=nama_kejadian[0], required=True,
        key="pilih_kejadian", label_visibility="collapsed",
    )
    normal, uji = hasil_uji["Normal"], hasil_uji[terpilih]

    tampil(
        '<section class="kartu"><div class="kartu-kepala"><div>'
        f"<h2>Normal dibanding {esc(terpilih.lower())}</h2>"
        f"<p>{_keterangan(terpilih, data, asumsi.n_bulan)}</p></div>"
        f'<span class="lencana {KELAS_KESIMPULAN[uji.kesimpulan]}">Kesimpulan: {uji.kesimpulan}</span></div>'
        f"{_tabel_banding(normal, uji, terpilih)}</section>"
    )

    # Pita kas kejadian terpilih: dihitung sekali, lalu diingat.
    simpanan = st.session_state["uji"]["pita"]
    if terpilih not in simpanan:
        simpanan[terpilih] = pita_kas(jalankan_skenario(data, asumsi, terpilih))
    with st.container(key="kartu_kipas_uji"):
        tampil(
            f'<div class="kartu-kepala"><div><h2>Perjalanan kas: {esc(terpilih.lower())}</h2>'
            "<p>Garis titik-titik adalah skenario tengah saat kondisi normal.</p></div>"
            '<div class="legenda"><span><i class="l-median"></i>Skenario tengah</span>'
            '<span><i class="l-banding"></i>Tengah, kondisi normal</span>'
            '<span><i class="l-luar"></i>9 dari 10 skenario</span></div></div>'
        )
        fig = grafik_kipas(simpanan[terpilih], modal_awal=data.modal_awal, pembanding=sim["pita"])
        st.plotly_chart(fig, config=KONFIGURASI_GRAFIK, theme=None)

    tampil(_tabel_semua(hasil_uji, terpilih))
