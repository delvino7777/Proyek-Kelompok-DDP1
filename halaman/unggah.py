"""Halaman unggah data (E1b): lima file CSV, atau pakai data contoh.

File yang diunggah langsung diperiksa oleh sigap.data_loader.periksa_per_file,
jadi setiap kartu file bisa menampilkan statusnya: terbaca, perlu diunggah ulang,
atau belum ada.
"""

import streamlit as st

from halaman.keadaan import (
    BERKAS,
    FOLDER_CONTOH,
    NAMA_BERKAS,
    isi_berkas,
    keterangan_berkas,
    pakai_contoh,
    periksa_unggahan,
    pindah,
)
from halaman.komponen import IKON, LOGO, esc, latar, tampil

# Urutan pencocokan nama file. "menu" paling akhir supaya nama lain dicek dulu.
URUTAN_COCOK = ["penjualan_harian.csv", "harga_bahan.csv", "biaya_cabang.csv", "resep.csv", "menu.csv"]
ANGKA = {1: "Satu", 2: "Dua", 3: "Tiga", 4: "Empat", 5: "Lima"}


def _cocokkan(nama_asli: str) -> str | None:
    """Cari file SIGAP dari nama file unggahan. 'menu (1).csv' tetap dikenali sebagai menu.csv."""
    nama = nama_asli.lower()
    if not nama.endswith(".csv"):
        return None
    for nama_file in URUTAN_COCOK:
        if nama_file.removesuffix(".csv") in nama:
            return nama_file
    return None


def _terima_unggahan() -> None:
    """Dipanggil saat file dipilih. Isi file disimpan, lalu kotak unggah dikosongkan."""
    kunci = f"pilih_berkas_{st.session_state['putaran_unggah']}"
    ditolak = []
    for berkas in st.session_state.get(kunci) or []:
        nama_file = _cocokkan(berkas.name)
        if nama_file:
            st.session_state["berkas"][nama_file] = berkas.getvalue()
        else:
            ditolak.append(berkas.name)
    st.session_state["ditolak"] = ditolak
    st.session_state["sumber"] = "unggah"
    st.session_state["hasil"] = None            # data berubah, hasil lama tidak berlaku
    st.session_state["ganti_file"] = False
    st.session_state["putaran_unggah"] += 1     # key baru = kotak unggah kosong lagi


def _teks_css(teks: str) -> str:
    """Amankan teks untuk dipakai sebagai isi CSS content: "..."."""
    return teks.replace("\\", "\\\\").replace('"', '\\"').replace("<", "\\3c ")


def _kotak_unggah(bermasalah: list[str], laporan: dict) -> None:
    """Zona seret-dan-lepas. Bentuknya diatur di gaya.css (bagian 7)."""
    if bermasalah:
        pertama = bermasalah[0]
        judul = f"Seret {pertama} yang sudah diperbaiki ke sini"
        sub = laporan[pertama]
        st.html(
            f'<style>.st-key-unggah_berkas_ulang {{ --judul-zona: "{_teks_css(judul)}"; '
            f'--sub-zona: "{_teks_css(sub)}"; }}</style>'
        )
    # Key berbeda supaya gaya.css bisa memberi warna merah saat file perlu diunggah ulang.
    with st.container(key="unggah_berkas_ulang" if bermasalah else "unggah_berkas"):
        st.file_uploader(
            "Pilih file dari komputer",
            type="csv",
            accept_multiple_files=True,
            key=f"pilih_berkas_{st.session_state['putaran_unggah']}",
            on_change=_terima_unggahan,
            label_visibility="collapsed",
        )


def _kotak_terunggah(isi: tuple) -> None:
    total_kb = sum(len(b) for b in isi) / 1024
    ukuran = f"{total_kb / 1024:.1f} MB".replace(".", ",") if total_kb >= 1024 else f"{total_kb:.0f} KB"
    with st.container(key="kotak_terunggah", horizontal=True, vertical_alignment="center"):
        tampil(
            f'<div class="terunggah"><span class="ikon">{IKON["centang_besar"]}</span><div>'
            "<strong>Kelima file berhasil diunggah</strong>"
            f"<p>Semua file berformat CSV dan lolos pemeriksaan. Total ukuran {ukuran}.</p></div></div>"
        )
        if st.button("Ganti file", key="kaca_ganti_file", icon=":material/sync:"):
            st.session_state["ganti_file"] = True
            st.rerun()


def _kartu_file(nomor: int, nama_file: str, judul: str, isi_file: str, laporan: dict) -> None:
    """Satu kartu file: nomor, nama, isi, dan statusnya."""
    if nama_file not in laporan:
        kelas, status = "", "Belum ada"
    elif laporan[nama_file] is None:
        keterangan = keterangan_berkas(nama_file, st.session_state["berkas"][nama_file])
        kelas, status = "ok", f"Terbaca · {keterangan}"
    else:
        kelas, status = "galat", "Perlu diunggah ulang"
    tampil(
        f'<div class="syarat {kelas}"><span class="syarat-no">0{nomor}<i></i></span>'
        f"<strong>{judul}</strong><span>{isi_file}</span>"
        f'<span class="kode">{nama_file}</span>'
        f'<span class="syarat-status">{status}</span></div>'
    )
    if nama_file not in laporan:
        # Template = file contoh, supaya format kolom dan contoh isinya langsung terlihat.
        st.download_button(
            "Template",
            data=(FOLDER_CONTOH / nama_file).read_bytes(),
            file_name=nama_file,
            mime="text/csv",
            key=f"templat_{nomor}",
            icon=":material/download:",
            on_click="ignore",
        )


def tampilkan() -> None:
    latar(foto=True)
    tampil(
        f'<header class="bilah-e1"><span class="logo-sigap">{LOGO}</span>'
        '<span class="meta">Langkah 1 dari 3 · Masukkan data</span></header>'
    )

    laporan = periksa_unggahan()            # hanya file yang sudah diunggah
    bermasalah = [nama for nama, pesan in laporan.items() if pesan]
    n_siap = len(laporan) - len(bermasalah)
    lengkap = n_siap == 5

    with st.container(key="isi_e1"):
        # Tombol kembali: ke laporan jika ada file bermasalah, ke pembuka jika belum.
        tujuan = "galat" if bermasalah else "pembuka"
        st.button("Kembali", key="kembali_e1", icon=":material/arrow_back:", on_click=pindah, args=(tujuan,))

        if bermasalah:
            nama = esc(bermasalah[0]) if len(bermasalah) == 1 else "file"
            sisa = ANGKA.get(n_siap, "Tidak ada") if n_siap else "Belum ada"
            judul = f"Unggah ulang {nama} yang sudah diperbaiki."
            sub = (f"{sisa} file lain tetap tersimpan, jadi cukup file yang ditandai merah."
                   if n_siap else "Perbaiki file yang ditandai merah, lalu unggah ulang.")
        else:
            judul = "Unggah data outlet untuk memulai simulasi."
            sub = "Siapkan lima file CSV dari outlet UMKM yang sudah berjalan, atau gunakan data contoh."
        tampil(f'<div class="starter-kepala"><h1 class="judul">{judul}</h1><p class="sub">{sub}</p></div>')

        with st.container(key="panel_unggah"):
            if lengkap and not st.session_state.get("ganti_file"):
                _kotak_terunggah(isi_berkas())
            else:
                _kotak_unggah(bermasalah, laporan)

            ditolak = st.session_state.get("ditolak") or []
            if ditolak:
                daftar = ", ".join(esc(n) for n in ditolak)
                tampil(
                    f'<div class="pesan galat"><span class="pesan-ikon">{IKON["peringatan"]}</span><span>'
                    f"<strong>{daftar} tidak dikenali.</strong> Nama file harus memuat salah satu dari: "
                    f'{", ".join(NAMA_BERKAS)}.</span></div>'
                )

            judul_syarat = "File yang terunggah" if lengkap or bermasalah else "File yang dibutuhkan"
            tampil(
                f'<div class="syarat-kepala"><h2>{judul_syarat}</h2><span>{n_siap} dari 5 file siap</span></div>'
                f'<div class="syarat-progres"><i style="width: {n_siap * 20}%"></i></div>'
            )
            with st.container(key="grid_syarat"):
                kolom = st.columns(5)
                for nomor, (nama_file, judul_kartu, isi_file) in enumerate(BERKAS, start=1):
                    with kolom[nomor - 1]:
                        _kartu_file(nomor, nama_file, judul_kartu, isi_file, laporan)

            with st.container(key="kaki_unggah"):
                if bermasalah:
                    tersimpan = (f"{ANGKA.get(n_siap, n_siap)} file sudah tersimpan." if n_siap
                                 else "Belum ada file yang lolos pemeriksaan.")
                    tampil(
                        f'<p class="panel-kaki-teks"><strong>{tersimpan}</strong> '
                        f"Begitu {esc(bermasalah[0])} diunggah ulang, SIGAP langsung memeriksa isinya lagi.</p>"
                    )
                    with st.container(horizontal=True):
                        st.button("Lihat laporan pemeriksaan", key="hantu_laporan", on_click=pindah, args=("galat",))
                        st.button("Periksa data", key="biru_periksa_mati", disabled=True)
                elif lengkap:
                    tampil(
                        '<p class="panel-kaki-teks"><strong>Kelima file siap.</strong> '
                        "Periksa ringkasan datanya sebelum simulasi dijalankan.</p>"
                    )
                    st.button("Periksa data", key="biru_periksa", icon=":material/arrow_forward:",
                              icon_position="right", on_click=pindah, args=("data",))
                else:
                    tampil(
                        '<p class="panel-kaki-teks"><strong>Belum punya datanya?</strong> Coba dulu dengan data '
                        "contoh sebuah warung ayam geprek, atau unduh template dari setiap kartu file di atas.</p>"
                    )
                    st.button("Pakai data contoh", key="biru_contoh", icon=":material/stacks:", on_click=pakai_contoh)

        tampil(
            '<ol class="alur-e" aria-label="Alur memakai SIGAP">'
            "<li><span>1</span><div><strong>Masukkan data</strong><p>Lima file CSV, atau data contoh untuk mencoba.</p></div></li>"
            "<li><span>2</span><div><strong>Atur asumsi</strong><p>Rentang performa cabang dan jangka waktu.</p></div></li>"
            "<li><span>3</span><div><strong>Baca kesimpulan</strong><p>Layak, pikir ulang, atau belum layak.</p></div></li>"
            "</ol>"
        )
        tampil('<footer class="kaki kaki-tengah"><span>SIGAP adalah alat bantu keputusan, bukan ramalan pasti.</span></footer>')
