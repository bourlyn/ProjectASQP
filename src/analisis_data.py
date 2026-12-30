import csv
from collections import Counter, defaultdict
from pathlib import Path

from baca_data import (
    DAFTAR_KATEGORI,
    SENTIMEN_KE_KATA,
    baca_file_dataset,
    ubah_quad_ke_parafrase,
)

# Menentukan lokasi folder proyek otomatis (folder di atas src/)
FOLDER_PROYEK = Path(__file__).resolve().parent.parent
FOLDER_DATA = FOLDER_PROYEK / "data"
FOLDER_OUTPUT = FOLDER_PROYEK / "output"

DAFTAR_DATASET = ["rest15", "rest16"]
DAFTAR_SPLIT = ["train", "dev", "test"]


def simpan_csv(nama_file, daftar_kolom, semua_baris):
    """Simpan list dict/list ke CSV agar rapi dibuka di Excel (utf-8-sig)."""
    path_tujuan = FOLDER_OUTPUT / nama_file
    with open(path_tujuan, "w", encoding="utf-8-sig", newline="") as file:
        penulis = csv.writer(file)
        penulis.writerow(daftar_kolom)
        penulis.writerows(semua_baris)
    print(f"  [OK] {nama_file} ({len(semua_baris)} baris)")


def jalankan_analisis():
    FOLDER_OUTPUT.mkdir(parents=True, exist_ok=True)

    baris_semua_kalimat = []
    baris_semua_quad = []
    baris_anomali = []
    baris_overlap = []
    teks_ringkasan = []

    # Hitung distribusi 13 kategori: kategori_counter[kategori][f"{ds}_{split}"] = jumlah
    hitung_kategori = defaultdict(Counter)
    # Simpan himpunan kalimat untuk cek duplikat & overlap
    kalimat_per_split = {}

    for dataset in DAFTAR_DATASET:
        teks_ringkasan.append("=" * 65)
        teks_ringkasan.append(f"DATASET: {dataset.upper()}")
        teks_ringkasan.append("=" * 65)

        for split in DAFTAR_SPLIT:
            path_file = FOLDER_DATA / dataset / f"{split}.txt"
            data = baca_file_dataset(path_file)

            hitung_pol = Counter()
            hitung_kalimat = Counter()
            jumlah_quad_total = 0
            jumlah_aspek_implisit = 0
            jumlah_multi_quad = 0
            jumlah_multi_kata_opini = 0
            panjang_kalimat = []
            panjang_parafrase = []

            for item in data:
                no_baris = item["nomor_baris"]
                kalimat = item["kalimat"]
                daftar_quad = item["daftar_quad"]
                parafrase = ubah_quad_ke_parafrase(daftar_quad)

                hitung_kalimat[kalimat] += 1
                jml_kata_kalimat = len(kalimat.split())
                jml_kata_parafrase = len(parafrase.split())
                punya_implisit = any(q[0] == "NULL" for q in daftar_quad)

                panjang_kalimat.append(jml_kata_kalimat)
                panjang_parafrase.append(jml_kata_parafrase)
                if len(daftar_quad) > 1:
                    jumlah_multi_quad += 1

                # Simpan 1 baris untuk SEMUA kalimat
                baris_semua_kalimat.append([
                    dataset,
                    split,
                    no_baris,
                    jml_kata_kalimat,
                    len(daftar_quad),
                    "Ya" if punya_implisit else "Tidak",
                    jml_kata_parafrase,
                    kalimat,
                    parafrase,
                ])

                # Cek quad duplikat di dalam kalimat yang sama
                sudah_dilihat = set()
                for no_quad, quad in enumerate(daftar_quad, start=1):
                    at, ac, sp, ot = quad
                    kunci_quad = (at, ac, sp, ot)
                    if kunci_quad in sudah_dilihat:
                        baris_anomali.append([
                            dataset, split, no_baris,
                            "quad_duplikat_dalam_kalimat", str(quad), kalimat
                        ])
                    sudah_dilihat.add(kunci_quad)

                    # Pisahkan entity & attribute agar mudah dianalisis
                    bagian_kat = ac.split(" ", maxsplit=1)
                    entity = bagian_kat[0] if len(bagian_kat) > 0 else ""
                    attribute = bagian_kat[1] if len(bagian_kat) > 1 else ""

                    implisit_str = "Ya" if at == "NULL" else "Tidak"
                    jml_kata_opini = len(ot.split()) if ot != "NULL" else 0

                    jumlah_quad_total += 1
                    hitung_pol[sp] += 1
                    hitung_kategori[ac][f"{dataset}_{split}"] += 1
                    if at == "NULL":
                        jumlah_aspek_implisit += 1
                    if jml_kata_opini > 1:
                        jumlah_multi_kata_opini += 1

                    # Simpan 1 baris untuk SEMUA quad
                    baris_semua_quad.append([
                        dataset, split, no_baris, no_quad,
                        at, implisit_str, entity, attribute, ac,
                        sp, ot, jml_kata_opini, kalimat
                    ])

                    # Cek berbagai anomali penting
                    if ac not in DAFTAR_KATEGORI:
                        baris_anomali.append([
                            dataset, split, no_baris,
                            "kategori_tidak_dikenal", str(quad), kalimat
                        ])
                    if sp not in SENTIMEN_KE_KATA:
                        baris_anomali.append([
                            dataset, split, no_baris,
                            "sentimen_tidak_dikenal", str(quad), kalimat
                        ])
                    if any(kata in teks for teks in (at, ac, ot) for kata in (" is ", " because ", "[SSEP]")):
                        baris_anomali.append([
                            dataset, split, no_baris,
                            "mengandung_pemisah_parafrase", str(quad), kalimat
                        ])
                    if at.lower() == "it":
                        baris_anomali.append([
                            dataset, split, no_baris,
                            "aspek_bernama_it", str(quad), kalimat
                        ])
                    if at != "NULL" and at.lower() not in kalimat.lower():
                        baris_anomali.append([
                            dataset, split, no_baris,
                            "aspek_tidak_ada_di_kalimat", str(quad), kalimat
                        ])
                    if ot != "NULL" and ot.lower() not in kalimat.lower():
                        baris_anomali.append([
                            dataset, split, no_baris,
                            "opini_tidak_ada_di_kalimat", str(quad), kalimat
                        ])

            # Cek duplikat di dalam split yang sama
            kalimat_per_split[(dataset, split)] = set(hitung_kalimat.keys())
            for kal, jml in hitung_kalimat.items():
                if jml > 1:
                    baris_overlap.append([
                        "duplikat_dalam_split", f"{dataset}/{split}", jml, kal
                    ])

            # Susun ringkasan statistik untuk split ini
            n_kal = len(data)
            teks_ringkasan.append(f"\n--- {split.upper()} ---")
            teks_ringkasan.append(f"  Jumlah kalimat        : {n_kal} (multi-quad: {jumlah_multi_quad} / {jumlah_multi_quad/n_kal*100:.1f}%)")
            teks_ringkasan.append(f"  Jumlah quad           : {jumlah_quad_total} (rata-rata {jumlah_quad_total/n_kal:.2f} quad/kalimat)")
            teks_ringkasan.append(
                f"  Sentimen              : positive={hitung_pol['positive']} ({hitung_pol['positive']/jumlah_quad_total*100:.1f}%), "
                f"neutral={hitung_pol['neutral']} ({hitung_pol['neutral']/jumlah_quad_total*100:.1f}%), "
                f"negative={hitung_pol['negative']} ({hitung_pol['negative']/jumlah_quad_total*100:.1f}%)"
            )
            teks_ringkasan.append(f"  Aspek implisit (NULL) : {jumlah_aspek_implisit} ({jumlah_aspek_implisit/jumlah_quad_total*100:.1f}%)")
            teks_ringkasan.append(f"  Opini multi-kata      : {jumlah_multi_kata_opini} ({jumlah_multi_kata_opini/jumlah_quad_total*100:.1f}%)")
            teks_ringkasan.append(f"  Panjang kalimat (kata): min={min(panjang_kalimat)}, rata-rata={sum(panjang_kalimat)/n_kal:.1f}, max={max(panjang_kalimat)}")
            teks_ringkasan.append(f"  Panjang parafrase     : min={min(panjang_parafrase)}, rata-rata={sum(panjang_parafrase)/n_kal:.1f}, max={max(panjang_parafrase)}")

        # Cek overlap antar split dalam 1 dataset
        for s1, s2 in [("train", "dev"), ("train", "test"), ("dev", "test")]:
            irisan = sorted(kalimat_per_split[(dataset, s1)] & kalimat_per_split[(dataset, s2)])
            teks_ringkasan.append(f"\n  Overlap {s1} & {s2}: {len(irisan)} kalimat")
            for kal in irisan:
                baris_overlap.append([
                    "overlap_antar_split", f"{dataset}: {s1} & {s2}", 2, kal
                ])
        teks_ringkasan.append("")

    # Cek overlap lintas dataset (rest15 vs rest16)
    semua_r15 = set().union(*(kalimat_per_split[("rest15", s)] for s in DAFTAR_SPLIT))
    semua_r16 = set().union(*(kalimat_per_split[("rest16", s)] for s in DAFTAR_SPLIT))
    irisan_lintas = sorted(semua_r15 & semua_r16)
    teks_ringkasan.append("=" * 65)
    teks_ringkasan.append(f"OVERLAP ANTAR DATASET (rest15 vs rest16): {len(irisan_lintas)} dari {len(semua_r15)} kalimat unik rest15")
    teks_ringkasan.append("=" * 65)
    for kal in irisan_lintas:
        baris_overlap.append([
            "overlap_rest15_dan_rest16", "rest15 & rest16", 2, kal
        ])

    # Susun tabel distribusi 13 kategori
    baris_kategori = []
    semua_kat = sorted(set(DAFTAR_KATEGORI) | set(hitung_kategori.keys()))
    for ac in semua_kat:
        bagian = ac.split(" ", maxsplit=1)
        entity = bagian[0] if len(bagian) > 0 else ""
        attribute = bagian[1] if len(bagian) > 1 else ""
        c = hitung_kategori[ac]
        r15_tot = c["rest15_train"] + c["rest15_dev"] + c["rest15_test"]
        r16_tot = c["rest16_train"] + c["rest16_dev"] + c["rest16_test"]
        baris_kategori.append([
            ac, entity, attribute,
            c["rest15_train"], c["rest15_dev"], c["rest15_test"], r15_tot,
            c["rest16_train"], c["rest16_dev"], c["rest16_test"], r16_tot,
        ])
    # Urutkan dari kategori terbanyak di rest16
    baris_kategori.sort(key=lambda row: row[-1], reverse=True)

    # Simpan semua hasil ke folder output/
    print("Menyimpan hasil analisis ke folder output/ ...")
    path_ringkasan = FOLDER_OUTPUT / "ringkasan_statistik.txt"
    path_ringkasan.write_text("\n".join(teks_ringkasan), encoding="utf-8")
    print(f"  [OK] ringkasan_statistik.txt")

    simpan_csv(
        "semua_kalimat.csv",
        ["dataset", "split", "nomor_baris", "jumlah_kata_kalimat", "jumlah_quad",
         "punya_aspek_implisit", "jumlah_kata_parafrase", "kalimat", "target_parafrase"],
        baris_semua_kalimat,
    )
    simpan_csv(
        "semua_quad.csv",
        ["dataset", "split", "nomor_baris", "nomor_quad", "aspect_term", "aspek_implisit",
         "entity", "attribute", "aspect_category", "sentiment_polarity", "opinion_term",
         "jumlah_kata_opini", "kalimat"],
        baris_semua_quad,
    )
    simpan_csv(
        "distribusi_kategori.csv",
        ["aspect_category", "entity", "attribute",
         "rest15_train", "rest15_dev", "rest15_test", "rest15_total",
         "rest16_train", "rest16_dev", "rest16_test", "rest16_total"],
        baris_kategori,
    )
    simpan_csv(
        "kalimat_duplikat_dan_overlap.csv",
        ["jenis_temuan", "lokasi", "jumlah_muncul", "kalimat"],
        baris_overlap,
    )
    simpan_csv(
        "daftar_anomali_data.csv",
        ["dataset", "split", "nomor_baris", "jenis_anomali", "detail_quad", "kalimat"],
        baris_anomali,
    )
    print("\nSelesai! Buka folder 'output/' untuk membaca semua hasilnya.")


if __name__ == "__main__":
    jalankan_analisis()