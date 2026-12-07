"""Aplikasi Streamlit SIGAP (Simulasi Gerai dan Analisis Peluang).

File ini hanya mengurus tampilan. Semua hitungan ada di folder sigap/.
Jalankan dengan:  streamlit run app.py
"""

import io
from pathlib import Path

import pandas as pd
import streamlit as st

from sigap.analisis import format_bulan, pita_kas, ringkas
from sigap.data_loader import muat_data_contoh, muat_data_usaha
from sigap.grafik import format_persen, format_rupiah, grafik_kipas, histogram_kas_akhir
from sigap.model import AsumsiSimulasi, DataUsaha
from sigap.simulasi import jalankan_simulasi
from sigap.skenario import jalankan_uji_skenario, tabel_perbandingan

FOLDER_CONTOH = Path(__file__).parent / "data" / "contoh"
FILE_GAYA = Path(__file__).parent / "assets" / "gaya.css"     # desain arah A (Kaca Langit)

# Lima file CSV; urutannya sama dengan argumen muat_data_usaha().
BERKAS_CSV = [
    ("penjualan", "penjualan_harian.csv"),
    ("menu", "menu.csv"),
    ("resep", "resep.csv"),
    ("harga_bahan", "harga_bahan.csv"),
    ("biaya_cabang", "biaya_cabang.csv"),
]

# Kesimpulan -> (ikon, fungsi Streamlit yang membuat kartu berwarna)
TAMPILAN_KESIMPULAN = {
    "Layak": ("✅", st.success),
    "Pikir ulang": ("⚠️", st.warning),
    "Belum layak": ("⛔", st.error),
}


def _ribuan(angka: int) -> str:
    """10000 -> '10.000'."""
    return f"{angka:,}".replace(",", ".")


def _pasang_gaya() -> None:
    """Muat CSS desain dari assets/gaya.css ke halaman (hanya tampilan, tanpa hitungan)."""
    st.html(f"<style>{FILE_GAYA.read_text(encoding='utf-8')}</style>")


# ---------------------------------------------------------------------------
# Membaca data (st.cache_data: hasil bacaan diingat, jadi tidak dibaca ulang
# setiap kali halaman diperbarui)
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def _baca_contoh() -> DataUsaha:
    return muat_data_contoh(str(FOLDER_CONTOH))


@st.cache_data(show_spinner=False)
def _baca_unggahan(isi_berkas: tuple[bytes, ...]) -> DataUsaha:
    """Baca 5 file unggahan. Isi file diterima sebagai bytes supaya bisa diingat oleh cache."""
    return muat_data_usaha(*[io.BytesIO(isi) for isi in isi_berkas])


def _siapkan_data(sumber: str, unggahan: dict) -> DataUsaha | None:
    """Kembalikan DataUsaha, atau None jika data belum siap (pesannya sudah ditampilkan)."""
    try:
        if sumber == "Data contoh":
            return _baca_contoh()
        if any(berkas is None for berkas in unggahan.values()):
            st.info("Unggah kelima file CSV di sidebar, atau pilih 'Data contoh'.")
            return None
        return _baca_unggahan(tuple(berkas.getvalue() for berkas in unggahan.values()))
    except ValueError as galat:       # pesan Bahasa Indonesia dari data_loader
        st.error(f"Data belum bisa dipakai: {galat}")
        return None


# ---------------------------------------------------------------------------
# Bagian-bagian tampilan
# ---------------------------------------------------------------------------

def _tampilkan_hasil(sim: dict) -> None:
    r = sim["ringkasan"]

    ikon, kartu = TAMPILAN_KESIMPULAN[r.kesimpulan]
    kartu(f"### {ikon} {r.kesimpulan}\n{r.penjelasan}")
    st.caption(sim["keterangan"])

    kolom = st.columns(4)
    kolom[0].metric(
        "Peluang balik modal",
        format_persen(r.peluang_balik_modal),
        help="Persentase skenario yang kasnya kembali ke Rp0 atau lebih dalam jangka waktu yang dipilih.",
    )
    median = r.median_bulan_balik_modal
    kolom[1].metric(
        "Perkiraan bulan balik modal",
        "Tidak ada" if median is None else f"Bulan ke-{format_bulan(median)}",
        help="Median: separuh skenario yang balik modal melakukannya lebih cepat dari bulan ini.",
    )
    kolom[2].metric(
        "Kas akhir skenario buruk (p5)",
        format_rupiah(r.kas_akhir_p5),
        help="Hanya 5% skenario yang kas akhirnya lebih buruk dari angka ini.",
    )
    kolom[3].metric(
        "Kas akhir skenario tengah (p50)",
        format_rupiah(r.kas_akhir_p50),
        help="Median kas di bulan terakhir: separuh skenario di atas, separuh di bawah.",
    )

    st.plotly_chart(grafik_kipas(sim["pita"]))
    st.plotly_chart(histogram_kas_akhir(sim["hasil"]))
    st.caption(
        "SIGAP adalah alat bantu keputusan, bukan ramalan pasti. Hasil sangat bergantung pada asumsi "
        "performa cabang baru, dan belum memperhitungkan pesaing, perbedaan lokasi, musim, inflasi "
        "biaya tetap, dan pajak."
    )


def _tampilkan_uji_skenario(data: DataUsaha, asumsi: AsumsiSimulasi) -> None:
    """Bagian uji skenario (spesifikasi bagian 8). Hitungannya ada di sigap/skenario.py."""
    st.subheader("Uji skenario")
    st.write(
        "Bagaimana kalau kondisinya memburuk? Simulasi diulang dengan pengacakan yang sama, "
        "hanya satu hal yang diubah, supaya perbedaannya murni karena perubahan itu."
    )
    if st.button("Jalankan uji skenario", key="uji_skenario"):
        with st.spinner("Menjalankan uji skenario..."):
            st.session_state["uji"] = tabel_perbandingan(jalankan_uji_skenario(data, asumsi))

    if "uji" in st.session_state:
        tabel = st.session_state["uji"].copy()
        # Angka mentah diubah ke format yang mudah dibaca, hanya untuk tampilan.
        tabel["Peluang balik modal"] = [format_persen(p) for p in tabel["Peluang balik modal"]]
        tabel["Median bulan balik modal"] = [
            "Tidak ada" if pd.isna(m) else f"Bulan ke-{format_bulan(m)}"
            for m in tabel["Median bulan balik modal"]
        ]
        tabel["Kas akhir p50"] = [format_rupiah(k) for k in tabel["Kas akhir p50"]]
        st.dataframe(tabel, hide_index=True)
        st.caption(
            "Baris Normal sama dengan hasil di atas. Cabai naik 2x: harga semua jenis cabai dikali 2. "
            "Penjualan turun 30%: porsi terjual dikali 0,7. Biaya bulanan naik 15%: sewa, gaji, dan "
            "biaya tetap lain dikali 1,15."
        )


def _tampilkan_data(data: DataUsaha) -> None:
    with st.expander("Data yang dipakai"):
        st.write(
            f"Modal awal: **{format_rupiah(data.modal_awal)}** · "
            f"Biaya bulanan: **{format_rupiah(data.biaya_bulanan)}**"
        )
        st.subheader("Menu dan resep")
        tabel_menu = pd.DataFrame(
            [
                {
                    "Menu": menu.nama,
                    "Harga jual (Rp)": menu.harga_jual,
                    "Biaya lain per porsi (Rp)": menu.biaya_lain_per_porsi,
                    "Resep (gram per porsi)": "; ".join(f"{b} {g:g}" for b, g in menu.resep_gram.items()),
                }
                for menu in data.menu
            ]
        )
        st.dataframe(tabel_menu, hide_index=True)
        st.subheader("Penjualan harian")
        st.dataframe(data.penjualan_harian, hide_index=True)
        st.subheader("Harga bahan")
        st.dataframe(data.harga_bahan, hide_index=True)


# ---------------------------------------------------------------------------
# Halaman
# ---------------------------------------------------------------------------

st.set_page_config(page_title="SIGAP", page_icon="📊", layout="wide")
_pasang_gaya()
st.title("SIGAP: Simulasi Gerai dan Analisis Peluang")
st.write("Menilai apakah membuka cabang baru layak, dengan simulasi Monte Carlo.")

with st.sidebar:
    st.header("Pengaturan")
    sumber = st.radio("Sumber data", ["Data contoh", "Unggah CSV"], key="sumber")
    unggahan = {}
    if sumber == "Unggah CSV":
        for kunci, nama_file in BERKAS_CSV:
            unggahan[kunci] = st.file_uploader(nama_file, type="csv", key=f"unggah_{kunci}")

    st.subheader("Asumsi simulasi")
    persen_min, persen_max = st.slider(
        "Performa cabang baru dibanding outlet lama",
        min_value=10,
        max_value=150,
        value=(50, 90),
        step=5,
        format="%d%%",
        key="performa",
        help="Cabang baru diasumsikan menjual sekian persen dari outlet lama. "
             "Ini asumsi paling tidak pasti, jadi dipakai sebagai rentang.",
    )
    n_skenario = st.select_slider(
        "Jumlah skenario", options=[1_000, 5_000, 10_000], value=10_000, format_func=_ribuan, key="n_skenario"
    )
    n_bulan = st.select_slider("Jangka waktu (bulan)", options=[12, 24, 36], value=24, key="n_bulan")
    jalankan = st.button("Jalankan Simulasi", type="primary", key="jalankan")

data = _siapkan_data(sumber, unggahan)
if data is None:
    st.stop()

if data.harga_bahan["tanggal"].nunique() == 1:
    st.warning("Riwayat harga bahan hanya 1 bulan, jadi harga dianggap tetap. Tambahkan riwayat yang lebih panjang agar hasilnya lebih realistis.")

if jalankan:
    asumsi = AsumsiSimulasi(
        faktor_min=persen_min / 100,
        faktor_max=persen_max / 100,
        n_skenario=n_skenario,
        n_bulan=n_bulan,
    )
    with st.spinner("Menjalankan simulasi..."):
        hasil = jalankan_simulasi(data, asumsi)
        # Disimpan di session_state supaya tidak hilang saat pengaturan di sidebar digeser.
        st.session_state["simulasi"] = {
            "asumsi": asumsi,                   # dipakai ulang oleh uji skenario
            "hasil": hasil,
            "ringkasan": ringkas(hasil),
            "pita": pita_kas(hasil),
            "keterangan": (
                f"Hasil untuk {_ribuan(n_skenario)} skenario, {n_bulan} bulan, performa cabang "
                f"{persen_min}%-{persen_max}% dari outlet lama ({sumber.lower()})."
            ),
        }
        st.session_state.pop("uji", None)       # hasil uji skenario lama tidak berlaku lagi

if "simulasi" in st.session_state:
    _tampilkan_hasil(st.session_state["simulasi"])
    _tampilkan_uji_skenario(data, st.session_state["simulasi"]["asumsi"])
else:
    st.info("Atur asumsi di sidebar, lalu tekan **Jalankan Simulasi**.")

_tampilkan_data(data)
