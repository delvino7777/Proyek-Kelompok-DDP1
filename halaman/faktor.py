"""Tab faktor berpengaruh (E7): faktor mana yang paling menentukan peluang balik modal.

Hitungannya ada di sigap/skenario.py (fungsi sensitivitas). Hasilnya disimpan di
session_state["faktor"] dan dihapus saat simulasi baru dijalankan.
Grafik batangnya (grafik tornado) disusun dengan HTML biasa.
"""

import streamlit as st

from halaman.komponen import IKON, persen_bulat, tampil
from sigap.skenario import PERUBAHAN_SENSITIVITAS, sensitivitas

SARAN = {
    "Penjualan cabang": "Sebelum membuka cabang, pastikan lokasi baru punya calon pembeli yang cukup.",
    "Harga bahan baku": "Jaga harga bahan dengan pemasok tetap, atau siapkan menu pengganti saat harga naik.",
    "Biaya bulanan": "Tekan sewa dan biaya tetap lain sebelum cabang dibuka.",
    "Modal awal": "Hemat biaya renovasi dan peralatan supaya modal lebih cepat kembali.",
}


def _posisi(persen: int, terendah: int) -> float:
    """Ubah persen peluang menjadi posisi (0-100) di sepanjang sumbu grafik."""
    return (persen - terendah) / (100 - terendah) * 100


def _tornado(tabel, dasar: int) -> str:
    # Ujung kiri sumbu: kelipatan 10 di bawah peluang terendah, supaya batang terpendek tetap terlihat.
    terendah = min([dasar] + [persen_bulat(p) for p in tabel["Peluang arah buruk"]])
    terendah = max(0, terendah // 10 * 10 - 10)
    x_dasar = _posisi(dasar, terendah)
    baris = []
    for i, f in enumerate(tabel.to_dict("records"), start=1):
        buruk, baik = persen_bulat(f["Peluang arah buruk"]), persen_bulat(f["Peluang arah baik"])
        x_buruk, x_baik = _posisi(buruk, terendah), _posisi(baik, terendah)
        # Angka di dalam batang jika batangnya cukup lebar, di luar jika sempit.
        luar_kiri = " luar" if x_dasar - x_buruk < 9 else ""
        luar_kanan = " luar" if x_baik - x_dasar < 9 else ""
        baris.append(
            f'<div class="tor-baris" style="--i: {i}"><div class="tor-label">'
            f'<strong>{i}. {f["Faktor"]}</strong><span>{f["Arah buruk"]} · {f["Arah baik"]}</span></div>'
            f'<div class="tor-trek" style="--dasar: {x_dasar:.2f}">'
            f'<span class="bar turun{luar_kiri}" style="--v: {x_buruk:.2f}"><b>{buruk}%</b></span>'
            f'<span class="bar naik{luar_kanan}" style="--v: {x_baik:.2f}"><b>{baik}%</b></span>'
            '<span class="tor-dasar"></span></div></div>'
        )
    garis_sumbu = sorted({terendah, *range(terendah, 101, 20), dasar, 100})
    sumbu = "".join(
        f'<span class="{"dasar" if nilai == dasar else ""}" style="left: {_posisi(nilai, terendah):.2f}%">{nilai}%</span>'
        for nilai in garis_sumbu
        if nilai == dasar or abs(_posisi(nilai, terendah) - x_dasar) > 6
    )
    return (
        f'<div class="tornado">{"".join(baris)}'
        f'<div class="tor-sumbu"><div></div><div>{sumbu}</div></div></div>'
    )


def _tabel(tabel) -> str:
    isi = "".join(
        f'<tr style="--i: {i}"><td>{f["Faktor"]}</td>'
        f'<td class="kanan">{persen_bulat(f["Peluang arah buruk"])}%</td>'
        f'<td class="kanan">{persen_bulat(f["Peluang arah baik"])}%</td>'
        f'<td class="kanan tebal">{persen_bulat(f["Peluang arah baik"]) - persen_bulat(f["Peluang arah buruk"])} poin</td></tr>'
        for i, f in enumerate(tabel.to_dict("records"), start=1)
    )
    persen = round(PERUBAHAN_SENSITIVITAS * 100)
    return (
        '<div class="tabel-bungkus"><table class="tabel"><thead><tr><th scope="col">Faktor</th>'
        f'<th scope="col" class="kanan">Arah buruk (±{persen}%)</th><th scope="col" class="kanan">Arah baik (±{persen}%)</th>'
        f'<th scope="col" class="kanan">Rentang</th></tr></thead><tbody>{isi}</tbody></table></div>'
    )


def tampilkan(data, sim: dict) -> None:
    asumsi = sim["asumsi"]
    if "faktor" not in st.session_state:
        with st.spinner("Menghitung pengaruh setiap faktor..."):
            st.session_state["faktor"] = sensitivitas(data, asumsi)
    tabel = st.session_state["faktor"]
    dasar = persen_bulat(sim["ringkasan"].peluang_balik_modal)
    persen = round(PERUBAHAN_SENSITIVITAS * 100)

    tampil(
        '<span class="eyebrow">Faktor berpengaruh</span>'
        '<h1 class="judul">Faktor yang paling menentukan peluang balik modal</h1>'
        f'<p class="sub">Setiap faktor dinaikkan dan diturunkan {persen}%, lalu peluang dihitung ulang. '
        "Urutan dari yang paling berpengaruh.</p>",
        "kepala-tab",
    )
    tampil(
        '<section class="kartu"><div class="kartu-kepala"><div><h2>Pengaruh setiap faktor</h2>'
        f"<p>Makin panjang batangnya, makin besar pengaruhnya. Garis tegak adalah kondisi normal, {dasar}%.</p></div>"
        '<div class="legenda"><span><i class="l-turun"></i>Peluang turun</span>'
        '<span><i class="l-naik"></i>Peluang naik</span></div></div>'
        f"{_tornado(tabel, dasar)}</section>"
    )
    tampil(
        '<section class="kartu"><div class="kartu-kepala"><div><h2>Angka lengkap</h2>'
        f"<p>Peluang balik modal dalam {asumsi.n_bulan} bulan setelah faktor diubah.</p></div></div>"
        f"{_tabel(tabel)}</section>"
    )
    teratas = tabel.iloc[0]["Faktor"]
    tampil(
        f'<div class="pesan"><span class="pesan-ikon">{IKON["lampu"]}</span><span>'
        f"<strong>{teratas} adalah penentu terbesar.</strong> {SARAN[teratas]}</span></div>"
    )
