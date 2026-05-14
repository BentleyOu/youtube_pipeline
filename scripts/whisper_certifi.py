#!/usr/bin/env python3
"""
Run OpenAI Whisper CLI using certifi's CA bundle.

Use this when Whisper fails downloading models with:
  SSLCertVerificationError / self-signed certificate in certificate chain

Also run (python.org installs on Mac):
  /Applications/Python\\ 3.13/Install\\ Certificates.command
"""
from __future__ import annotations

import ssl
import sys


def main() -> None:
    import certifi

    ssl._create_default_https_context = lambda: ssl.create_default_context(cafile=certifi.where())
    from whisper.transcribe import cli

    cli()


if __name__ == "__main__":
    main()
