<p align="center">
  <img src="assets/logo.png" alt="Logo wilga-wyoming" width="160">
</p>

<h1 align="center">wilga-wyoming</h1>

<p align="center">
  <a href="README.md">English</a> · <b>Polski</b>
</p>

<p align="center">
  <a href="https://github.com/LukaszC86/wilga-wyoming/actions/workflows/ci.yml"><img src="https://github.com/LukaszC86/wilga-wyoming/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/LukaszC86/wilga-wyoming/actions/workflows/docker.yml"><img src="https://github.com/LukaszC86/wilga-wyoming/actions/workflows/docker.yml/badge.svg" alt="Docker"></a>
  <a href="https://github.com/LukaszC86/wilga-wyoming/releases"><img src="https://img.shields.io/github/v/release/LukaszC86/wilga-wyoming" alt="Wydanie"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/kod-MIT-blue" alt="MIT"></a>
  <a href="NOTICE.md"><img src="https://img.shields.io/badge/model-CC%20BY--NC%204.0-orange" alt="CC BY-NC 4.0"></a>
</p>

Serwer syntezy mowy (TTS) w [protokole Wyoming](https://github.com/OHF-Voice/wyoming) dla modelu
[Wilga](https://huggingface.co/lion-ai/wilga), małego i szybkiego modelu głosu polskiego i angielskiego.
Po dodaniu do Home Assistanta masz naturalne polskie głosy w automatyzacjach, powiadomieniach i Assist,
w pełni lokalnie, na zwykłym procesorze.

## Możliwości

- **10 głosów:** 7 polskich i 3 angielskie, dźwięk 24 kHz.
- **Szybki na każdym CPU:** ok. 6 mln parametrów, mniej więcej 70× szybciej niż czas rzeczywisty na 4 wątkach. Bez GPU.
- **Poprawnie czyta polski tekst:** liczby, godziny, daty, jednostki i procenty są czytane słownie
  (`21,5°C` → „dwadzieścia jeden i pół stopnia Celsjusza”, `7:00` → „o siódmej”).
- **Automatyczne wykrywanie:** Home Assistant sam znajduje serwer (zeroconf / mDNS).
- **Strumieniowanie:** z agentem konwersacji opartym na LLM mowa zaczyna się już po pierwszym zdaniu.
- **Mały obraz Docker** dla `amd64` i `arm64`, z kontrolą stanu (healthcheck), działa bez uprawnień roota.

## Szybki start (Docker Compose)

```yaml
services:
  wilga-wyoming:
    image: ghcr.io/lukaszc86/wilga-wyoming:latest
    container_name: wilga-wyoming
    restart: unless-stopped
    network_mode: host            # wymagane do automatycznego wykrywania
    environment:
      - WILGA_VOICE=dorota
    volumes:
      - ./wilga-data:/data        # tu przy pierwszym starcie pobiorą się modele (ok. 50 MB)
```

```bash
mkdir -p wilga-data && sudo chown 1000:1000 wilga-data   # kontener działa jako uid 1000
docker compose up -d wilga-wyoming
docker logs -f wilga-wyoming        # poczekaj na „Ready on tcp://0.0.0.0:10200”
```

Albo samym Dockerem:

```bash
docker run -d --name wilga-wyoming --restart unless-stopped --network host \
  -v "$PWD/wilga-data:/data" ghcr.io/lukaszc86/wilga-wyoming:latest
```

Więcej wariantów jest w [`docker-compose.example.yml`](docker-compose.example.yml).

## Dodanie do Home Assistanta

### Automatyczne wykrywanie (zalecane)

Serwer ogłasza się w sieci lokalnej jako `_wyoming._tcp` pod nazwą `wilga`.
Home Assistant pokazuje go w **Ustawienia → Urządzenia oraz usługi → Wykryte**. Wystarczy kliknąć **Dodaj**.

Wykrywanie korzysta z multicastu (mDNS), więc działa tylko wtedy, gdy **oba** kontenery widzą sieć lokalną:

| Home Assistant działa jako | wilga-wyoming powinna mieć | Wykrywanie |
| --- | --- | --- |
| Home Assistant OS / Supervised | `network_mode: host` na dowolnym hoście w LAN | ✅ działa |
| Docker z `network_mode: host` | `network_mode: host` | ✅ działa |
| Docker w sieci bridge | tę samą sieć Dockera, `WILGA_NO_ZEROCONF=1` | ❌ dodaj ręcznie |

Jeśli serwer ogłasza zły adres IP (np. na hoście z kilkoma kartami sieciowymi),
ustaw go ręcznie: `WILGA_ZEROCONF_HOST=192.168.1.10`.

### Dodanie ręczne

**Ustawienia → Urządzenia oraz usługi → Dodaj integrację → Wyoming Protocol**, potem podaj hosta
(adres IP serwera albo nazwę kontenera `wilga-wyoming` we wspólnej sieci Dockera) i port `10200`.

### Użycie

Komunikat z automatyzacji lub skryptu:

```yaml
action: tts.speak
target:
  entity_id: tts.wilga   # Twoja encja TTS Wilgi
data:
  media_player_entity_id: media_player.salon
  message: "Pranie skończone. Temperatura na zewnątrz: 3,5°C."
  options:
    voice: marta
```

W Assist: **Ustawienia → Asystenci głosowi**, wybierz asystenta, jako zamianę tekstu na mowę ustaw **wilga**
i wybierz głos. Strumieniowanie włącza się samo, jeśli agent konwersacji je obsługuje.

## Głosy

| Głos | Język | Płeć | Uwagi |
| --- | --- | --- | --- |
| `dorota` | polski | kobieta | domyślny w Wildze |
| `marta` | polski | kobieta | |
| `zosia` | polski | kobieta | |
| `nela` | polski | kobieta | |
| `tomasz` | polski | mężczyzna | |
| `kuba` | polski | mężczyzna | |
| `jerzy` | polski | mężczyzna | |
| `emma` | angielski | kobieta | |
| `james` | angielski | mężczyzna | |
| `henry` | angielski | mężczyzna | |

Polskie głosy są syntetyczne (zaprojektowane przez autorów Wilgi). Angielskie pochodzą od lektorów z Hi-Fi TTS.
Styl jest spokojny, lektorski, co dobrze pasuje do komunikatów i powiadomień.

## Konfiguracja

Każdą opcję można ustawić zmienną środowiskową albo argumentem wiersza poleceń.

| Zmienna środowiskowa | Argument | Domyślnie | Opis |
| --- | --- | --- | --- |
| `WILGA_VOICE` | `--voice` | `dorota` | Głos używany, gdy Home Assistant nie poda żadnego |
| `WILGA_LANGUAGES` | `--languages` | `pl,en` | Ładowane języki (`pl`, `en`). Jeden język to mniej pamięci |
| `WILGA_SPEED` | `--speed` | `1.0` | Tempo mowy, powyżej 1 szybciej |
| `WILGA_PITCH_SHIFT` | `--pitch-shift` | `0.0` | Zmiana wysokości, `0.058` ≈ półton w górę |
| `WILGA_PITCH_RANGE` | `--pitch-range` | `1.0` | Zakres intonacji, poniżej 1 bardziej płasko |
| `WILGA_SENTENCE_GAP` | `--sentence-gap` | `0.0` | Dodatkowa cisza między zdaniami, w sekundach |
| `WILGA_THREADS` | `--threads` | wszystkie rdzenie | Wątki CPU dla ONNX Runtime |
| `WILGA_URI` | `--uri` | `tcp://0.0.0.0:10200` | Adres nasłuchu |
| `WILGA_ZEROCONF_NAME` | `--zeroconf-name` | `wilga` | Nazwa ogłaszana Home Assistantowi |
| `WILGA_ZEROCONF_HOST` | `--zeroconf-host` | automatycznie | Adres IP ogłaszany Home Assistantowi |
| `WILGA_NO_ZEROCONF` | `--no-zeroconf` | wyłączone | Wyłącza automatyczne wykrywanie |
| `WILGA_MODEL_DIR` | `--model-dir` | – | Lokalne modele (`<dir>/pl`, `<dir>/en`) zamiast pobierania |
| `WILGA_DEBUG` | `--debug` | wyłączone | Szczegółowe logi, m.in. czas syntezy |

## Wymagania

- Dowolny procesor x86-64 lub ARM64. Bez GPU.
- Kilkaset MB RAM przy obu językach (przykład ogranicza do 512 MB).
- Internet tylko przy pierwszym starcie, do pobrania modeli z Hugging Face (ok. 50 MB). Potem serwer działa offline.

## Uruchomienie bez Dockera

```bash
pip install git+https://github.com/LukaszC86/wilga-wyoming
wilga-wyoming --voice marta
```

Wymagany Python 3.10 lub nowszy.

## Rozwój

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
ruff check . && ruff format --check .
pytest                          # szybkie testy, bez modeli
WILGA_REAL_MODELS=1 pytest      # dodatkowo synteza prawdziwymi modelami
```

## Rozwiązywanie problemów

- **Serwer nie pojawia się w Wykrytych.** Sprawdź, czy oba kontenery mają `network_mode: host`, i poszukaj
  w logach `Announced via zeroconf`. W razie czego dodaj integrację ręcznie.
- **`/data is not writable`.** Na hoście uruchom `sudo chown -R 1000:1000 wilga-data`.
- **Pierwszy start trwa dłużej.** Pobierają się modele. Kolejne starty trwają kilka sekund.
- **Port 10200 jest zajęty** (np. przez Pipera). Ustaw `WILGA_URI=tcp://0.0.0.0:10210`.
- **Bezpieczeństwo.** Wyoming nie ma uwierzytelniania ani szyfrowania. Port trzymaj w sieci lokalnej
  i nigdy nie wystawiaj go do internetu.

## Licencja i podziękowania

- Kod w tym repozytorium jest na [licencji MIT](LICENSE).
- [Wilga](https://huggingface.co/lion-ai/wilga) autorstwa **lion-ai** jest na licencji
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.pl). Obraz Docker zawiera Wilgę i pobiera
  jej modele, dlatego **obrazu wolno używać tylko niekomercyjnie.** Szczegóły w [NOTICE.md](NOTICE.md).
- Dane treningowe Wilgi: Hi-Fi TTS (CC BY 4.0) i MC Speech (CC0).
- [Protokół Wyoming](https://github.com/OHF-Voice/wyoming) od Open Home Foundation.

Projekt nie jest powiązany z lion-ai ani z Open Home Foundation.
