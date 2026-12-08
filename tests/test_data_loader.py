"""Tes untuk sigap/data_loader.py."""

import io
from pathlib import Path

import pandas as pd
import pytest

from sigap.data_loader import muat_data_contoh, muat_data_usaha, periksa_per_file

FOLDER_CONTOH = Path(__file__).parent.parent / "data" / "contoh"

# 12 bulan harga: Desember 2025 sampai November 2026.
BULAN_12 = ["2025-12-01"] + [f"2026-{bulan:02d}-01" for bulan in range(1, 12)]


def _penjualan_csv(n_hari: int = 14) -> str:
    baris = ["tanggal,menu,porsi"]
    for hari in range(1, n_hari + 1):
        baris.append(f"2026-09-{hari:02d},Ayam Geprek,50")
        baris.append(f"2026-09-{hari:02d},Es Teh Manis,30")
    return "\n".join(baris) + "\n"


def _harga_csv(bulan: list[str]) -> str:
    bahan = {"beras": 15000, "cabai": 60000, "gula": 16000}
    baris = ["tanggal,bahan,harga_per_kg"]
    for tanggal in bulan:
        for nama, harga in bahan.items():
            baris.append(f"{tanggal},{nama},{harga}")
    return "\n".join(baris) + "\n"


MENU = (
    "menu,harga_jual,biaya_lain_per_porsi\n"
    "Ayam Geprek,20000,1500\n"
    "Es Teh Manis,5000,500\n"
)
RESEP = (
    "menu,bahan,gram_per_porsi\n"
    "Ayam Geprek,beras,150\n"
    "Ayam Geprek,cabai,25\n"
    "Es Teh Manis,gula,20\n"
)
BIAYA = (
    "komponen,jenis,nilai\n"
    "Renovasi,modal_awal,40000000\n"
    "Stok awal,modal_awal,5000000\n"
    "Sewa,bulanan,6000000\n"
    "Gaji,bulanan,3000000\n"
)

# Isi lima file yang semuanya valid. Nama kunci = nama argumen muat_data_usaha.
ISI_VALID = {
    "penjualan": _penjualan_csv(),
    "menu": MENU,
    "resep": RESEP,
    "harga_bahan": _harga_csv(BULAN_12),
    "biaya_cabang": BIAYA,
}


def _muat(tmp_path: Path, **ganti: str):
    """Tulis 5 file CSV ke folder sementara (sebagian boleh diganti), lalu muat."""
    isi = {**ISI_VALID, **ganti}
    lokasi = {}
    for nama, teks in isi.items():
        lokasi[nama] = tmp_path / f"{nama}.csv"
        lokasi[nama].write_text(teks, encoding="utf-8")
    return muat_data_usaha(**lokasi)


def test_data_valid_terbaca(tmp_path):
    data = _muat(tmp_path)
    assert [m.nama for m in data.menu] == ["Ayam Geprek", "Es Teh Manis"]
    assert data.menu[0].harga_jual == 20000
    assert data.menu[0].biaya_lain_per_porsi == 1500
    assert data.menu[0].resep_gram == {"beras": 150.0, "cabai": 25.0}
    assert data.modal_awal == 45_000_000
    assert data.biaya_bulanan == 9_000_000
    assert len(data.penjualan_harian) == 28
    assert pd.api.types.is_datetime64_any_dtype(data.penjualan_harian["tanggal"])
    assert pd.api.types.is_integer_dtype(data.penjualan_harian["porsi"])
    assert len(data.harga_bahan) == 36


def test_riwayat_harga_satu_bulan_boleh(tmp_path):
    data = _muat(tmp_path, harga_bahan=_harga_csv(["2026-11-01"]))
    assert len(data.harga_bahan) == 3


def test_csv_dengan_bom_terbaca(tmp_path):
    """CSV hasil simpan Excel sering diawali karakter BOM."""
    data = _muat(tmp_path, menu="\ufeff" + MENU)
    assert data.menu[0].nama == "Ayam Geprek"


def test_spasi_di_nama_dibuang(tmp_path):
    data = _muat(tmp_path, menu=MENU.replace("Ayam Geprek", " Ayam Geprek "))
    assert data.menu[0].nama == "Ayam Geprek"


def test_kolom_hilang_pesan_jelas(tmp_path):
    menu_tanpa_harga = "menu,biaya_lain_per_porsi\nAyam Geprek,1500\nEs Teh Manis,500\n"
    with pytest.raises(ValueError) as galat:
        _muat(tmp_path, menu=menu_tanpa_harga)
    assert str(galat.value) == "File menu.csv tidak punya kolom 'harga_jual'."


def test_menu_tidak_dikenal_di_penjualan(tmp_path):
    penjualan = _penjualan_csv() + "2026-09-01,Bakso,10\n"
    with pytest.raises(ValueError, match="menu 'Bakso' tidak ada di menu.csv"):
        _muat(tmp_path, penjualan=penjualan)


def test_menu_tidak_dikenal_di_resep(tmp_path):
    with pytest.raises(ValueError, match="File resep.csv: menu 'Bakso' tidak ada di menu.csv"):
        _muat(tmp_path, resep=RESEP + "Bakso,beras,100\n")


def test_bahan_resep_tidak_ada_di_harga_bahan(tmp_path):
    with pytest.raises(ValueError, match="bahan 'teh' tidak ada di harga_bahan.csv"):
        _muat(tmp_path, resep=RESEP + "Es Teh Manis,teh,10\n")


def test_harga_bolong_di_bulan_yang_dipakai(tmp_path):
    harga = _harga_csv(BULAN_12).replace("2026-10-01,cabai,60000\n", "")
    with pytest.raises(ValueError, match="harga 'cabai' tidak tercatat di bulan 2026-10"):
        _muat(tmp_path, harga_bahan=harga)


def test_bulan_lama_di_luar_12_bulan_terakhir_tidak_dicek(tmp_path):
    # Januari 2025 tidak punya harga cabai, tapi sudah di luar 12 bulan terakhir.
    harga = _harga_csv(BULAN_12) + "2025-01-01,beras,14000\n2025-01-01,gula,15000\n"
    data = _muat(tmp_path, harga_bahan=harga)
    assert len(data.harga_bahan) == 38


@pytest.mark.parametrize(
    "kunci, teks, kata_pesan",
    [
        pytest.param("menu", MENU.replace("1500", "-1500"), "tidak boleh negatif", id="angka-negatif"),
        pytest.param("menu", MENU.replace("20000", "0"), "harus lebih dari 0", id="harga-nol"),
        pytest.param("menu", MENU.replace("20000", ""), "kosong", id="angka-kosong"),
        pytest.param("menu", MENU.replace("20000", "dua puluh ribu"), "bukan angka", id="bukan-angka"),
        pytest.param("menu", "", "kosong", id="file-kosong"),
        pytest.param("menu", "menu,harga_jual,biaya_lain_per_porsi\n", "tidak punya baris data", id="hanya-header"),
        pytest.param("menu", MENU + "Ayam Geprek,21000,1500\n", "baris ganda", id="menu-ganda"),
        pytest.param("menu", MENU + "Bakso,15000,1000\n", "belum punya resep", id="menu-tanpa-resep"),
        pytest.param("resep", RESEP + "Ayam Geprek,beras,100\n", "baris ganda", id="resep-ganda"),
        pytest.param(
            "penjualan",
            _penjualan_csv().replace("Ayam Geprek,50", "Ayam Geprek,2.5", 1),
            "bilangan bulat",
            id="porsi-pecahan",
        ),
        pytest.param(
            "penjualan",
            _penjualan_csv().replace("Ayam Geprek,50", "Ayam Geprek,-3", 1),
            "tidak boleh negatif",
            id="porsi-negatif",
        ),
        pytest.param(
            "penjualan",
            _penjualan_csv().replace("2026-09-01", "01/09/2026", 1),
            "YYYY-MM-DD",
            id="format-tanggal-salah",
        ),
        pytest.param(
            "penjualan",
            _penjualan_csv() + "2026-09-01,Ayam Geprek,10\n",
            "baris ganda",
            id="penjualan-ganda",
        ),
        pytest.param("penjualan", _penjualan_csv(13), "minimal 14 hari", id="kurang-14-hari"),
        pytest.param(
            "harga_bahan",
            _harga_csv(BULAN_12) + "2026-11-01,beras,15000\n",
            "baris ganda",
            id="harga-ganda",
        ),
        pytest.param(
            "biaya_cabang",
            BIAYA.replace("bulanan", "tahunan"),
            "hanya boleh",
            id="jenis-biaya-tidak-sah",
        ),
        pytest.param(
            "biaya_cabang",
            "komponen,jenis,nilai\nSewa,bulanan,6000000\n",
            "tidak punya baris dengan jenis 'modal_awal'",
            id="tanpa-modal-awal",
        ),
    ],
)
def test_data_bermasalah_ditolak(tmp_path, kunci, teks, kata_pesan):
    with pytest.raises(ValueError, match=kata_pesan):
        _muat(tmp_path, **{kunci: teks})


def test_file_unggahan_bisa_dibaca_dua_kali():
    """Objek file (seperti hasil st.file_uploader) harus bisa dipakai berulang."""
    sumber = {nama: io.BytesIO(teks.encode("utf-8")) for nama, teks in ISI_VALID.items()}
    data_pertama = muat_data_usaha(**sumber)
    data_kedua = muat_data_usaha(**sumber)  # penunjuk file sudah di akhir
    assert len(data_pertama.menu) == len(data_kedua.menu) == 2


def test_muat_data_contoh_sesuai_spesifikasi():
    data = muat_data_contoh(str(FOLDER_CONTOH))
    assert len(data.menu) >= 1
    assert data.modal_awal == 60_000_000                                  # bagian 5.9
    assert data.biaya_bulanan == pytest.approx(9_900_000, rel=0.02)       # bagian 5.9


# ---------------------------------------------------------------------------
# Laporan pemeriksaan per file (halaman unggah dan halaman galat)
# ---------------------------------------------------------------------------

NAMA_FILE = ["penjualan_harian.csv", "menu.csv", "resep.csv", "harga_bahan.csv", "biaya_cabang.csv"]


def _sumber(**ganti: str) -> dict:
    """Lima file sebagai objek file di memori, seperti hasil unggahan."""
    isi = {**ISI_VALID, **ganti}
    return {nama: io.BytesIO(teks.encode("utf-8")) for nama, teks in isi.items()}


def test_periksa_per_file_semua_lolos():
    assert periksa_per_file(**_sumber()) == {nama: None for nama in NAMA_FILE}


def test_periksa_per_file_menyebut_file_yang_rusak():
    menu_rusak = "menu,harga,biaya_lain_per_porsi\nAyam Geprek,20000,1500\n"
    laporan = periksa_per_file(**_sumber(menu=menu_rusak))
    assert "harga_jual" in laporan["menu.csv"]
    assert [nama for nama, pesan in laporan.items() if pesan] == ["menu.csv"]


def test_periksa_per_file_melewati_file_yang_belum_ada():
    sumber = _sumber()
    sumber["resep"] = None
    laporan = periksa_per_file(**sumber)
    assert "resep.csv" not in laporan
    assert all(pesan is None for pesan in laporan.values())


def test_periksa_per_file_galat_antar_file_dicatat_di_resep():
    laporan = periksa_per_file(**_sumber(resep=RESEP + "Mie Ayam,beras,100\n"))
    assert laporan["resep.csv"] is not None
    assert "Mie Ayam" in laporan["resep.csv"]

