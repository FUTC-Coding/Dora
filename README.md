# DORA

**Doomscroll Observation and Remediation Agent.** I always get lost in scrolling when I have important stuff to do (that I don't really want to do). I've tried setting time limits and blocking apps, but I just chew through those. So I had the idea for DORA, a little tamagotchi like device that sits on my desk and yells at me when I scroll. DORA has four moods: happy, annoyed, angry, furious. Depending on how long you scroll the anger level goes up.

![DORA](case/images/hero.jpg)

## How it works

```mermaid
flowchart LR
    phone[Your phone] -- all its traffic,<br/>through Tailscale --> vps[Your server]
    vps --> net[Internet]
    vps -- "mood: angry<br/>say: yell1" --> dora[DORA, on your WiFi]
```

Your phone sends its internet traffic through a small server of your own (a Tailscale *exit node*).
I recommend [hostinger](https://hostinger.com/FUTC), you can use code **FUTC** at checkout to save 10% on your order. Using my code shows sponsors of my channel that it's worth supporting me, which allows me to continue working on projects like these.

 The server
can't see *what* you look at, because that is encrypted, but it sees how many bytes go to Instagram's and TikTok's
addresses. Steady bytes mean you are scrolling. It turns that into a mood, and DORA asks for it twice a second.

- The more minutes you scroll, the angrier she gets: annoyed after 1, angry after 5, furious after 10. Opening the
  apps again and again makes it worse. When you put the phone away she calms down.
- She works wherever your phone is: at home, or on mobile data on the other side of the world.
- There is a dashboard with her live mood, your history and all the settings.

## What you need

| | |
|---|---|
| Board | Waveshare **ESP32-C6-LCD-1.69**, [get one on amazon (affiliate link)](https://geni.us/tnmSuGN) the **non-touch** version, and the small speaker that plugs into it (15 × 11 mm, under 4 mm thick) |
| Case | a 3D printer, 4 M3 heat-set inserts (5 mm across, up to 5 mm long), 4 M3×8 screws, a soldering iron for the inserts |
| Server | a VPS with Ubuntu 24.04 or newer and a public IPv4 address. I recommend [hostinger](https://hostinger.com/FUTC), you can use code **FUTC** at checkout to save 10% on your order. The smallest (KVM 1) one is enough. Use a fresh one that does nothing else, with Ubuntu's usual network setup (systemd-resolved, IPv6 not switched off in the kernel) |
| Phone | iPhone or Android, with the Tailscale app. A free Tailscale account is enough |
| Computer | Windows, macOS or Linux, with Python 3.9+, [ESP-IDF 5.4](https://docs.espressif.com/projects/esp-idf/en/v5.4.2/esp32c6/get-started/index.html) and a USB-C data cable |

Get the code first, on your computer:

```
git clone https://github.com/FUTC-Coding/Dora.git dora
cd dora
```

## Step 1: DORA on your desk

Start without the server, so you know that the board works.

1. **Fill in the settings:** copy `firmware/main/secrets.example.h` to `firmware/main/secrets.h` and put in your WiFi
   name and password (it has to be a 2.4 GHz network), any long row of letters and digits as `ANGER_TOKEN`, and your computer's IP
   address in `ANGER_URL`. `secrets.h` is ignored by git. Keep it that way.
2. **Flash it:** plug the board in, open a terminal where ESP-IDF is active (on Windows "ESP-IDF PowerShell", else
   `. ~/esp/esp-idf/export.sh`) and run:
   ```
   cd firmware
   idf.py -p PORT build flash monitor
   ```
   `PORT` is `COM3` or similar on Windows, `/dev/ttyACM0` on Linux, `/dev/cu.usbmodem...` on macOS. If no port shows
   up, hold the BOOT button while you plug the board in. Leave the monitor with Ctrl+].
   DORA should smile and introduce herself. Her voice comes from a text-to-speech model; to give her a real one,
   see [`voice/README.md`](voice/README.md). You can do that at any time.
3. **Try her:** press BOOT to go through her moods. Then go back to the `dora` folder (`cd ..`), run
   `python tools/test_server.py` (on some systems `python3`) and type `3` to make her furious or a clip's name, like `open`, to make her say it.

## Step 2: The case

Print it and put her together: [`case/README.md`](case/README.md).

## Step 3: Tailscale

1. Make an account at [tailscale.com](https://tailscale.com) if you don't have one.
2. In the admin console, open **Access controls**. The default policy lets every device reach every other. Your VPS
   is on the public internet, so it should not be able to reach your other devices. Give it a tag, and only give your
   own devices access:
   ```json
   {
     "tagOwners": { "tag:dora": ["autogroup:admin"] },
     "grants": [
       { "src": ["autogroup:member"], "dst": ["*", "autogroup:internet"], "ip": ["*"] }
     ]
   }
   ```
   This is for a tailnet that only you use. If you share yours with others or already have rules of your own, keep those,
   and add only what DORA needs: yourself (`"src": ["you@example.com"]`) to `"tag:dora"` and `"autogroup:internet"`. Either
   way make sure that no rule has `"*"` as its source, because that includes the VPS.
3. Open **DNS**. MagicDNS should be on, and under *Nameservers* there should be **no global nameserver**: only then your
   phone asks the VPS for addresses, which is how the VPS learns which ones are Instagram's.

## Step 4: The server

Log in to your VPS as root (or run `sudo -i` first).

1. **Join your tailnet:**
   ```
   apt update && apt install -y curl git
   curl -fsSL https://tailscale.com/install.sh | sh
   tailscale up --hostname=dora --advertise-tags=tag:dora
   ```
   Open the link it prints.
2. **Install DORA's server**, with [your timezone](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones):
   ```
   git clone https://github.com/FUTC-Coding/Dora.git dora
   bash dora/server/install.sh America/New_York
   ```
   It changes the machine's DNS, nginx and forwarding settings, which is why it should be a fresh server. At the end it
   prints three lines for `secrets.h`.
3. **Approve the exit node:** in the Tailscale admin console under **Machines**, open the menu of `dora`, choose
   *Edit route settings* and tick *Use as exit node*.
4. **Firewall:** if your provider has a firewall of its own, let in TCP 22 (SSH), TCP 443 (DORA) and UDP 41641
   (Tailscale). It is a good idea to allow SSH only with keys and to keep automatic updates on.
5. **Connect DORA:** replace the `ANGER_` lines in `firmware/main/secrets.h` with the three lines from the installer
   and flash again (`idf.py -p PORT flash monitor`, in `firmware`). The monitor should say `anger server reachable`.

## Step 5: Your phone

1. Install Tailscale and log in with the same account.
2. Choose `dora` as the **exit node**.
3. Keep it always on. iPhone: turn on *VPN On Demand* in the Tailscale app's settings. Android: *Always-on VPN* in the
   system's VPN settings.
4. Turn off what would go around the VPN's DNS. iPhone: iCloud Private Relay. Android: a *Private DNS* provider
   (*Automatic* is fine).

Open the dashboard on the phone or on any device in your tailnet. The installer printed its address; `http://dora/`
works too, if no other machine in your tailnet has that name. It should say "Phone: on the exit node". Now scroll.

She notices about 7 seconds after you open an app, and that you stopped about a minute after you closed it. To see
all her moods without wasting ten minutes, set *Anger speed* to 20× on the dashboard.

## If something doesn't work

- **The dashboard shows no traffic while you scroll:** is the exit node really on, are there no global nameservers in
  the tailnet (step 3), and is Private Relay or Private DNS off (step 5)? Close and reopen the app, because it may
  remember old addresses for a while.
- **What does the phone talk to?** On the server, `python3 /opt/dora/discover.py 60` as root shows kB per second per
  app and, at the end, the busiest addresses with their names. It logs DNS lookups only while it runs and deletes the
  log. Names that belong to the apps but are missing go into `server/exitnode/dnsmasq-dora.conf`.
- **Is it running?** `systemctl status dora dora-counters dora-dns dora-nft`, and `journalctl -u dora -f` shows every
  mood and line.
- **Make her say something from the server:**
  `curl -H 'X-Dora: 1' -d '{"id": "yell1"}' http://127.0.0.1:8788/api/say`
- **DORA: not connected:** look at `idf.py -p PORT monitor`. Wrong WiFi password, a 5 GHz network, a blocked port 443
  or a wrong address are the usual reasons.

**Update:** on the server, in the `dora` folder you cloned: `git pull`, then `bash server/install.sh` again. It keeps
your token, certificate and history. On your computer: `git pull`, then `python tools/make_clips.py` if you made your own clips, and flash again.

**Remove it from the server:** give the system its own DNS back first, then stop the rest:

```
rm /etc/systemd/resolved.conf.d/dora.conf && systemctl restart systemd-resolved
systemctl disable --now dora dora-counters dora-dns dora-nft dora-gro
rm /etc/nginx/sites-enabled/dora /etc/nginx/sites-available/dora && systemctl reload nginx
tailscale serve reset && tailscale set --advertise-exit-node=false
nft delete table inet dora
rm /etc/sysctl.d/99-dora.conf /etc/modules-load.d/dora.conf /etc/systemd/system/dora*.service
rm -r /opt/dora /etc/dora /var/lib/private/dora /var/lib/dora
systemctl daemon-reload
```

Then reboot, which also resets the forwarding settings.

## Privacy and security

- **Your server sees what an internet provider sees:** which addresses your phone talks to and how much, not the
  content. It keeps no log of that. It counts bytes for the two apps (and in total), and stores when and how long you
  scrolled, how often you opened an app and DORA's moods, in `/var/lib/dora`. Nothing is sent anywhere else.
- DNS lookups go from your server to 1.1.1.1 and 9.9.9.9. You can change that in `server/exitnode/dnsmasq-dora.conf`.
- **From the internet** only one thing answers: `GET /mood`, over HTTPS, with your secret token. DORA trusts only your
  server's own certificate.
- **The dashboard** is only reachable in your tailnet and has no login. Everyone who can reach the machine there can use
  it.
- DORA's microphone is never switched on.
- Anyone who has your board can read the WiFi password and the token from its flash.

## Good to know

- Threads counts as Instagram, because it uses the same addresses. Facebook and WhatsApp don't.
- Some of TikTok's addresses belong to a CDN that other sites use too, so those can count a little.
- Apps also load things in the background. That's why an app only counts as opened after about 6 seconds of traffic.
  Now and then she will still be wrong, in both directions, and very short visits go unnoticed.
- With an exit node, websites see your server's address. Some services don't like that (streaming, for example).

## What is where

| | |
|---|---|
| [`case/`](case) | the printable case, and the Python script that makes it |
| [`firmware/`](firmware) | the program on the board (ESP-IDF, LVGL): her face, sound and network |
| [`server/anger.py`](server/anger.py) | the rules: what counts as scrolling, when she gets angry, which line she says |
| [`server/dora_server.py`](server/dora_server.py) | DORA's endpoint; runs the anger engine once a second |
| [`server/dashboard.py`](server/dashboard.py), [`server/dashboard/`](server/dashboard) | the dashboard |
| [`server/exitnode/`](server/exitnode) | DNS and byte counters |
| [`voice/`](voice) | her lines, and what her face does while she says them |
| [`tools/`](tools) | makes the voice clips; a small test server |

Tests: `python server/test_anger.py` replays recorded traffic through the rules.

**Other apps:** the two apps are named in `server/anger.py`, `server/dora_server.py`, `server/store.py`,
`server/exitnode/` and the dashboard. Adding one means following `tiktok` through those files.

## Licence

Copyright (C) 2026 the DORA authors. Everything here is free software under the
[GNU General Public License](LICENSE), version 3 or (at your option) any later version. The dashboard's font,
Departure Mono, has [its own licence](server/dashboard/fonts/DepartureMono-LICENSE.txt) (SIL OFL 1.1). DORA's default
voice was made with [Kokoro](https://github.com/hexgrad/kokoro) (Apache 2.0), see `tools/default_voice.py`.
