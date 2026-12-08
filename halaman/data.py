"""Halaman data siap (E2): ringkasan data outlet sebelum simulasi dijalankan."""

import streamlit as st

from halaman.keadaan import NAMA_BERKAS, data_siap
from halaman.komponen import IKON, esc, latar, ribuan, rupiah_jt, rupiah_penuh, tampil, tanggal_singkat
from halaman.panel import panel_data
from sigap.analisis import ringkasan_data_usaha
from sigap.grafik import grafik_penjualan

KONFIGURASI_GRAFIK = {"displayModeBar": False}


def desimal(angka: float) -> str:
    """53.5 -> '53,5' (satu angka di belakang koma)."""
    return f"{angka:.1f}".replace(".", ",")


def _status_data(contoh: bool) -> str:
    chip = "".join(f"<li>{IKON['centang']}{nama}</li>" for nama in NAMA_BERKAS)
    if contoh:
        judul, sub = "Memakai data contoh", "Data sintetis sebuah warung ayam geprek. Kelima file lolos pemeriksaan."
    else:
        judul, sub = "Kelima data sudah aman", "Semua file lolos pemeriksaan format dan isi."
    return (
        f'<section class="kartu status-data"><span class="sd-ikon">{IKON["centang_besar"]}</span>'
        f'<div class="sd-teks"><h2>{judul}</h2><p>{sub}</p></div>'
        f'<ul class="sd-chip" aria-label="File yang lolos pemeriksaan">{chip}</ul></section>'
    )


def _metrik(label: str, nilai: str, ket: str, urutan: int, sorot: bool = False) -> str:
    kelas = "metrik sorot" if sorot else "metrik"
    return (
        f'<div class="{kelas}" style="--i: {urutan}"><span class="metrik-label">{label}</span>'
        f'<span class="metrik-nilai">{nilai}</span><span class="metrik-ket">{ket}</span></div>'
    )


def _tabel_biaya(rincian) -> str:
    baris = "".join(
        f'<tr style="--i: {i}"><td>{esc(b.komponen)}</td><td>{esc(b.jenis).replace("_", " ")}</td>'
        f'<td class="kanan">{rupiah_penuh(b.nilai)}</td></tr>'
        for i, b in enumerate(rincian.itertuples(index=False), start=1)
    )
    return (
        '<section class="kartu tinggi-penuh"><div class="kartu-kepala"><div><h2>Biaya cabang baru</h2>'
        '<p>Dari biaya_cabang.csv.</p></div></div><div class="tabel-bungkus"><table class="tabel">'
        '<thead><tr><th scope="col">Komponen</th><th scope="col">Jenis</th><th scope="col" class="kanan">Nilai</th></tr></thead>'
        f"<tbody>{baris}</tbody></table></div></section>"
    )


def _tabel_menu(tabel, laba_kotor: float) -> str:
    baris = "".join(
        f'<tr style="--i: {i}"><td>{esc(m["Menu"])}</td>'
        f'<td class="kanan">{rupiah_penuh(m["Harga jual"])}</td>'
        f'<td class="kanan">{rupiah_penuh(m["Biaya bahan"])}</td>'
        f'<td class="kanan">{rupiah_penuh(m["Biaya lain"])}</td>'
        f'<td class="kanan tebal">{rupiah_penuh(m["Laba per porsi"])}</td>'
        f'<td class="kanan">{desimal(m["Terjual per hari"])}</td></tr>'
        for i, m in enumerate(tabel.to_dict("records"), start=1)
    )
    return (
        '<section class="kartu"><div class="kartu-kepala"><div><h2>Menu dan laba per porsi</h2>'
        "<p>Biaya bahan dari resep dan rata-rata harga 12 bulan terakhir.</p></div>"
        f'<span class="lencana info">Laba kotor ±{rupiah_jt(laba_kotor, desimal=True).replace(" jt", " juta")} per bulan</span></div>'
        '<div class="tabel-bungkus"><table class="tabel"><thead><tr><th scope="col">Menu</th>'
        '<th scope="col" class="kanan">Harga jual</th><th scope="col" class="kanan">Biaya bahan</th>'
        '<th scope="col" class="kanan">Biaya lain</th><th scope="col" class="kanan">Laba per porsi</th>'
        f'<th scope="col" class="kanan">Terjual per hari</th></tr></thead><tbody>{baris}</tbody></table></div></section>'
    )


def tampilkan() -> None:
    data = data_siap()
    contoh = st.session_state["sumber"] == "contoh"
    ringkasan = ringkasan_data_usaha(data)
    porsi = ringkasan["porsi_per_hari"]

    latar()
    panel_data()
    with st.container(key="isi_utama"):
        tampil(_status_data(contoh))
        tampil(
            '<div class="judul-bagian"><h2>Ringkasan data outlet</h2><span>Angka dasar yang dipakai simulasi.</span></div>'
            '<div class="kisi-metrik" style="--min: 200px">'
            + _metrik("Penjualan per hari", f'{ribuan(ringkasan["rata_porsi"])} porsi',
                      f'rata-rata {ringkasan["n_hari"]} hari terakhir', 1)
            + _metrik("Omzet outlet lama", rupiah_jt(ringkasan["omzet_per_bulan"], desimal=True),
                      f'per bulan, dari {ringkasan["n_menu"]} menu', 2)
            + _metrik("Modal awal cabang", rupiah_jt(data.modal_awal, desimal=True), "dibayar sekali di bulan ke-0", 3)
            + _metrik("Biaya bulanan cabang", rupiah_jt(data.biaya_bulanan, desimal=True),
                      "sewa, gaji, dan biaya tetap lain", 4, sorot=True)
            + "</div>"
        )

        kiri, kanan = st.columns(2, gap="medium")
        with kiri:
            with st.container(key="kartu_penjualan"):
                tampil(
                    '<div class="kartu-kepala"><div><h2>Penjualan harian outlet lama</h2>'
                    f"<p>Total porsi per hari, {tanggal_singkat(porsi.index[0], tahun=False)} sampai "
                    f"{tanggal_singkat(porsi.index[-1])}. Terendah {ringkasan['porsi_terendah']}, "
                    f"tertinggi {ringkasan['porsi_tertinggi']}.</p></div></div>"
                )
                st.plotly_chart(grafik_penjualan(porsi), config=KONFIGURASI_GRAFIK, theme=None)
                tampil(
                    '<div class="legenda"><span><i class="l-penjualan"></i>Porsi per hari</span>'
                    f'<span><i class="l-rata"></i>Rata-rata {ribuan(ringkasan["rata_porsi"])} porsi</span></div>'
                )
        with kanan:
            tampil(_tabel_biaya(data.rincian_biaya))

        tampil(_tabel_menu(ringkasan["tabel_menu"], ringkasan["laba_kotor_per_bulan"]))

        catatan = "Data contoh adalah data sintetis untuk pengembangan, bukan data usaha asli." if contoh else ""
        tampil(f'<p class="kaki"><span>{catatan}</span><span>SIGAP adalah alat bantu keputusan, bukan ramalan pasti.</span></p>')
