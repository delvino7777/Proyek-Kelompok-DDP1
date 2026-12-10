"""Potongan tampilan yang dipakai banyak halaman: gaya, HTML, logo, ikon, dan latar.

Hitungan tidak ada di sini. File ini hanya menyusun teks HTML untuk desain SIGAP,
lalu menampilkannya dengan st.markdown. Data dari file pengguna (nama menu, nama
file) selalu dilewatkan ke esc() dulu supaya tidak terbaca sebagai HTML.
"""

import html
from pathlib import Path

import pandas as pd
import streamlit as st

from sigap.analisis import format_bulan

FOLDER_PROYEK = Path(__file__).parent.parent
FILE_GAYA = FOLDER_PROYEK / "assets" / "gaya.css"
FOLDER_FOTO = FOLDER_PROYEK / "static" / "foto"
FOLDER_LOGO_UMKM = FOLDER_PROYEK / "static" / "logo-umkm"


def esc(teks) -> str:
    """Amankan teks sebelum dimasukkan ke HTML (contoh: '<b>' menjadi '&lt;b&gt;')."""
    return html.escape(str(teks))


def pasang_gaya() -> None:
    """Muat CSS desain dari assets/gaya.css ke halaman.

    Penting: gaya.css tidak boleh memuat karakter "<". Streamlit membuang seluruh
    <style> yang isinya memuat "<", jadi SVG di dalam CSS harus ditulis %3C dan %3E.
    """
    st.html(f"<style>{FILE_GAYA.read_text(encoding='utf-8')}</style>")


def tampil(isi: str, kelas: str = "") -> None:
    """Tampilkan potongan HTML desain.

    Baris kosong dan spasi di awal baris dibuang, karena st.markdown akan membaca
    baris kosong atau baris menjorok sebagai Markdown biasa, bukan HTML.
    """
    baris = [b.strip() for b in isi.splitlines() if b.strip()]
    st.markdown(f'<div class="sg {kelas}">{" ".join(baris)}</div>', unsafe_allow_html=True)


def gulung_ke_atas(halus: bool = False) -> None:
    """Kembalikan posisi gulir ke atas.

    Setelah pindah halaman: langsung melompat, karena isinya sudah berganti.
    halus=True (tombol "Ubah asumsi"): bergulir pelan ke panel asumsi di atas.
    """
    # "auto" mengikuti scroll-behavior: smooth di gaya.css (dan pilihan kurangi gerak).
    # Gulir halus ditunda sebentar: kalau dimulai saat Streamlit masih menggambar ulang
    # halaman, gulirnya terputus di tengah jalan.
    cara, tunda = ("auto", 150) if halus else ("instant", 0)
    st.html(
        "<script>setTimeout(() => document.querySelector('[data-testid=stMain]')"
        f"?.scrollTo({{top: 0, behavior: '{cara}'}}), {tunda});</script>",
        unsafe_allow_javascript=True,
    )


# ---------------------------------------------------------------------------
# Logo dan ikon (SVG garis tipis)
# ---------------------------------------------------------------------------

LOGO = (
    '<svg class="logo-svg" viewBox="0 8.0 275.0 121.5" fill="currentColor" role="img" aria-label="SIGAP">'
    '<path d="M34.80,53.47 A14.50,11.25 0 1,0 22.00,70.00 A14.50,11.25 0 1,1 9.20,86.53" fill="none" stroke="currentColor" stroke-width="15.0"/>'
    '<path class="i" d="M53.00,40.0 H68.00 V100.0 H53.00 Z"/>'
    '<path class="i" d="M30.50,31.00 C44.50,31.00 60.07,20.07 68.50,13.00" fill="none" stroke="currentColor" stroke-width="8.0" stroke-linecap="round"/>'
    '<path class="i" d="M56.55,11.95 L68.50,13.00 L67.45,24.95" fill="none" stroke="currentColor" stroke-width="8.0" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path fill-rule="evenodd" d="M77.00,70.00 a30.00,30.00 0 1,0 60.00,0 a30.00,30.00 0 1,0 -60.00,0 Z M92.00,70.00 a15.00,15.00 0 1,0 30.00,0 a15.00,15.00 0 1,0 -30.00,0 Z"/>'
    '<path d="M122.00,40.0 H137.00 V105.60 H122.00 Z"/>'
    '<path d="M137.00,105.00 A24.5,24.5 0 0,1 91.28,117.25 L104.27,109.75 A9.5,9.5 0 0,0 122.00,105.00 Z"/>'
    '<path fill-rule="evenodd" d="M146.00,70.00 a30.00,30.00 0 1,0 60.00,0 a30.00,30.00 0 1,0 -60.00,0 Z M161.00,70.00 a15.00,15.00 0 1,0 30.00,0 a15.00,15.00 0 1,0 -30.00,0 Z"/>'
    '<path d="M191.00,40.0 H206.00 V100.0 H191.00 Z"/>'
    '<path d="M215.00,40.0 H230.00 V129.50 H215.00 Z"/>'
    '<path fill-rule="evenodd" d="M215.00,70.00 a30.00,30.00 0 1,0 60.00,0 a30.00,30.00 0 1,0 -60.00,0 Z M230.00,70.00 a15.00,15.00 0 1,0 30.00,0 a15.00,15.00 0 1,0 -30.00,0 Z"/>'
    "</svg>"
)


def _ikon(isi: str, ukuran: int = 18, tebal: float = 2) -> str:
    return (
        f'<svg width="{ukuran}" height="{ukuran}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="{tebal}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{isi}</svg>'
    )


IKON = {
    "centang": _ikon('<path d="M5 12.5l4.5 4.5L19 7.5"/>', 14, 2.8),
    "centang_besar": _ikon('<path d="M5 12.5l4.5 4.5L19 7.5"/>', 20, 2.4),
    "unggah": _ikon('<path d="M12 15V4"/><path d="M7.5 8.5 12 4l4.5 4.5"/><path d="M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>', 22, 1.8),
    "unduh": _ikon('<path d="M12 4v11"/><path d="M7.5 10.5 12 15l4.5-4.5"/><path d="M4 18h16"/>', 15, 2),
    "panah_kanan": _ikon('<path d="M5 12h14M13 6l6 6-6 6"/>', 16, 2.2),
    "panah_kiri": _ikon('<path d="M19 12H5M11 6l-6 6 6 6"/>', 14, 2.2),
    "peringatan": _ikon('<path d="M12 8v5"/><path d="M12 16.5v.5"/><path d="M10.3 3.9 2.6 17.5A2 2 0 0 0 4.3 20.5h15.4a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>', 18, 2.2),
    "kalender": _ikon('<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>', 16, 2),
    "turun": _ikon('<path d="M3 7l6 6 4-4 8 8"/><path d="M21 11v6h-6"/>', 16, 2),
    "naik": _ikon('<path d="M3 17l6-6 4 4 8-8"/><path d="M21 13V7h-6"/>', 16, 2),
    "info": _ikon('<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 7.5v.5"/>', 16, 2.2),
    "lampu": _ikon('<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.4 1 1.1 1 1.9V16h5v-.2c0-.8.4-1.5 1-1.9A6 6 0 0 0 12 3z"/>', 16, 2),
    "putar": _ikon('<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M21 3v5h-5M3 21v-5h5"/>', 16, 2),
}


# ---------------------------------------------------------------------------
# Latar halaman: cahaya biru dan emas, dan montase foto UMKM di halaman awal
# ---------------------------------------------------------------------------

def latar(foto: bool = False) -> None:
    """Latar tetap di belakang halaman. foto=True menambah montase foto UMKM (jika ada)."""
    montase = ""
    if foto:
        daftar = sorted(FOLDER_FOTO.glob("*.jpg"))[:5]
        if daftar:
            gambar = "".join(f'<img src="app/static/foto/{esc(f.name)}" alt="">' for f in daftar)
            montase = f'<div class="montase">{gambar}</div>'
    kelas = "sg-latar dengan-foto" if montase else "sg-latar"
    tampil(f'<div class="{kelas}" aria-hidden="true">{montase}<i class="g1"></i><i class="g2"></i><i class="g3"></i><i class="g4"></i></div>')


# ---------------------------------------------------------------------------
# Format angka singkat untuk kartu (gaya Indonesia)
# ---------------------------------------------------------------------------

def ribuan(angka: float) -> str:
    """10000 -> '10.000'."""
    return f"{round(angka):,}".replace(",", ".")


def rupiah_penuh(nilai: float) -> str:
    """45000000 -> 'Rp45.000.000'."""
    tanda = "−" if nilai < 0 else ""
    return f"{tanda}Rp{ribuan(abs(nilai))}"


def rupiah_jt(nilai: float, desimal: bool = False) -> str:
    """Rupiah dalam juta untuk kartu: 87000000 -> 'Rp87 jt', -11600000 -> '−Rp12 jt'.

    desimal=True menulis satu angka di belakang koma: 'Rp48,6 jt'.
    """
    juta = abs(nilai) / 1_000_000
    if desimal and round(juta, 1) != round(juta):
        teks = f"{juta:.1f}".replace(".", ",")
    else:
        teks = ribuan(juta)
    tanda = "−" if nilai < 0 and teks not in ("0", "0,0") else ""
    return f"{tanda}Rp{teks} jt"


def persen_bulat(peluang: float) -> int:
    """Peluang 0-1 menjadi persen bulat ke bawah (0,8975 -> 89), sesuai aturan kesimpulan."""
    return int(peluang * 100 + 1e-9)


NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def tanggal_singkat(tanggal, tahun: bool = True) -> str:
    """'2026-09-01' -> '1 Sep 2026' (atau '1 Sep' jika tahun=False)."""
    t = pd.Timestamp(tanggal)
    teks = f"{t.day} {NAMA_BULAN[t.month - 1]}"
    return f"{teks} {t.year}" if tahun else teks


def bulan_singkat(tanggal) -> str:
    """'2025-12-01' -> 'Des 2025'."""
    t = pd.Timestamp(tanggal)
    return f"{NAMA_BULAN[t.month - 1]} {t.year}"


def teks_bulan(median: float | None) -> str:
    """Median bulan balik modal untuk tabel: 'bulan ke-10', atau 'tidak balik modal'."""
    return "tidak balik modal" if median is None else f"bulan ke-{format_bulan(median)}"
