from PIL import Image

from photo_intel import dms_to_deg, read


def make(tmp_path, gps=True):
    img = Image.new("RGB", (40, 30), "red")
    exif = Image.Exif()
    exif[0x010F] = "Canon"            # Make
    exif[0x0110] = "EOS 80D"          # Model
    exif[0x0131] = "Adobe Lightroom"  # Software
    exif[0x0132] = "2021:07:04 18:22:01"
    if gps:
        exif[0x8825] = {1: "N", 2: (52.0, 22.0, 23.16), 3: "E", 4: (4.0, 53.0, 33.36)}
    p = tmp_path / "x.jpg"
    img.save(p, exif=exif)
    return p


def test_dms():
    assert dms_to_deg((52, 22, 23.16), "N") == 52.373100
    assert dms_to_deg((4, 53, 33.36), "W") == -4.8926


def test_read_gps_and_camera(tmp_path):
    r = read(make(tmp_path))
    assert r["camera"] == "Canon EOS 80D"
    assert r["software"] == "Adobe Lightroom"
    assert r["taken"].startswith("2021-07-04T18:22:01")
    assert r["gps"]["lat"] == 52.3731 and r["gps"]["lon"] == 4.8926
    assert "openstreetmap" in r["gps"]["osm"]


def test_no_exif(tmp_path):
    p = tmp_path / "plain.png"
    Image.new("RGB", (5, 5)).save(p)
    assert "note" in read(p)
