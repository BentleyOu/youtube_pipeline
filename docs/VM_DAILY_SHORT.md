# Run the daily Short pipeline on a Linux VM

Use this when **cron should not run on your Mac** (sleep, travel, or you want a stable server). The repo already supports **Pacific calendar dates** via `TZ=America/Los_Angeles` in cron; the VM’s **system timezone can stay UTC** as long as cron sets `TZ`.

**Autonomous daily runs:** If you are away from the machine all day (for example a full-time job), treat a sleeping laptop as **not** a reliable scheduler. Move the same cron to an **always-on VM** (this document) so picks, render, captions, and upload still complete on Pacific time. The example cron keeps **`--upload --privacy private`**, so new Shorts stay **private** until you review them in **YouTube Studio** (or run `python scripts/youtube_set_privacy.py VIDEO_ID --privacy public`). After you enable the VM, **clear or comment out** the matching lines in `crontab -e` on your Mac so the same Pacific day is not processed twice.

## Cost and picking a provider

**Is there a cost?** For a normal cloud VPS, **yes**: you pay the host **monthly** (or by the hour while the instance exists). Ballpark for a small always-on Linux box is often about **USD $5–15 per month** on common entry tiers; **4 GB RAM** plans land toward the upper end but match this pipeline more comfortably than 1 GB. That fee is **only the VM**—APIs (Anthropic, ElevenLabs, Pexels, etc.) are billed separately as today. Some providers offer **free credits** for new accounts; sustained “free forever” tiers are usually too small or not truly always-on.

**Providers (any one is fine):** DigitalOcean (Droplets), Akamai Linode, Vultr, AWS Lightsail, Google Compute Engine small instance, or Hetzner Cloud (often cheaper in EU—pick a region you are okay with for latency and compliance). Create **Ubuntu 22.04 or 24.04 LTS**, attach your **SSH public key**, note the instance **public IP**, and use the **smallest size that meets the sizing table below** (prefer **2 vCPU / 4 GB RAM** if the budget allows).

**Setup order:** sign up → create Ubuntu VM → SSH in → follow sections **2 through 6** in this doc → copy `.env`, `scripts/token.json`, and topic/state files from your Mac (`scp`/SFTP) → add cron (section **7**) → remove the same jobs from your Mac (section **9**).

## 1. VM sizing (rough)

- **CPU:** 2+ vCPUs help Whisper + ffmpeg.
- **RAM:** 4 GB minimum; 8 GB more comfortable.
- **Disk:** tens of GB for `.venv`, Whisper weights, `output/runs/`, logs.
- **Network:** outbound HTTPS (Anthropic, ElevenLabs, Pexels, FRED, RSS, YouTube).

## 2. Base OS and packages (Ubuntu example)

```bash
sudo apt update
sudo apt install -y python3.12 python3.12-venv git ffmpeg curl
# If 3.12 isn’t available, use 3.11 and match your local Python where possible.
```

**ffmpeg:** burned-in captions require **libass** (`subtitles` filter). Set **`FFMPEG=`** in `.env` to a suitable binary (see `.env.example`). Stock Ubuntu `apt install ffmpeg` sometimes omits libass; install a build that includes it (e.g. **Jonathon F’s PPA** `ffmpeg` package, or static build) and verify with `ffmpeg -filters | grep subtitles`. **`--skip-captions`** exists for debugging only.

## 3. Install the repo

```bash
sudo mkdir -p /opt/pipeline && sudo chown "$USER:$USER" /opt/pipeline
cd /opt/pipeline
git clone <YOUR_REPO_URL> .
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-pipeline.txt
pip install -r requirements-youtube-auth.txt   # optional: only if running youtube_oauth_setup on this host
```

Use whatever path you prefer (`/opt/pipeline`, `/home/you/pipeline`, etc.). **All cron `cd` paths must match.**

## 4. Secrets and config

On the VM:

```bash
cp .env.example .env
chmod 600 .env
nano .env   # FRED_API_KEY, ANTHROPIC_API_KEY, ELEVENLABS_*, PEXELS_*, optional NEWSAPI_KEY, FFMPEG=…
```

Copy from your Mac (secure channel):

- **`topics/topic_signals.json`**, **`topics/queue.json`** (or let the first job recreate queue rows).
- **`data/topic_signals_state.json`** if you want to **continue** RSS/FRED pointers; otherwise run **`--bootstrap`** once on the VM.

## 5. YouTube OAuth token

The uploader needs a **token JSON** (see `scripts/youtube_oauth_setup.py` and `.env.example`).

- **Typical approach:** run OAuth **once** on a machine with a browser (can be your Mac), then **copy** `scripts/token.json` (or whatever path you set) to the same path on the VM **with restrictive permissions** (`chmod 600`).
- Refresh tokens continue to work if clock and credentials are correct.

## 6. One manual end-to-end test (before cron)

```bash
cd /opt/pipeline && source .venv/bin/activate
python scripts/daily_pacific_publish.py --dry-run
python scripts/daily_pacific_publish.py --signals-only --allow-stale-fred
python scripts/daily_pacific_publish.py --publish-only --upload --privacy private
```

Fix any missing keys or ffmpeg errors, then enable cron.

## 7. Install cron on the VM

Edit paths: replace `/Users/bentleyou/Documents/pipeline` with **`/opt/pipeline`** (or your install dir).

```bash
crontab -e
```

Paste (example):

```cron
TZ=America/Los_Angeles
15 11 * * * cd /opt/pipeline && .venv/bin/python scripts/daily_pacific_publish.py --signals-only --allow-stale-fred >>/var/log/daily_short.log 2>&1
30 11 * * * cd /opt/pipeline && .venv/bin/python scripts/daily_pacific_publish.py --publish-only --upload --privacy private >>/var/log/daily_short.log 2>&1
```

Use `/tmp/daily_short.log` if you prefer; for `/var/log/` you may need **`sudo touch`** and **`sudo chown`** so your user can append.

**VM must be running** at 11:15 / 11:30 Pacific. For cloud VMs, no sleep; for laptops, don’t use them as the cron host.

## 8. Optional: `systemd` timer instead of cron

Cron is fine; `systemd` user units give clearer logging and restart policies. Pattern: two timers (`OnCalendar=*-*-* 11:15:00 America/Los_Angeles` and `11:30:00`) each invoking the same commands as above. Out of scope for this doc—use if your org standardizes on systemd.

## 9. Disable cron on your Mac (if you moved to VM)

```bash
crontab -r    # removes ALL your crontab entries; confirm before running
```

Or `crontab -e` and delete the pipeline lines only.

## 10. Checklist

| Item | VM |
|------|-----|
| Repo path | Same in `cd` and any configs |
| `.venv` + `pip install -r requirements-pipeline.txt` | Yes |
| `.env` | Yes, `chmod 600` |
| YouTube token | Copied or generated |
| `topic_signals.json` / state | Copied or bootstrapped |
| `ffmpeg` (+ libass if captions) | Verified |
| Cron `TZ=America/Los_Angeles` | Yes |
| Log file writable | Yes |

See also [`scripts/crontab.pacific.example`](../scripts/crontab.pacific.example) and [`scripts/daily_pacific_publish.py`](../scripts/daily_pacific_publish.py).
