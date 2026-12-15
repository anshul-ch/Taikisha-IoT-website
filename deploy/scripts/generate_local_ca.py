"""Generate a 10-year local Root CA and an 825-day leaf server certificate for Caddy HTTPS.

Outputs (all inside gitignored `<repo>/.certs/`):
  - taikisha-local-ca.crt   (Public Root CA — safe to download and import in Chrome/browsers)
  - taikisha-local-ca.key   (Private Root CA key — NEVER served or committed)
  - localhost.crt           (825-day server cert signed by the Root CA)
  - localhost.key           (Private server key — NEVER served or committed)
"""

from __future__ import annotations

import argparse
import platform
import socket
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CERT_DIR = REPO_ROOT / ".certs"
CA_KEY = CERT_DIR / "taikisha-local-ca.key"
CA_CRT = CERT_DIR / "taikisha-local-ca.crt"
CA_SRL = CERT_DIR / "taikisha-local-ca.srl"
SERVER_KEY = CERT_DIR / "localhost.key"
SERVER_CSR = CERT_DIR / "localhost.csr"
SERVER_CRT = CERT_DIR / "localhost.crt"


def _collect_lan_ips() -> list[str]:
    ips = {"127.0.0.1"}
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            addr = info[4][0]
            if isinstance(addr, str) and addr:
                ips.add(addr)
    except OSError:
        pass
    return sorted(ips)


def _run_openssl(args: list[str]) -> None:
    subprocess.run(["openssl", *args], check=True, capture_output=True, text=True)


def generate_local_pki(force: bool = False) -> None:
    CERT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Generate 10-year Root CA if missing (or --force)
    if force or not (CA_KEY.is_file() and CA_CRT.is_file()):
        ca_cfg = CERT_DIR / ".openssl-ca.cnf"
        ca_cfg.write_text(
            "\n".join(
                [
                    "[req]",
                    "default_bits = 4096",
                    "prompt = no",
                    "default_md = sha256",
                    "distinguished_name = dn",
                    "x509_extensions = v3_ca",
                    "",
                    "[dn]",
                    "C = IN",
                    "O = Taikisha Engineering India Pvt. Ltd.",
                    "OU = IoT Department Local PKI",
                    "CN = Taikisha India IoT Local Root CA",
                    "",
                    "[v3_ca]",
                    "subjectKeyIdentifier = hash",
                    "authorityKeyIdentifier = keyid:always,issuer",
                    "basicConstraints = critical, CA:true, pathlen:0",
                    "keyUsage = critical, digitalSignature, cRLSign, keyCertSign",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        try:
            _run_openssl(
                [
                    "req",
                    "-x509",
                    "-nodes",
                    "-newkey",
                    "rsa:4096",
                    "-days",
                    "3650",
                    "-keyout",
                    str(CA_KEY),
                    "-out",
                    str(CA_CRT),
                    "-config",
                    str(ca_cfg),
                ]
            )
        finally:
            ca_cfg.unlink(missing_ok=True)

    # 2. Generate 825-day Server Certificate signed by our Root CA
    if force or not (SERVER_KEY.is_file() and SERVER_CRT.is_file()):
        san_entries = ["DNS:localhost", *(f"IP:{ip}" for ip in _collect_lan_ips()), "IP:::1"]
        server_cfg = CERT_DIR / ".openssl-server.cnf"
        server_ext = CERT_DIR / ".openssl-server-ext.cnf"

        server_cfg.write_text(
            "\n".join(
                [
                    "[req]",
                    "default_bits = 2048",
                    "prompt = no",
                    "default_md = sha256",
                    "distinguished_name = dn",
                    "",
                    "[dn]",
                    "C = IN",
                    "O = Taikisha Engineering India Pvt. Ltd.",
                    "CN = localhost",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        server_ext.write_text(
            "\n".join(
                [
                    "authorityKeyIdentifier = keyid,issuer",
                    "basicConstraints = critical, CA:FALSE",
                    "keyUsage = critical, digitalSignature, keyEncipherment",
                    "extendedKeyUsage = serverAuth",
                    f"subjectAltName = {','.join(san_entries)}",
                    "",
                ]
            ),
            encoding="utf-8",
        )

        try:
            _run_openssl(
                [
                    "req",
                    "-new",
                    "-nodes",
                    "-newkey",
                    "rsa:2048",
                    "-keyout",
                    str(SERVER_KEY),
                    "-out",
                    str(SERVER_CSR),
                    "-config",
                    str(server_cfg),
                ]
            )
            _run_openssl(
                [
                    "x509",
                    "-req",
                    "-in",
                    str(SERVER_CSR),
                    "-CA",
                    str(CA_CRT),
                    "-CAkey",
                    str(CA_KEY),
                    "-CAcreateserial",
                    "-out",
                    str(SERVER_CRT),
                    "-days",
                    "825",
                    "-sha256",
                    "-extfile",
                    str(server_ext),
                ]
            )
        finally:
            server_cfg.unlink(missing_ok=True)
            server_ext.unlink(missing_ok=True)
            SERVER_CSR.unlink(missing_ok=True)
            CA_SRL.unlink(missing_ok=True)

    print("Local PKI ready:")
    print(f"  Root CA (10 years):   {CA_CRT}")
    print(f"  Server Cert (825d):   {SERVER_CRT}")


def trust_local_ca() -> None:
    """Install the Local Root CA into the current user's OS trust store (Chrome/Edge/Safari)."""
    system = platform.system().lower()
    if system == "windows":
        subprocess.run(
            ["certutil", "-user", "-addstore", "Root", str(CA_CRT)],
            check=True,
        )
        print("Trusted Root CA in Windows Current User store. Restart Chrome/Edge to apply.")
    elif system == "darwin":
        subprocess.run(
            [
                "security",
                "add-trusted-cert",
                "-r",
                "trustRoot",
                "-k",
                str(Path.home() / "Library/Keychains/login.keychain-db"),
                str(CA_CRT),
            ],
            check=True,
        )
        print("Trusted Root CA in macOS login keychain. Restart Chrome/Safari to apply.")
    else:
        print("On Linux, run:")
        print(f"  sudo cp {CA_CRT} /usr/local/share/ca-certificates/taikisha-local-ca.crt")
        print("  sudo update-ca-certificates")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate local Root CA and 825-day server cert.")
    parser.add_argument("--force", action="store_true", help="Regenerate CA and server certificates.")
    parser.add_argument(
        "--trust",
        action="store_true",
        help="Install the Local Root CA into the OS/browser trust store after generating.",
    )
    args = parser.parse_args()
    generate_local_pki(force=args.force)
    if args.trust:
        trust_local_ca()
