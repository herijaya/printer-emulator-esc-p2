# ESC/P2 Printer Emulator GUI

GUI lokal untuk mengelola `escp-image-printer.service` pada
`127.0.0.1:9101` dan melihat hasil cetak dari `/home/herijaya/ESC-P-Prints`.

## Perilaku

- Membuka GUI akan menjalankan service emulator.
- Menutup GUI akan menghentikan service emulator.
- Service tidak perlu diaktifkan saat startup (`disabled`).
- Hasil cetak terbaru otomatis dipilih dan ditampilkan.
- Tombol **Hapus** memindahkan PNG ke Trash, bukan menghapus permanen.
- Hanya satu instance GUI dapat berjalan pada satu waktu.

## Menjalankan

```bash
./run.sh
```

Atau klik file `ESC-P2 Printer Emulator.desktop` dari file manager. Jika file
manager meminta konfirmasi, pilih untuk menjalankannya sebagai aplikasi.

## Memasang ke menu aplikasi

```bash
install -Dm755 "ESC-P2 Printer Emulator.desktop" \
  "$HOME/.local/share/applications/esc-p2-printer-emulator.desktop"
```

## Memastikan autostart service mati

```bash
systemctl --user disable escp-image-printer.service
```

Status yang diharapkan ketika GUI ditutup:

```bash
systemctl --user is-enabled escp-image-printer.service  # disabled
systemctl --user is-active escp-image-printer.service   # inactive
```
