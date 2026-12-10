# Panduan Kontribusi

Juri membaca riwayat Git kita. Ikuti aturan ini.

## Sekali di awal
```bash
git config user.name "Nama Lengkap"
git config user.email "<id>+<username>@users.noreply.github.com"   # email noreply GitHub
pip install pre-commit && pre-commit install                        # menjalankan gitleaks tiap commit
```

## Alur
1. Ambil issue yang di-assign ke kamu (label `owner:<nama>`).
2. Buat cabang: `feat/<area>-<deskripsi>`, `fix/...`, atau `docs/...`.
3. Commit kecil dan sering, format Conventional Commits berbahasa Indonesia:
   `feat(evac): tambah solver VRP` · `fix(magma): hormati Retry-After`
4. Buka PR, tautkan issue (`Closes #12`), minta review sesuai PRD 15.1.
5. Merge dengan **merge commit**. Jangan squash. Jangan `push --force` ke `main`.

## Wajib di setiap PR
- [ ] Kriteria penerimaan di PRD terpenuhi
- [ ] Test untuk logika inti
- [ ] Data bencana selalu dengan atribusi (`SourceBadge` / field `attribution`)
- [ ] Tidak ada rahasia; konfigurasi baru masuk `.env.example`
- [ ] Dependensi baru dicatat di `docs/DEPENDENCIES.md` beserta lisensinya (harus open source, lisensi jelas)

## Dilarang
- Menaruh kredensial MAGMA di laptop (kecuali server staging yang dipegang Samuel)
- Memanggil API MAGMA dari frontend atau skrip loop
- Commit dump data API, frame CCTV, atau data warga asli
- Memakai logo PVMBG / Badan Geologi / ESDM
