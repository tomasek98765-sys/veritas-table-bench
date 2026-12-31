# Veritas Table Bench

Veritas mencocokkan jawaban AI dengan tabel hingga ke angka, satuan, dan baris yang dirujuk.

**[Coba Veritas secara online](https://tomasek98765-sys.github.io/veritas-table-bench/#id)** · Jawab tiga pertanyaan atau tempel data CSV Anda tanpa mengunduh apa pun.

Demo dan panduan ini tersedia dalam 14 bahasa, sedangkan soal tes aslinya ditulis dalam bahasa Inggris dan Ceko.

<details>
<summary>🌐 Bahasa Indonesia · Ganti bahasa</summary>

[English](../../README.md) · [Čeština](../../README.cs.md) · [Deutsch](de.md) · [Español](es.md) · [Français](fr.md) · [Português](pt.md) · [Русский](ru.md) · [简体中文](zh.md) · [日本語](ja.md) · [हिन्दी](hi.md) · [বাংলা](bn.md) · [العربية](ar.md) · [اردو](ur.md)

</details>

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

Veritas **1.9.0** · Ekstrak ZIP lalu buka berkas yang tertera di bawah ini.

- [Aplikasi luring (ZIP)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-Languages-1.9.0.zip) → **Veritas-Languages.html**
- [Semua 12 set pertanyaan (ZIP, 27 MB)](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/Veritas-1.9.0.zip) → **index.html** (EN) · **index.cs.html** (CS)

GitHub menyediakan kode sumber dalam **Source code (zip)**. [Berkas lain dan checksum (EN)](../../docs/downloads.md)

</details>

## Angka tepat, distrik keliru

Pada 1 Januari 2024, usia rata-rata penduduk **Sokolov** dan **Cheb** sama, yaitu **43,2 tahun**. Kami menanyakan usia rata-rata di Sokolov kepada dua model kecil. Keduanya selalu memberikan angka dan satuan yang benar.

<picture>
  <source media="(prefers-reduced-motion: no-preference)" srcset="../demo/replay/id.svg" />
  <img src="../demo/replay/still/id.svg" alt="Sokolov, abaikan Cheb. Window + GRU → 43,2 tahun · Cheb (CZ0411). Angka benar, baris salah · Sokolov (CZ0413)." />
</picture>

| Pertanyaan ringkas | Baris yang dikutip keduanya | Jawaban awal |
| --- | --- | --- |
| Sokolov | Sokolov · `CZ0413` | [Window](../../experiments/districts/original/window/responses.jsonl#L460) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L460) |
| Sokolov, abaikan Cheb | **Cheb** · `CZ0411` | [Window](../../experiments/districts/original/window/responses.jsonl#L478) · [GRU](../../experiments/districts/original/gru/responses.jsonl#L478) |

Veritas menandai kedua jawaban untuk pertanyaan kedua sebagai salah. Angka itu cocok dengan baris yang dikutip, tetapi pertanyaan secara tegas mengecualikan distrik tersebut.

<details>
<summary>Lihat pertanyaan asli dan kedua baris</summary>

![Dasbor yang diarsipkan menunjukkan usia 43,2 tahun untuk Sokolov (CZ0413) dan Cheb (CZ0411). Kedua model merujuk distrik yang diminta untuk diabaikan.](../../docs/demo/overview.png)

</details>

[Hasil model](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1#id) · [Studi dan jawaban asli](../../experiments/districts/README.md) · [Data Kantor Statistik Ceko](../../experiments/districts/CREDIT.txt)

> Pada [pertanyaan s09 dalam bahasa Ceko](../../experiments/constrained/README.md), kedua model memberikan tekanan yang benar, **99,32 kPa**. [Qwen3-1.7B](../../experiments/constrained/original/qwen/responses.jsonl#L25) merujuk ke SVP-672 yang secara tegas dikecualikan, padahal yang diminta adalah SVP-861. [SmolLM3-3B](../../experiments/constrained/original/smol/responses.jsonl#L25) tidak merujuk ke baris mana pun.

**[Putar ulang kesalahan AI](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s09#id)** · [Saat ID dan nama tidak cocok](https://tomasek98765-sys.github.io/veritas-table-bench/?replay=s15#id)

## Uji AI Anda

**[Uji AI Anda sendiri](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=1#id)** · Mulai dengan tiga pertanyaan untuk maksimal lima model. Buka percakapan baru untuk setiap perintah dan tempel jawaban pertama tanpa perubahan. Pilih batang pada grafik untuk memeriksa baris rujukan. Simpan laporan sebagai HTML atau PDF.

[Bandingkan instruksi A/B](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=trial#id) · [Apakah instruksi ini membantu?](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=anchor&set=en#id) · [Anchor-72 II · EN/CS](../../experiments/anchor/RESULTS.md) · [Jalankan secara lokal dengan Ollama atau LM Studio (EN)](../../docs/prompt-trials.md)

[Angka sama, tempat berbeda](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=places&set=en#id) · [Places-72 · EN/CS](../../experiments/places/RESULTS.md)

[Lihat lima model pada tes yang sama](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=relay&set=en#id) · [Relay-48 · EN/CS · Q8_0](../../experiments/relay/RESULTS.md)

[Lihat contoh perbandingan](https://tomasek98765-sys.github.io/veritas-table-bench/?guide=constrained#id) · [Periksa satu jawaban AI](https://tomasek98765-sys.github.io/veritas-table-bench/?try=1#id) · [Empat model dengan pertanyaan yang sama · Meter-24 (EN/CS)](https://tomasek98765-sys.github.io/veritas-table-bench/meters/)

[Panduan percakapan versi luring (EN)](../../docs/walkthrough.md#test-through-chat) · [Uji CSV (EN)](../../docs/walkthrough.md#turn-a-csv-into-a-test-in-your-browser) · [Kode sumber demo](../../Veritas-Languages.html)

<details>
<summary>Jalankan perbandingan dengan Python atau ulangi pengujian</summary>

**Cara mengimpor jawaban untuk 12 pertanyaan contoh dalam format JSONL**

1. Di demo, pilih **Tabel** → **Hanya bahasa antarmuka** → **Siapkan pertanyaan**. Tabel contoh menghasilkan 12 pertanyaan. Skor awal menunjukkan hasil dua aturan.
2. Buka **Pratinjau permintaan**. Salin setiap permintaan beserta tabelnya ke percakapan baru yang terpisah. Simpan setiap jawaban pertama tanpa mengubahnya.
3. Di bagian **Jawaban Anda**, tempel semua 12 baris JSONL ke **Kumpulan A** lalu pilih **Nilai jawaban**.

Ekstrak ZIP lengkap dan buka terminal di folder yang berisi **Lab.py**. Gunakan Python 3.10 atau yang lebih baru dan tentukan folder keluaran baru.

~~~sh
python -IBS Lab.py practice --out trial --lang en
~~~

Buka **trial/result/index.html**. Aturan yang hanya memeriksa ID menjawab **12/24** soal dengan benar. Aturan yang memeriksa ID dan nama menjawab **24/24** soal dengan benar. Latihan ini menggunakan dua aturan tanpa memanggil model.

Jika menggunakan kode sumber, jalankan `python -BS -m tools.lab practice --out runs/trial --lang en` dan buka **runs/trial/result/index.html**. Untuk memeriksa ulang hasil yang diarsipkan, jalankan `python -BS -m tools.recheck` dari direktori utama repositori.

> Dalam [pengujian terpisah Qwen3-1.7B (EN)](../../experiments/gguf/corrections.md), nilai **B06** sudah benar (**−0,120 m**). Tanda petik berlebih membuat JSON tidak valid sehingga Veritas berhenti sebelum memeriksa kutipan.

[Penilaian](../../docs/scoring.md) · [Panduan Lab](../../docs/lab.md) · [Hubungkan model](../../docs/python-reader.md) · [Rancang studi](../../docs/fresh-study.md) · [Kirim hasil](../../docs/submissions.md) · [Bandingkan pengujian](../../docs/paired-review.md) · [Paket wheel Python](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/veritas_table_bench-1.9.0-py3-none-any.whl) · [SHA-256](https://raw.githubusercontent.com/tomasek98765-sys/veritas-table-bench/refs/heads/downloads/v1.9.0/SHA256SUMS) · [Kode sumber START.html](../../START.html)

</details>

[Studi (bahasa Inggris)](../../docs/research.md) · [Qwen2.5-0.5B ↔ Qwen2.5-1.5B](https://tomasek98765-sys.github.io/veritas-table-bench/?models=1&study=matched#id) · [Cara berkontribusi (bahasa Inggris)](../../CONTRIBUTING.md)

[Pengembangan](../../DEVELOPMENT.md) · [Riwayat perubahan](../../CHANGELOG.md) · [Keamanan](../../SECURITY.md) · [Lisensi MIT](../../LICENSE) · [Sumber data](../../NOTICE.md)
