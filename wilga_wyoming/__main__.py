"""Command line entry point: python -m wilga_wyoming."""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import logging
import os
from functools import partial

from wyoming.server import AsyncServer, AsyncTcpServer

from . import __version__
from .engine import VOICES, SpeechOptions, WilgaEngine
from .handler import WilgaEventHandler, build_info

_LOGGER = logging.getLogger("wilga_wyoming")


def _env(name: str, default=None):
    return os.environ.get(f"WILGA_{name}", default)


def _bool_env(name: str) -> bool:
    return str(_env(name, "")).lower() in ("1", "true", "yes", "on")


def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="wilga-wyoming", description=__doc__)
    p.add_argument("--uri", default=_env("URI", "tcp://0.0.0.0:10200"), help="unix:// or tcp://host:port")
    p.add_argument(
        "--languages",
        default=_env("LANGUAGES", "pl,en"),
        help="comma separated: pl, en (first one gives the default voice)",
    )
    p.add_argument("--voice", default=_env("VOICE"), help="default voice, e.g. marta")
    p.add_argument("--speed", type=float, default=float(_env("SPEED", 1.0)), help="1.0 normal, >1 faster")
    p.add_argument("--pitch-shift", type=float, default=float(_env("PITCH_SHIFT", 0.0)), help="0.058 = 1 semitone")
    p.add_argument("--pitch-range", type=float, default=float(_env("PITCH_RANGE", 1.0)), help="scales intonation")
    p.add_argument(
        "--sentence-gap", type=float, default=float(_env("SENTENCE_GAP", 0.0)), help="seconds between sentences"
    )
    p.add_argument("--threads", type=int, default=int(_env("THREADS", 0)) or None, help="ONNX threads (default all)")
    p.add_argument("--model-dir", default=_env("MODEL_DIR"), help="local models (<dir>/pl, <dir>/en), no download")
    p.add_argument(
        "--zeroconf-name", default=_env("ZEROCONF_NAME", "wilga"), help="name announced to Home Assistant via mDNS"
    )
    p.add_argument("--no-zeroconf", action="store_true", default=_bool_env("NO_ZEROCONF"), help="do not announce")
    p.add_argument("--zeroconf-host", default=_env("ZEROCONF_HOST"), help="IP to announce (default: auto)")
    p.add_argument("--debug", action="store_true", default=_bool_env("DEBUG"), help="debug logging")
    p.add_argument("--version", action="version", version=__version__)
    return p.parse_args(argv)


async def run(args: argparse.Namespace) -> None:
    languages = [lang.strip().lower() for lang in args.languages.split(",") if lang.strip()]
    unknown = [lang for lang in languages if lang not in VOICES]
    if unknown:
        raise SystemExit(f"Unknown language(s): {', '.join(unknown)}. Available: {', '.join(VOICES)}")

    cache = os.environ.get("HF_HOME")
    if not args.model_dir and cache and os.path.isdir(cache) and not os.access(cache, os.W_OK):
        raise SystemExit(
            f"{cache} is not writable for uid {os.getuid()}, so the models cannot be downloaded. "
            f"Fix it on the host, e.g.: sudo chown -R {os.getuid()}:{os.getgid()} <your data folder>"
        )

    options = SpeechOptions(args.speed, args.pitch_shift, args.pitch_range, args.sentence_gap)
    engine = await asyncio.to_thread(WilgaEngine, languages, args.voice, options, args.threads, args.model_dir)
    info = build_info(engine, engine.version)

    server = AsyncServer.from_uri(args.uri)
    if not args.no_zeroconf:
        if not isinstance(server, AsyncTcpServer):
            raise SystemExit("Zeroconf requires a tcp:// URI (or use --no-zeroconf)")
        from wyoming.zeroconf import HomeAssistantZeroconf

        hass_zeroconf = HomeAssistantZeroconf(name=args.zeroconf_name, port=server.port, host=args.zeroconf_host)
        await hass_zeroconf.register_server()
        _LOGGER.info("Announced via zeroconf as %s at %s:%s", args.zeroconf_name, hass_zeroconf.host, server.port)

    _LOGGER.info("Ready on %s (default voice: %s)", args.uri, engine.default_voice.name)
    await server.run(partial(WilgaEventHandler, info, engine))


def main(argv=None) -> None:
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(run(args))


if __name__ == "__main__":
    main()
