"""Tes asap untuk app.py memakai AppTest bawaan Streamlit (tanpa membuka browser).

Tes ini menelusuri alur halaman seperti pengguna: pembuka, unggah, data,
proses, hasil (empat tab), juga jalur galat saat file yang diunggah rusak.
"""

from pathlib import Path

from streamlit.testing.v1 import AppTest

AKAR = Path(__file__).parent.parent
APP = str(AKAR / "app.py")
FOLDER_CONTOH = AKAR / "data" / "contoh"
NAMA_FILE = ["penjualan_harian.csv", "menu.csv", "resep.csv", "harga_bahan.csv", "biaya_cabang.csv"]


def _buka() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    return at


def _teks_halaman(at: AppTest) -> str:
    """Gabungan semua teks markdown di halaman, untuk dicari isinya."""
    return " ".join(m.value for m in at.markdown)


def _file_contoh() -> list[tuple[str, bytes, str]]:
    return [(nama, (FOLDER_CONTOH / nama).read_bytes(), "text/csv") for nama in NAMA_FILE]


def _sampai_halaman_data(at: AppTest) -> AppTest:
    at.button(key="biru_mulai").click().run()           # pembuka -> unggah
    at.button(key="biru_contoh").click().run()          # pakai data contoh -> data
    return at


def _sampai_halaman_hasil(at: AppTest) -> AppTest:
    _sampai_halaman_data(at)
    at.segmented_control(key="n_skenario").set_value(1_000).run()   # lebih cepat untuk tes
    at.button(key="putih_jalankan").click().run()       # data -> proses
    at.button(key="putih_lihat").click().run()          # proses -> hasil
    return at


def test_halaman_pembuka_tampil_tanpa_error():
    at = _buka()
    assert not at.exception
    assert at.session_state["halaman"] == "pembuka"
    assert at.button(key="biru_mulai").label == "Mulai sekarang"
    assert "Ukur kelayakan cabang baru" in _teks_halaman(at)


def test_pembuka_menampilkan_logo_umkm_peserta_riset():
    from halaman.pembuka import UMKM_MITRA

    # Setiap logo di daftar benar-benar ada filenya.
    for _, berkas in UMKM_MITRA:
        assert (AKAR / "static" / "logo-umkm" / berkas).exists(), berkas

    teks = _teks_halaman(_buka())
    assert "UMKM yang berpartisipasi dalam riset SIGAP" in teks
    for nama, berkas in UMKM_MITRA:
        assert f"app/static/logo-umkm/{berkas}" in teks
    # Pita ditulis dua kali supaya geraknya tidak putus; salinan kedua disembunyikan dari pembaca layar.
    assert teks.count('class="mitra-grup"') == 2
    assert 'class="mitra-grup" aria-hidden="true"' in teks


def test_alur_data_contoh_sampai_hasil():
    at = _sampai_halaman_data(_buka())
    assert not at.exception
    assert at.session_state["halaman"] == "data"
    assert "Memakai data contoh" in _teks_halaman(at)

    at.segmented_control(key="n_skenario").set_value(1_000).run()
    at.button(key="putih_jalankan").click().run()
    assert not at.exception
    assert at.session_state["halaman"] == "proses"
    assert at.session_state["hasil"] is not None        # hasil sudah dihitung sebelum animasi

    at.button(key="putih_lihat").click().run()
    assert not at.exception
    assert at.session_state["halaman"] == "hasil"
    # Data contoh dengan asumsi bawaan (50%-90%, 24 bulan) berstatus "Layak".
    assert "Cabang baru layak dibuka" in _teks_halaman(at)


def test_batalkan_di_halaman_proses_kembali_ke_data():
    at = _sampai_halaman_data(_buka())
    at.button(key="putih_jalankan").click().run()
    at.button(key="garis_batal").click().run()
    assert not at.exception
    assert at.session_state["halaman"] == "data"
    assert at.session_state["hasil"] is None


def test_keempat_tab_hasil_tampil_tanpa_error():
    at = _sampai_halaman_hasil(_buka())
    harapan = {
        "Uji skenario": "Cabai naik 2x",
        "Faktor berpengaruh": "Penjualan cabang",
        "Cara kerja": "Rumus inti per bulan",
        "Ringkasan": "Kas akhir, dari buruk sampai baik",
    }
    for tab, teks in harapan.items():
        at.segmented_control(key="tab_hasil").set_value(tab).run()
        assert not at.exception, tab
        assert teks in _teks_halaman(at), tab


def test_asumsi_diubah_menandai_hasil_lama():
    at = _sampai_halaman_hasil(_buka())
    assert "Asumsi sudah diubah" not in _teks_halaman(at)

    at.segmented_control(key="n_bulan").set_value(12).run()   # diubah, belum dijalankan ulang
    assert not at.exception
    assert "Asumsi sudah diubah" in _teks_halaman(at)
    assert at.button(key="putih_ulang").label == "Jalankan ulang"

    at.button(key="putih_ulang").click().run()
    assert not at.exception
    assert "Asumsi sudah diubah" not in _teks_halaman(at)
    assert at.session_state["hasil"]["asumsi"].n_bulan == 12


def test_performa_rendah_menghasilkan_kesimpulan_lain():
    at = _sampai_halaman_data(_buka())
    at.segmented_control(key="n_skenario").set_value(1_000)
    at.slider(key="performa").set_value((30, 40))       # cabang jauh lebih sepi dari outlet lama
    at.button(key="putih_jalankan").click().run()
    at.button(key="putih_lihat").click().run()
    assert not at.exception
    assert "Belum layak" in _teks_halaman(at)


def test_unggah_lima_file_benar_lalu_periksa_data():
    at = _buka()
    at.button(key="biru_mulai").click().run()
    at.file_uploader[0].set_value(_file_contoh()).run()
    assert not at.exception
    assert "Kelima file berhasil diunggah" in _teks_halaman(at)

    at.button(key="biru_periksa").click().run()
    assert not at.exception
    assert at.session_state["halaman"] == "data"
    assert at.session_state["sumber"] == "unggah"


def test_unggah_file_rusak_menampilkan_laporan_galat():
    at = _buka()
    at.button(key="biru_mulai").click().run()
    berkas = _file_contoh()
    berkas[1] = ("menu.csv", b"menu,harga,biaya_lain_per_porsi\nAyam Geprek,20000,1500\n", "text/csv")
    at.file_uploader[0].set_value(berkas).run()
    assert not at.exception
    assert "menu.csv" in _teks_halaman(at)
    assert at.button(key="biru_periksa_mati").disabled  # belum bisa lanjut

    at.button(key="hantu_laporan").click().run()
    assert not at.exception
    assert at.session_state["halaman"] == "galat"
    assert "harga_jual" in _teks_halaman(at)            # nama kolom yang hilang disebut


def test_halaman_data_tanpa_data_dialihkan_ke_unggah():
    at = _buka()
    at.session_state["halaman"] = "hasil"               # lompat langsung tanpa data
    at.run()
    assert not at.exception
    assert at.session_state["halaman"] == "unggah"


def test_halaman_panduan_tampil_tanpa_error():
    at = _buka()
    at.session_state["halaman"] = "panduan"
    at.run()
    assert not at.exception
    assert "Siap mencoba?" in _teks_halaman(at)


def test_bilah_ringkas_punya_aksi_yang_sama_dengan_panel():
    """Bilah ringkas (muncul saat halaman digulir) bisa menjalankan simulasi
    dan menjalankan ulang, sama seperti tombol di panel biru."""
    at = _sampai_halaman_data(_buka())
    at.segmented_control(key="n_skenario").set_value(1_000).run()
    assert "Performa 50–90%" in _teks_halaman(at)
    at.button(key="ringkas_jalankan").click().run()      # data -> proses
    assert at.session_state["halaman"] == "proses"
    at.button(key="ringkas_lihat").click().run()          # proses -> hasil
    assert at.session_state["halaman"] == "hasil"

    at.segmented_control(key="n_bulan").set_value(12).run()
    at.button(key="ringkas_ulang_basi").click().run()     # jalankan ulang dari bilah
    assert at.session_state["halaman"] == "hasil"
    assert at.session_state["hasil"]["asumsi"].n_bulan == 12
    assert at.button(key="ringkas_ulang").label == "Jalankan ulang"   # hasil sudah sesuai lagi

    at.button(key="ringkas_ubah").click().run()           # hanya menggulir, halaman tetap
    assert at.session_state["halaman"] == "hasil"
    assert not at.exception
