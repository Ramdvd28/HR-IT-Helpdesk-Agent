"""Download the pinned English Whisper model once for local CPU inference."""

import hashlib
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(".models/base.en")
REV = "3d3d5dee26484f91867d81cb899cfcf72b96be6c"
BASE = f"https://huggingface.co/Systran/faster-whisper-base.en/resolve/{REV}"
FILES = {
    "config.json": "f3bc3821e9fc76a27bae538e11ae5b677dcdd352b4600429ce7951d398569aeb",
    "tokenizer.json": "929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df",
    "vocabulary.txt": "ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf",
    "model.bin": "2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef",
}


def verified(path, digest):
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == digest


def install():
    ROOT.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        target = ROOT / name
        if verified(target, digest):
            continue
        tmp = target.with_suffix(".part")
        sha = hashlib.sha256()
        with (
            urlopen(f"{BASE}/{name}", timeout=90) as response,
            tmp.open("wb") as stream,
        ):
            while chunk := response.read(1024 * 1024):
                sha.update(chunk)
                stream.write(chunk)
        print(name, sha.hexdigest(), flush=True)
        if sha.hexdigest() != digest:
            raise ValueError(f"Checksum mismatch for {name}")
        tmp.replace(target)


if __name__ == "__main__":
    install()
