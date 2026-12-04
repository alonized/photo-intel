"""photo-intel: pull the useful OSINT bits out of photo metadata.

GPS position (with map links), capture time + timezone offset, camera/phone model,
lens, software used to edit it, and the serial numbers some cameras leave behind.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from PIL import ExifTags, Image

__version__ = "0.1.0"
TAGS = ExifTags.TAGS
GPSTAGS = ExifTags.GPSTAGS
EXTS = {".jpg", ".jpeg", ".tif", ".tiff", ".png", ".webp", ".heic"}


def _f(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError, ZeroDivisionError):
        return float("nan")


def dms_to_deg(dms, ref: str) -> float:
    d, m, s = (_f(x) for x in dms)
    deg = d + m / 60 + s / 3600
    return round(-deg if ref in ("S", "W") else deg, 6)


def read(path: str | Path) -> dict:
    img = Image.open(path)
    exif = img.getexif()
    flat = {TAGS.get(k, k): v for k, v in exif.items()}
    for ifd in (ExifTags.IFD.Exif,):
        try:
            flat.update({TAGS.get(k, k): v for k, v in exif.get_ifd(ifd).items()})
        except Exception:
            pass
    gps_raw = {}
    try:
        gps_raw = {GPSTAGS.get(k, k): v for k, v in exif.get_ifd(ExifTags.IFD.GPSInfo).items()}
    except Exception:
        pass

    out: dict = {"file": str(path), "size": f"{img.width}x{img.height}", "format": img.format}
    cam = " ".join(str(flat[k]).strip("\x00 ") for k in ("Make", "Model") if flat.get(k))
    if cam:
        out["camera"] = cam
    for key, name in (("LensModel", "lens"), ("Software", "software"), ("Artist", "artist"),
                      ("Copyright", "copyright"), ("BodySerialNumber", "serial"), ("LensSerialNumber", "lens_serial"),
                      ("ImageDescription", "description")):
        if flat.get(key):
            out[name] = str(flat[key]).strip("\x00 ")
    taken = flat.get("DateTimeOriginal") or flat.get("DateTime")
    if taken:
        try:
            t = datetime.strptime(str(taken), "%Y:%m:%d %H:%M:%S")
            off = flat.get("OffsetTimeOriginal") or flat.get("OffsetTime")
            out["taken"] = t.isoformat() + (str(off) if off else "")
        except ValueError:
            out["taken"] = str(taken)
    if "GPSLatitude" in gps_raw and "GPSLongitude" in gps_raw:
        lat = dms_to_deg(gps_raw["GPSLatitude"], gps_raw.get("GPSLatitudeRef", "N"))
        lon = dms_to_deg(gps_raw["GPSLongitude"], gps_raw.get("GPSLongitudeRef", "E"))
        g = {"lat": lat, "lon": lon,
             "google": f"https://www.google.com/maps?q={lat},{lon}",
             "osm": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"}
        if "GPSAltitude" in gps_raw:
            g["altitude_m"] = round(_f(gps_raw["GPSAltitude"]), 1)
        if "GPSImgDirection" in gps_raw:
            g["facing_deg"] = round(_f(gps_raw["GPSImgDirection"]), 1)
        out["gps"] = g
    if not exif:
        out["note"] = "no exif. most social media strips it; try the original file"
    return out


def iter_files(paths: list[str]):
    for p in map(Path, paths):
        if p.is_dir():
            yield from sorted(f for f in p.rglob("*") if f.suffix.lower() in EXTS)
        else:
            yield p


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="photo-intel", description="osint from photo metadata")
    ap.add_argument("paths", nargs="+", help="images or folders")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--gps-only", action="store_true", help="only list photos that have a location")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    a = ap.parse_args(argv)
    rows = []
    for f in iter_files(a.paths):
        try:
            r = read(f)
        except Exception as e:
            r = {"file": str(f), "error": str(e)}
        if a.gps_only and "gps" not in r:
            continue
        rows.append(r)
    if a.json:
        print(json.dumps(rows, indent=2, default=str))
        return 0
    for r in rows:
        print(f"\n{r['file']}")
        for k, v in r.items():
            if k == "file":
                continue
            if k == "gps":
                print(f"  {'gps':<12}{v['lat']}, {v['lon']}" + (f"  alt {v['altitude_m']}m" if 'altitude_m' in v else "")
                      + (f"  facing {v['facing_deg']}°" if 'facing_deg' in v else ""))
                print(f"  {'':<12}{v['osm']}")
            else:
                print(f"  {k:<12}{v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
