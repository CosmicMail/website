# Screenshots

Every picture of the app on this site is a real screenshot of CosmicMail. None of them may show
anyone's real mail, so the app is run against a small local IMAP server full of invented mail for
an invented person, Robin Ellis. Every address uses the reserved `.example` domain.

- `imap_server.py`: an IMAP server in Python's standard library. It listens on this machine only,
  over TLS on port 1993, and keeps everything in memory, so a restart brings the original mail back.
- `mail.py`: the invented mail, with two accounts (`robin@ellis.example` and
  `robin@northlight.example`, password `screenshots`). Dates are relative to when the server starts.
- `screenshots.sh`: starts the server, and runs the app with its own data, cache and config
  folders in `work/`, so your real accounts and mail are never read or changed.
- `crop_window.py`: crops a screenshot to the window and makes its corners transparent.

## Taking the shots

1. Quit CosmicMail if it's running: the app is single-instance, and a running copy would take over.
2. `./screenshots.sh server`, and leave it running.
3. In another terminal, `./screenshots.sh app ~/path/to/CosmicMail`. This builds and runs the app.
4. The first time, add both accounts as **Custom IMAP/SMTP** accounts: the email address as the
   username, password `screenshots`, IMAP server `localhost` port 1993, SMTP server `localhost`
   port 1587. They are kept in `work/profile` for next time. There is no SMTP server, so
   sending fails; the composer can still be shown.
5. Take each shot as a **region** capture with a little wallpaper round the window, not a
   window capture: a window capture flattens the app's translucent background onto white and
   washes it out. Keep the window the same size and place for every shot, so the tour's
   highlights line up.
6. `python3 -I crop_window.py shot.png cropped.png` for each one. It finds the window's teal
   focus border.
7. Save each as WebP into `assets/img/shots/`, at full size and 1200 pixels wide. With Pillow:
   `image.save("name.webp", quality=88, method=6)`.

If a new shot moves things in the window, update that step's `data-mark` in `index.html`: the
highlight's left, top, width and height, as percentages of the cropped picture.
