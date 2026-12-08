# Kontrol Engine ESC/P2

```bash
systemctl --user status escp-image-printer.service
systemctl --user start escp-image-printer.service
systemctl --user stop escp-image-printer.service
```

Hentikan service sekaligus nonaktifkan autostart:

```bash
systemctl --user disable --now escp-image-printer.service
```

