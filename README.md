<p align="center">
  <img src="assets/logo.png" alt="wilga-wyoming logo" width="160">
</p>

<h1 align="center">wilga-wyoming</h1>

<p align="center">
  <b>English</b> · <a href="README.pl.md">Polski</a>
</p>

<p align="center">
  <a href="https://github.com/LukaszC86/wilga-wyoming/actions/workflows/ci.yml"><img src="https://github.com/LukaszC86/wilga-wyoming/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/LukaszC86/wilga-wyoming/actions/workflows/docker.yml"><img src="https://github.com/LukaszC86/wilga-wyoming/actions/workflows/docker.yml/badge.svg" alt="Docker"></a>
  <a href="https://github.com/LukaszC86/wilga-wyoming/releases"><img src="https://img.shields.io/github/v/release/LukaszC86/wilga-wyoming" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-blue" alt="MIT"></a>
  <a href="NOTICE.md"><img src="https://img.shields.io/badge/model-CC%20BY--NC%204.0-orange" alt="CC BY-NC 4.0"></a>
</p>

A [Wyoming protocol](https://github.com/OHF-Voice/wyoming) text-to-speech server for
[Wilga](https://huggingface.co/lion-ai/wilga), a small and fast Polish and English voice model.
Add it to Home Assistant and use natural Polish voices in automations, notifications and Assist,
fully local, on a plain CPU.

## Features

- **10 voices:** 7 Polish and 3 English, 24 kHz audio.
- **Fast on any CPU:** about 6 million parameters, roughly 70× faster than real time on 4 threads. No GPU needed.
- **Reads Polish properly:** numbers, times, dates, units and percentages are spoken as words
  (`21,5°C` → "dwadzieścia jeden i pół stopnia Celsjusza", `7:00` → "o siódmej").
- **Automatic discovery:** Home Assistant finds the server by itself (zeroconf / mDNS).
- **Streaming:** with an LLM conversation agent, speech starts after the first sentence.
- **Small Docker image** for `amd64` and `arm64`, health check included, runs as a non-root user.

## Quick start (Docker Compose)

```yaml
services:
  wilga-wyoming:
    image: ghcr.io/lukaszc86/wilga-wyoming:latest
    container_name: wilga-wyoming
    restart: unless-stopped
    network_mode: host            # required for automatic discovery
    environment:
      - WILGA_VOICE=dorota
    volumes:
      - ./wilga-data:/data        # models are downloaded here on first start (about 50 MB)
```

```bash
mkdir -p wilga-data && sudo chown 1000:1000 wilga-data   # the container runs as uid 1000
docker compose up -d wilga-wyoming
docker logs -f wilga-wyoming        # wait for "Ready on tcp://0.0.0.0:10200"
```

Or with plain Docker:

```bash
docker run -d --name wilga-wyoming --restart unless-stopped --network host \
  -v "$PWD/wilga-data:/data" ghcr.io/lukaszc86/wilga-wyoming:latest
```

More variants are in [`docker-compose.example.yml`](docker-compose.example.yml).

## Adding it to Home Assistant

### Automatic discovery (recommended)

The server announces itself on the local network as `_wyoming._tcp` under the name `wilga`.
Home Assistant shows it in **Settings → Devices & services → Discovered**. Click **Add** and you are done.

Discovery uses multicast (mDNS), so it only works when **both** containers can see the local network:

| Home Assistant runs as | wilga-wyoming should use | Discovery |
| --- | --- | --- |
| Home Assistant OS / Supervised | `network_mode: host` on any host in the LAN | ✅ works |
| Docker with `network_mode: host` | `network_mode: host` | ✅ works |
| Docker in a bridge network | the same Docker network, `WILGA_NO_ZEROCONF=1` | ❌ add by hand |

If the announced IP address is wrong (for example on a host with several network cards),
set it with `WILGA_ZEROCONF_HOST=192.168.1.10`.

### Adding by hand

**Settings → Devices & services → Add integration → Wyoming Protocol**, then enter the host
(the server's IP address, or the container name `wilga-wyoming` in a shared Docker network) and port `10200`.

### Using it

Speak from an automation or script:

```yaml
action: tts.speak
target:
  entity_id: tts.wilga   # your Wilga TTS entity
data:
  media_player_entity_id: media_player.living_room
  message: "Pranie skończone. Temperatura na zewnątrz: 3,5°C."
  options:
    voice: marta
```

To use it in Assist, open **Settings → Voice assistants**, pick your assistant and choose **wilga** as
text-to-speech, then pick a voice. Streaming is used automatically when the conversation agent supports it.

## Voices

| Voice | Language | Gender | Note |
| --- | --- | --- | --- |
| `dorota` | Polish | female | Wilga's default |
| `marta` | Polish | female | |
| `zosia` | Polish | female | |
| `nela` | Polish | female | |
| `tomasz` | Polish | male | |
| `kuba` | Polish | male | |
| `jerzy` | Polish | male | |
| `emma` | English | female | |
| `james` | English | male | |
| `henry` | English | male | |

The Polish voices are synthetic (designed by the Wilga authors). The English voices come from Hi-Fi TTS speakers.
Delivery is a calm reading style, which suits announcements and notifications.

## Configuration

Every option can be set as an environment variable or a command line argument.

| Environment variable | Argument | Default | Description |
| --- | --- | --- | --- |
| `WILGA_VOICE` | `--voice` | `dorota` | Voice used when Home Assistant does not ask for one |
| `WILGA_LANGUAGES` | `--languages` | `pl,en` | Languages to load (`pl`, `en`). Loading one saves memory |
| `WILGA_SPEED` | `--speed` | `1.0` | Speaking rate, above 1 is faster |
| `WILGA_PITCH_SHIFT` | `--pitch-shift` | `0.0` | Pitch shift, `0.058` ≈ one semitone up |
| `WILGA_PITCH_RANGE` | `--pitch-range` | `1.0` | Intonation range, below 1 is flatter |
| `WILGA_SENTENCE_GAP` | `--sentence-gap` | `0.0` | Extra silence between sentences, in seconds |
| `WILGA_THREADS` | `--threads` | all cores | CPU threads for ONNX Runtime |
| `WILGA_URI` | `--uri` | `tcp://0.0.0.0:10200` | Address to listen on |
| `WILGA_ZEROCONF_NAME` | `--zeroconf-name` | `wilga` | Name announced to Home Assistant |
| `WILGA_ZEROCONF_HOST` | `--zeroconf-host` | auto | IP address announced to Home Assistant |
| `WILGA_NO_ZEROCONF` | `--no-zeroconf` | off | Turn off automatic discovery |
| `WILGA_MODEL_DIR` | `--model-dir` | – | Use local models (`<dir>/pl`, `<dir>/en`) instead of downloading |
| `WILGA_DEBUG` | `--debug` | off | Debug logging, including synthesis time |

## Requirements

- Any x86-64 or ARM64 CPU. No GPU.
- A few hundred MB of RAM with both languages loaded (the example limits it to 512 MB).
- Internet access on the first start only, to download the models from Hugging Face (about 50 MB).
  After that the server works offline.

## Running without Docker

```bash
pip install git+https://github.com/LukaszC86/wilga-wyoming
wilga-wyoming --voice marta
```

Python 3.10 or newer is required.

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
ruff check . && ruff format --check .
pytest                          # fast tests, no models needed
WILGA_REAL_MODELS=1 pytest      # also synthesizes with the real models
```

## Troubleshooting

- **The server does not show up under Discovered.** Check that both containers use `network_mode: host`, then
  look for `Announced via zeroconf` in the logs. Otherwise add the integration by hand.
- **`/data is not writable`.** Run `sudo chown -R 1000:1000 wilga-data` on the host.
- **First start is slow.** The models are being downloaded. Later starts take a few seconds.
- **Port 10200 is taken** (for example by Piper). Set `WILGA_URI=tcp://0.0.0.0:10210`.
- **Security.** Wyoming has no authentication or encryption. Keep the port inside your local network and never
  expose it to the internet.

## License and credits

- The code in this repository is licensed under the [MIT License](LICENSE).
- [Wilga](https://huggingface.co/lion-ai/wilga) by **lion-ai** is licensed under
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Because the Docker image contains Wilga and
  downloads its models, **the image may only be used for non-commercial purposes.** See [NOTICE.md](NOTICE.md).
- Wilga's training data: Hi-Fi TTS (CC BY 4.0) and MC Speech (CC0).
- [Wyoming protocol](https://github.com/OHF-Voice/wyoming) by the Open Home Foundation.

This project is not affiliated with lion-ai or the Open Home Foundation.
