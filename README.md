# ESC/P2 Printer Emulator GUI

GUI lokal untuk mengelola `escp-image-printer.service` pada
`127.0.0.1:9101` dan melihat hasil cetak dari `~/ESC-P-Prints`. Proyek ini
dibuat untuk menguji output ESC/P/ESC-P2 aplikasi kasir, termasuk kebutuhan
[MAXsi POS](https://github.com/maxsipos/), tanpa printer fisik.

## Quick Start

```bash
git clone https://github.com/herijaya/printer-emulator-esc-p2.git
cd printer-emulator-esc-p2
./run.sh
```

GUI otomatis menjalankan engine ketika dibuka dan menghentikannya ketika
ditutup. Arahkan aplikasi pengirim ke `127.0.0.1:9101` menggunakan RAW TCP.

> [!NOTE]
> GUI ini merupakan pembungkus instalasi lokal `escp-image-printer.service`.
> Engine ESC/P2, Python 3, Tkinter, Pillow, dan perintah `gio` harus tersedia
> terlebih dahulu pada komputer yang menjalankannya.

## Tampilan aplikasi

![GUI ESC/P2 Printer Emulator](docs/gui-preview.png)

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

## Status pengujian

- GUI dan lifecycle service diuji pada Linux desktop.
- Membuka GUI mengaktifkan service dan listener `127.0.0.1:9101`.
- Menutup GUI menghentikan service dan menutup port `9101`.
- Preview PNG serta riwayat cetak berhasil dimuat dari `~/ESC-P-Prints`.
- Engine pengembangan menggunakan Escapy untuk merender ESC/P/ESC-P2.

## Proyek terkait

- [TCP/IP Printer Server](https://github.com/herijaya/tcp-ip-printer-server) —
  gateway printer untuk PC Linux.
- [ESP32 Print Server](https://github.com/herijaya/esp32-print-server) — gateway
  RAW TCP ke printer Bluetooth tanpa PC.
- [MAXsi POS](https://github.com/maxsipos/) — ekosistem aplikasi kasir yang
  menjadi salah satu target pengujian.
