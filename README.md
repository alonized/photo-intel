# photo-intel

Pull the parts of photo metadata that matter for an investigation.

```
$ photo-intel holiday/IMG_2041.jpg

holiday/IMG_2041.jpg
  size        4032x3024
  format      JPEG
  camera      Apple iPhone 13
  lens        iPhone 13 back dual wide camera 5.1mm f/1.6
  software    17.1.2
  taken       2023-08-14T19:42:10+02:00
  gps         43.769562, 11.255814  alt 52.3m  facing 214.6°
              https://www.openstreetmap.org/?mlat=43.769562&mlon=11.255814#map=17/43.769562/11.255814
```
<sub>example output</sub>

| field | why it matters |
|---|---|
| **gps** | exact spot, altitude and the direction the camera faced |
| **taken** | local capture time *and* the UTC offset, which tells you the timezone |
| **camera / lens / serial** | link photos to the same device |
| **software** | edited in Lightroom/Photoshop? phone OS version? |
| **artist / copyright** | names people forget are baked into their camera settings |

Point it at a folder to sweep everything, or use `--gps-only` to list just the photos that give away a location.

```bash
photo-intel ./dump --gps-only
photo-intel ./dump --json > meta.json
```

Most social networks strip EXIF on upload. Originals from email attachments, cloud shares, forums and file dumps usually still have it.

## install

```bash
pip install git+https://github.com/alonized/photo-intel
```

MIT
