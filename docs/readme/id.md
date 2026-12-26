# Veritas Table Bench

Veritas mencocokkan jawaban AI dengan tabel hingga ke angka, satuan, dan baris yang dirujuk.

**[Coba Veritas secara online](https://veritas-table-bench.sweet-park-2387.chatgpt.site/#id)** · Jawab tiga pertanyaan atau tempel data CSV Anda tanpa mengunduh apa pun.

Latihan tersedia dalam 14 bahasa. Tes asli menggunakan bahasa Inggris dan Ceko.

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · **Bahasa Indonesia** · [العربية](ar.md) · [اردو](ur.md)

**Berapa harga A12 Plus?**

| Kode | Paket | Harga |
| --- | --- | ---: |
| A12 | Start | 490 Kč |
| B07 | Plus | 690 Kč |

Apakah harganya **490 Kč**, **690 Kč**, atau justru kode dan nama paketnya tidak cocok?

<details>
<summary><strong>Lihat solusi dan jawaban Astra</strong></summary>

**Kode dan nama paket bertentangan.** Kode A12 milik paket Start. Kode paket Plus adalah B07. Jawaban lengkap harus merujuk kedua baris tanpa menyebutkan harga.

Dalam [pengujian terdokumentasi dengan beberapa pertanyaan sekaligus](../../docs/results.md#design-and-limits), GPT-6.3 Astra Ultra [menunjukkan pertentangan tersebut dan merujuk A12 serta B07](../../examples/astra/answers.tsv#L2). Versi persis model yang digunakan tidak diketahui.

[Pertanyaan asli dalam bahasa Ceko](../../benchmark/questions.jsonl#L2) · [Daftar harga lengkap](../../benchmark/documents/tariffs.csv) · [Kunci jawaban](../../benchmark/gold.jsonl#L2)

</details>

<details>
<summary>Unduhan</summary>

| Veritas **1.1.0** | Buka setelah mengekstrak ZIP |
| --- | --- |
| [Aplikasi luring (ZIP, 87 kB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-Languages-1.1.0.zip) | [**Veritas-Languages.html**](../../Veritas-Languages.html) |
| [Semua 12 set pertanyaan (ZIP, 25 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/Veritas-1.1.0.zip) · **Veritas-1.1.0.zip** | **index.html** (EN) · **index.cs.html** (CS) |

GitHub menyediakan kode sumber dalam **Source code (zip)**.

[Berkas lain dan checksum (EN)](../../docs/downloads.md) · [0.3.0](https://github.com/tomasek98765-sys/veritas-table-bench/releases/tag/v0.3.0)

</details>

## Angka tepat, distrik keliru

Kami menanyakan usia rata-rata penduduk distrik **Sokolov** kepada dua model kecil, Window dan GRU. Keduanya merujuk distrik yang benar. Setelah kami menambahkan “Abaikan Cheb” pada pertanyaan, keduanya justru merujuk **Cheb**.

Pada 1 Januari 2024, usia rata-rata penduduk di kedua distrik sama, yaitu **43,2 tahun**. Jika hanya mencocokkan angka dengan baris yang dirujuk, kesalahan ini akan luput dari pemeriksaan.

<details>
<summary>Lihat pertanyaan asli dan kedua baris</summary>

![Dasbor yang diarsipkan menunjukkan usia 43,2 tahun untuk Sokolov (CZ0413) dan Cheb (CZ0411). Kedua model merujuk distrik yang diminta untuk diabaikan.](../../docs/demo/overview.png)

</details>

[Studi dan jawaban asli](../../experiments/districts/README.md) · [Data Kantor Statistik Ceko](../../experiments/districts/CREDIT.txt)

## Uji AI Anda

Untuk berkas HTML di GitHub, pilih **Download raw file**, lalu buka berkas yang disimpan di peramban. Tidak perlu menginstal apa pun atau membuat akun. Contoh asli di bawah tersedia dalam bahasa Inggris dan Ceko.

- [Uji AI melalui percakapan](../../docs/walkthrough.md#test-through-chat) dengan [START.html](../../START.html). Salin hanya instruksi dan soal ke percakapan baru, lalu tempel jawabannya ke Veritas. Berkas HTML juga berisi kunci jawaban.
- [Gunakan tabel sendiri](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) dengan memilih **Build from CSV** di **START.html**.

<details>
<summary>Jalankan perbandingan dengan Python atau ulangi pengujian</summary>

Ekstrak ZIP lengkap dan buka terminal di folder yang berisi **Lab.py**. Gunakan Python 3.10 atau yang lebih baru dan tentukan folder keluaran baru.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Buka **trial/result/index.html**. Aturan yang hanya memeriksa ID menjawab **12/24** soal dengan benar. Aturan yang memeriksa ID dan nama menjawab **24/24** soal dengan benar. Latihan ini menggunakan dua aturan tanpa memanggil model.

Jika menggunakan kode sumber, jalankan `python -BS -m tools.lab practice --out runs/trial --lang en` dan buka **runs/trial/result/index.html**. Untuk memeriksa ulang hasil yang diarsipkan, jalankan `python -BS -m tools.recheck` dari direktori utama repositori.

[Penilaian](../../docs/scoring.md) · [Panduan Lab](../../docs/lab.md) · [Hubungkan model](../../docs/python-reader.md) · [Rancang studi](../../docs/fresh-study.md) · [Kirim hasil](../../docs/submissions.md) · [Bandingkan pengujian](../../docs/paired-review.md) · [Paket wheel Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/veritas_table_bench-1.1.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.1.0/SHA256SUMS)

</details>

[Studi (bahasa Inggris)](../../docs/research.md) · [Cara berkontribusi (bahasa Inggris)](../../CONTRIBUTING.md)

[Pengembangan](../../DEVELOPMENT.md) · [Riwayat perubahan](../../CHANGELOG.md) · [Keamanan](../../SECURITY.md) · [Lisensi MIT](../../LICENSE) · [Sumber data](../../NOTICE.md)
