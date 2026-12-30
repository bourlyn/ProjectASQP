import ast
from pathlib import Path

# Aturan proyeksi sesuai paper ASQP (Zhang et al., EMNLP 2021)
SENTIMEN_KE_KATA = {
    "positive": "great",
    "neutral": "ok",
    "negative": "bad",
}

# 13 kategori resmi SemEval-2015/2016 (format: entity attribute)
DAFTAR_KATEGORI = [
    "location general",
    "food prices",
    "food quality",
    "food general",
    "ambience general",
    "service general",
    "restaurant prices",
    "drinks prices",
    "restaurant miscellaneous",
    "drinks quality",
    "drinks style_options",
    "restaurant general",
    "food style_options",
]


def baca_file_dataset(path_file):
    """
    Membaca 1 file dataset (misal: data/rest15/train.txt).
    Format tiap baris: kalimat #### [[at, ac, sp, ot], ...]
    Mengembalikan list dictionary berisi nomor baris, kalimat, dan daftar quad.
    """
    semua_data = []
    with open(path_file, "r", encoding="utf-8") as file:
        for nomor_baris, baris in enumerate(file, start=1):
            baris = baris.strip()
            if not baris:
                continue

            kalimat, teks_quad = baris.split("####")
            daftar_quad = ast.literal_eval(teks_quad)

            semua_data.append({
                "nomor_baris": nomor_baris,
                "kalimat": kalimat.strip(),
                "daftar_quad": daftar_quad,
            })
    return semua_data


def ubah_quad_ke_parafrase(daftar_quad):
    """
    Mengubah list quad [at, ac, sp, ot] menjadi kalimat parafrase
    sesuai template paper: '{ac} is {kata_sentimen} because {at} is {ot}'
    """
    potongan = []
    for aspect_term, aspect_category, sentiment, opinion_term in daftar_quad:
        kata_sentimen = SENTIMEN_KE_KATA.get(sentiment, sentiment)
        aspek = "it" if aspect_term == "NULL" else aspect_term
        potongan.append(f"{aspect_category} is {kata_sentimen} because {aspek} is {opinion_term}")
    return " [SSEP] ".join(potongan)


# Hanya dijalankan kalau kamu mengetik: python src/baca_data.py
# Tidak ikut jalan kalau file ini di-import oleh analisis_dataset.py
if __name__ == "__main__":
    folder_proyek = Path(__file__).resolve().parent.parent
    contoh_path = folder_proyek / "data" / "rest15" / "train.txt"

    data = baca_file_dataset(contoh_path)
    print(f"Berhasil membaca {len(data)} kalimat dari {contoh_path.name}")
    print("Contoh baris ke-1:")
    print("  Kalimat  :", data[0]["kalimat"])
    print("  Quad     :", data[0]["daftar_quad"])
    print("  Parafrase:", ubah_quad_ke_parafrase(data[0]["daftar_quad"]))