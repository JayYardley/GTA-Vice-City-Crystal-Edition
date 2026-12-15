#!/usr/bin/env python3
"""Extract original, byte-preserved calibration resource candidates.

Run against the private source tree. Never commit extracted game artwork.
No PC/reVC substitution. A native RenderWare texture decoder/upload adapter
is still required. Names alone do not prove that a user-supplied asset is stock.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
NEO = {
    "neo/UserInterface/fonts/RWFont.dds": 0xE624918F,
    "neo/UserInterface/fonts/RwFont.met": 0x020D2FED,
    "neo/UserInterface/fonts/RWSFArborcrestHeavy.dds": 0x1D6E26E0,
    "neo/UserInterface/fonts/RWSFArborcrestHeavy.met": 0xCE1EBB1D,
    "neo/UserInterface/UserInterface.txd": 0x74019EA0,
}
MODELS = ("hud.txd", "fonts.txd")
MAX_ASSET = 32 * 1024 * 1024

def record(name, data, source, verified, output):
    dest = output / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.read_bytes() != data:
        raise ValueError(f"Refusing to overwrite different output: {dest}")
    if not dest.exists():
        dest.write_bytes(data)
    return {"path": name, "source": source, "bytes": len(data),
            "crc32": f"{zlib.crc32(data):08X}",
            "sha256": hashlib.sha256(data).hexdigest(),
            "matches_archived_rev0_crc": verified}

def extract(rev, output, models_dir):
    xbe = (rev / "34903733.xbe").read_bytes()
    if len(xbe) != 3067904 or zlib.crc32(xbe) != 0x83A9CDC8:
        raise ValueError("Unexpected retail Rev0 XBE")
    result = {"retail_xbe_crc32": "83A9CDC8", "assets": [], "missing": []}
    with zipfile.ZipFile(rev / "neo.zip") as archive:
        for name, crc in NEO.items():
            info = archive.getinfo(name)
            if info.CRC != crc or info.file_size > MAX_ASSET:
                raise ValueError(f"Unexpected Rev0 archive entry: {name}")
            data = archive.read(info)  # zipfile also checks CRC
            if zlib.crc32(data) != crc:
                raise ValueError(f"CRC mismatch: {name}")
            result["assets"].append(record(name,data,"Rev0/neo.zip",True,output))
    # Only an explicitly supplied retail MODELS directory or archived Rev0
    # models.zip is accepted. No recursive search of mods or reVC checkout.
    model_zip = rev / "models.zip"
    for target in MODELS:
        data = None
        source = None
        if models_dir:
            matches = [p for p in models_dir.iterdir()
                       if p.is_file() and p.name.lower() == target]
            if len(matches) > 1:
                raise ValueError(f"Ambiguous retail model asset: {target}")
            if matches:
                if matches[0].stat().st_size > MAX_ASSET:
                    raise ValueError("Oversized asset")
                data, source = matches[0].read_bytes(), "supplied retail MODELS"
        elif model_zip.is_file():
            with zipfile.ZipFile(model_zip) as archive:
                matches = [i for i in archive.infolist()
                           if i.filename.replace("\\", "/").lower() == "models/" + target]
                if len(matches) > 1:
                    raise ValueError(f"Ambiguous archived model asset: {target}")
                if matches:
                    if matches[0].file_size > MAX_ASSET:
                        raise ValueError("Oversized asset")
                    data, source = archive.read(matches[0]), "Rev0/models.zip"
        if data is None:
            result["missing"].append("MODELS/" + target.upper())
        else:
            # Exact hashes must be established from an original retail dump
            # before these unverified candidates are embedded in an XBE.
            if len(data) < 12 or int.from_bytes(data[:4], "little") != 0x16:
                raise ValueError(f"Not a RenderWare texture dictionary: {target}")
            if int.from_bytes(data[4:8], "little") != len(data)-12:
                raise ValueError(f"Invalid outer TXD length: {target}")
            result["assets"].append(record("models/"+target,data,source,False,output))
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rev0", type=Path, default=ROOT/"source"/"Rev0")
    parser.add_argument("--models-dir", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    manifest = extract(args.rev0, args.output, args.models_dir)
    print(json.dumps(manifest, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
