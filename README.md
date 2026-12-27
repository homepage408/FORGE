# FORGE

Kumpulan Agent Skills untuk pekerjaan software engineering. Dipasang **per proyek**, dan memakai format terbuka [Agent Skills](https://agentskills.io/specification.md) sehingga satu sumber bisa dipakai di Claude Code, Codex, GitHub Copilot, Gemini CLI, dan Grok Build.

## Skill

| Skill | Dipakai untuk |
| --- | --- |
| `engineering-brain` | Trade-off dan keputusan lintas domain |
| `backend-architect` | API, database, auth, queue, concurrency |
| `frontend-engineer` | React, Next.js, UI/UX, sekaligus mentor frontend |
| `ai-engineer` | LLM, RAG, agent, document AI, evaluasi |
| `solution-architect` | Requirement, arsitektur, estimasi, proposal |
| `fde-engineer` | Meeting klien, discovery, PoC, integrasi |
| `technical-researcher` | Riset teknologi dari sumber resmi |
| `devops-engineer` | Deploy, CI/CD, infrastruktur, observability |
| `code-reviewer` | Review kode berdasarkan severity |

## Instalasi

Butuh Python 3.9 atau lebih baru, tanpa dependency lain. Jalankan dari folder FORGE:

```bash
python3 scripts/install.py /path/ke/proyek --dry-run                  # lihat dulu perubahannya
python3 scripts/install.py /path/ke/proyek                            # semua agent
python3 scripts/install.py /path/ke/proyek --agents claude,gemini     # agent tertentu
python3 scripts/install.py /path/ke/proyek --uninstall
```

- **Update:** jalankan lagi perintah yang sama setelah FORGE berubah. `--agents` menentukan kondisi akhir, jadi sebutkan semua agent yang ingin dipertahankan.
- **File yang sudah ada aman:** isi `AGENTS.md`, `CLAUDE.md`, dan `GEMINI.md` milik proyek dipertahankan. FORGE hanya mengelola bagian di antara penanda `FORGE:BEGIN` dan `FORGE:END`.
- **Konflik:** installer berhenti tanpa mengubah apa pun jika ada skill bernama sama atau skill yang sudah Anda edit. `--force` akan menimpanya.
- **Windows:** tambahkan `--copy` agar tidak memakai symlink.
- Commit hasilnya ke repository supaya tim mendapat skill yang sama, lalu mulai sesi agent baru.

Instalasi global sengaja tidak didukung, supaya skill tidak ikut aktif di proyek lain.

## Cara pakai di proyek

### 1. Pasang di proyek

```bash
cd /path/ke/FORGE
python3 scripts/install.py /path/ke/proyek
```

Hasilnya di proyek Anda:

```
proyek/
├── AGENTS.md                  # aturan utama, dibaca semua agent
├── CLAUDE.md                  # mengimpor AGENTS.md
├── GEMINI.md                  # mengimpor AGENTS.md
├── .agents/
│   ├── skills/                # Codex, Copilot, Gemini, Grok
│   └── forge-manifest.json    # catatan installer, jangan dihapus
└── .claude/skills/            # Claude Code, symlink ke .agents/skills
```

Tulis aturan khusus proyek (perintah build, konvensi, struktur folder) di `AGENTS.md`, **di luar** penanda `FORGE:BEGIN` dan `FORGE:END`. Aturan proyek didahulukan daripada aturan FORGE.

### 2. Commit supaya tim ikut memakai

```bash
cd /path/ke/proyek
git add AGENTS.md CLAUDE.md GEMINI.md .agents .claude/skills
git commit -m "Add FORGE agent skills"
```

Pastikan `.agents` dan `.claude/skills` tidak ada di `.gitignore` proyek.

### 3. Buka agent dari folder proyek

| Agent | Jalankan | Cek skill terbaca | Panggil manual (opsional) |
| --- | --- | --- | --- |
| Claude Code | `claude` | `/skills` | `/backend-architect` |
| Codex | `codex` | `/skills` | `$backend-architect` |
| Copilot CLI | `copilot` | `/skills list`, `/instructions` | `/backend-architect` |
| Gemini CLI | `gemini` | `/skills list`, `/memory show` | Sebut nama skill di prompt |
| Grok Build | `grok` | `grok inspect` (dari terminal) | `/backend-architect` |

Kesembilan skill FORGE harus muncul. Jika sesi sudah terbuka saat instalasi, mulai sesi baru. Di Copilot dan Gemini, `/skills reload` juga bisa dipakai.

Pengaturan khusus:

- **Codex:** mulai versi 0.176.0, daftar skill awal hanya berisi nama, tanpa deskripsi. Agar pemilihan otomatis lebih akurat, tambahkan ini ke `~/.codex/config.toml`, lalu buka ulang Codex. Pengaturan ini berlaku untuk semua proyek.

  ```toml
  [features]
  omit_skill_descriptions = false
  ```

- **Gemini CLI:** setujui konfirmasi yang muncul ketika skill diaktifkan.
- **Grok Build:** percayai folder saat diminta, atau jalankan `grok --trust`. Tanpa itu, skill dan instruksi proyek tidak dimuat.

### 4. Bertanya seperti biasa

Tidak perlu menyebut nama skill. Contoh:

| Prompt | Skill yang diharapkan |
| --- | --- |
| "Bagaimana membuat authentication dengan JWT dan refresh token?" | `backend-architect` |
| "Buat halaman login Next.js beserta API Go-nya." | `frontend-engineer`, `backend-architect` |
| "Besok meeting dengan klien, apa yang harus saya tanyakan?" | `fde-engineer` |
| "Review perubahan ini sebelum saya merge." | `code-reviewer` |
| "Kenapa container saya restart terus?" | `devops-engineer` |

Jika skill yang tepat tidak terpilih, panggil manual sesuai tabel di langkah 3.

## Apa yang selalu aktif?

- **Selalu dimuat:** `AGENTS.md` (aturan routing, komunikasi, kejujuran, proses kerja, keamanan), serta daftar nama dan deskripsi skill (di Codex, secara default hanya nama).
- **Dimuat saat relevan:** isi `SKILL.md`.
- **Dimuat saat dibutuhkan skill:** file di `references/`.

Slash command tidak diperlukan.

## Kompatibilitas

| Agent | Instruksi | Skill | Status |
| --- | --- | --- | --- |
| Claude Code | `CLAUDE.md` → `@AGENTS.md` | `.claude/skills` (symlink) | Diuji langsung |
| Codex | `AGENTS.md` | `.agents/skills` | Dari dokumentasi, belum diuji |
| GitHub Copilot | `AGENTS.md` | `.agents/skills` | Dari dokumentasi, belum diuji |
| Gemini CLI | `GEMINI.md` → `@./AGENTS.md` | `.agents/skills` | Dari dokumentasi, belum diuji |
| Grok Build | `AGENTS.md` | `.agents/skills` | Dari dokumentasi, belum diuji |

Batasan yang perlu diketahui:

- **Pemilihan skill tidak dijamin.** Model memutuskan dari deskripsi, jadi hasilnya bisa berbeda antar-model dan antar-sesi.
- **Claude Code:** skill global dengan nama yang sama mengalahkan skill proyek.
- **Codex:** pemilihan otomatis bisa lebih lemah karena deskripsi skill tidak dimuat secara default (lihat pengaturan di atas). Daftar skill dibatasi sekitar 2% context window. Skill bernama sama dari lokasi berbeda tidak digabung.
- **Copilot dan Grok** juga membaca `CLAUDE.md` dan `.claude/skills`, sehingga instruksi atau skill bisa terlihat dua kali jika dipasang bersama Claude. Grok menghapus duplikat skill berdasarkan nama; perilaku Copilot belum dipastikan.
- **Gemini CLI** meminta konfirmasi setiap kali skill diaktifkan. Jika `context.fileName` diubah sehingga `GEMINI.md` tidak dibaca, tambahkan `AGENTS.md` ke daftar itu.
- **Grok Build** memuat instruksi proyek hanya setelah folder dipercaya (trust). Periksa hasilnya dengan `grok inspect`.
- Aplikasi chat web atau mobile (misalnya Gemini atau Grok di browser) tidak membaca folder proyek.

Sumber: [Claude Code skills](https://code.claude.com/docs/en/skills) dan [memory](https://code.claude.com/docs/en/memory), [Codex](https://developers.openai.com/codex/skills), [Copilot](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills), [Gemini CLI](https://geminicli.com/docs/cli/skills/), [Grok Build](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/user-guide/08-skills.md). Diperiksa 27 Desember 2026.

## Mengubah atau menambah skill

1. Edit di `skills/`, bukan di salinan yang terpasang.
2. Untuk skill baru, tambahkan juga ke tabel di `AGENTS.md` dan minimal satu kasus di `evals/routing-cases.json`.
3. Jalankan:

```bash
python3 scripts/validate.py
python3 evals/run_routing.py                          # memakai kuota Claude
python3 evals/run_routing.py --only backend-jwt       # satu kasus saja
```

Dalam kasus uji, `expect` wajib dimuat, `allow` boleh dimuat, dan skill FORGE lain dianggap salah. Hasil terakhir ada di `evals/results-2026-12-27.json`: 37 dari 37 lulus, satu kali jalan per kasus dengan model Sonnet.

## Lisensi

[MIT](LICENSE). Bebas dipakai, diubah, dan disebarkan, termasuk untuk proyek komersial, selama pemberitahuan hak cipta dan lisensinya disertakan.
