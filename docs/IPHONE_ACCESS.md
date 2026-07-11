# Accessing Meridian from an iPhone

Meridian is local-first: in v0.1 there is no cloud deployment, so your iPhone can only
reach the app while your Mac (or PC) is running it and both devices are on the **same
Wi-Fi network**.

## Steps

1. On your computer, run:

   ```bash
   bash scripts/start.sh
   ```

   Once both servers are up, the script prints a block like:

   ```
   ==> iPhone / LAN access (same Wi-Fi network required)
   Backend:  http://192.168.1.23:8000
   Frontend: http://192.168.1.23:5173
   ```

   (The same two URLs are also shown in the app itself: Settings → Diagnostics.)

2. On your iPhone, connect to the **same Wi-Fi network** as the computer.
3. Open Safari and go to the **Frontend** URL shown above (port `5173`).
4. Optional — install it as an app: tap the Share icon → **Add to Home Screen**.
   Meridian is a PWA, so it opens full-screen from the home screen like a native app.

## Why it might not work

- **Different networks.** Guest Wi-Fi networks, mobile data, or VPNs on either device
  will break this — both devices must be on the same LAN.
- **Firewall.** Your computer's firewall may block incoming connections on ports `8000`
  or `5173`. Allow them for your local network if prompted.
- **The computer went to sleep or the script was stopped.** The backend and frontend
  only run while `scripts/start.sh` keeps them alive; stop them with
  `bash scripts/stop.sh` when done, and re-run `start.sh` to get a (possibly new) LAN IP
  next time — home routers often reassign IPs, so re-check the printed/Diagnostics URL
  each session rather than bookmarking a fixed address.

## What this does not give you

This is LAN-only access, not remote/24-7 access. Using Meridian away from your home
network, or without your computer running, requires a future cloud deployment — out of
scope for v0.1 (see `docs/ROADMAP.md`).
