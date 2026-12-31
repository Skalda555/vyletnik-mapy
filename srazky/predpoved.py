"""Hodinové srážky z modelu ALADIN (ČHMÚ, CC BY 4.0) pro aplikaci Výletník.

    python predpoved.py srazky.bin.gz

Stáhne nejnovější běh SURFPREC_TOTAL (rozlišení asi 1 km), přečte prvních HOURS
hodin, úhrny rozdělí po hodinách a zmenší na mřížku asi 2 km. Jen standardní
knihovna. Kopie běží v GitHub Actions ve vyletnik-mapy (srazky/predpoved.py).

Výstup (gzip): b"SRZ1", začátek běhu (s, UTC, int64), šířka, výška, počet hodin
(uint16), jih, západ, krok šířky, krok délky (float32; první buňka), potom bajty
[hodina][řádek od jihu][sloupec od západu] s hodnotou round(sqrt(mm) * 20).
"""
import bz2
import datetime
import gzip
import math
import re
import struct
import sys
import urllib.request

BASE = "https://opendata.chmi.cz/meteorology/weather/nwp_aladin/CZ_1km/"
HOURS = 36


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "vyletnik-srazky"})
    return urllib.request.urlopen(request, timeout=120)


def latest_run():
    """Adresa a začátek nejnovějšího běhu."""
    found = []
    for run in ("00", "06", "12", "18"):
        with fetch(BASE + run + "/") as response:
            listing = response.read().decode("utf-8", "replace")
        for name, stamp in re.findall(r'href="(ALADCZ1K4opendata_(\d{10})_SURFPREC_TOTAL\.grb\.bz2)"', listing):
            found.append((stamp, BASE + run + "/" + name))
    stamp, url = max(found)
    start = datetime.datetime.strptime(stamp, "%Y%m%d%H").replace(tzinfo=datetime.timezone.utc)
    return url, int(start.timestamp())


def messages(stream):
    """Zprávy GRIB1 z rozbalovaného proudu; čte jen tolik, kolik volající spotřebuje."""
    unpack, buffer = bz2.BZ2Decompressor(), bytearray()
    while True:
        while len(buffer) >= 8:
            if buffer[:4] != b"GRIB" or buffer[7] != 1:
                raise ValueError("čekám GRIB verze 1")
            size = int.from_bytes(buffer[4:7], "big")
            if len(buffer) < size:
                break
            yield bytes(buffer[:size])
            del buffer[:size]
        chunk = stream.read(1 << 20)
        if not chunk:
            return
        buffer += unpack.decompress(chunk)


def signed(raw):
    """Číslo se znaménkem v nejvyšším bitu, jak ho zapisuje GRIB1."""
    value = int.from_bytes(raw, "big")
    top = 1 << (8 * len(raw) - 1)
    return -(value - top) if value & top else value


def ibm_float(raw):
    sign = -1 if raw[0] & 0x80 else 1
    return sign * int.from_bytes(raw[1:], "big") / (1 << 24) * 16.0 ** ((raw[0] & 0x7F) - 64)


def decode(message):
    """(hodina předpovědi, mřížka, hodnoty v mm po řádcích od jihu)."""
    at = 8
    pds = message[at:at + int.from_bytes(message[at:at + 3], "big")]
    at += len(pds)
    if pds[8] != 61 or pds[20] != 10 or pds[17] != 1 or pds[7] != 0x80:
        raise ValueError("neočekávaný popis pole")
    hour = int.from_bytes(pds[18:20], "big")
    decimal = signed(pds[26:28])
    gds = message[at:at + int.from_bytes(message[at:at + 3], "big")]
    at += len(gds)
    if gds[5] != 0 or gds[27] != 0x40:
        raise ValueError("neočekávaná mřížka")
    width, height = int.from_bytes(gds[6:8], "big"), int.from_bytes(gds[8:10], "big")
    south, west = signed(gds[10:13]) / 1000, signed(gds[13:16]) / 1000
    north, east = signed(gds[17:20]) / 1000, signed(gds[20:23]) / 1000
    grid = (width, height, south, west, (north - south) / (height - 1), (east - west) / (width - 1))
    bds = message[at:at + int.from_bytes(message[at:at + 3], "big")]
    if bds[3] & 0xF0:
        raise ValueError("neočekávané balení")
    scale, reference, bits = 2.0 ** signed(bds[4:6]), ibm_float(bds[6:10]), bds[10]
    count, divide = width * height, 10.0 ** decimal
    data = bds[11:]
    if bits == 0:
        return hour, grid, [reference / divide] * count
    if bits % 8 == 0:
        step = bits // 8
        raw = [int.from_bytes(data[i:i + step], "big") for i in range(0, count * step, step)]
    else:
        raw, pool, held, mask, source = [], 0, 0, (1 << bits) - 1, iter(data)
        for _ in range(count):
            while held < bits:
                pool, held = (pool << 8) | next(source), held + 8
            held -= bits
            raw.append((pool >> held) & mask)
            pool &= (1 << held) - 1
    return hour, grid, [(reference + x * scale) / divide for x in raw]


def shrink(values, width, height):
    """Průměr bloků 2 × 2."""
    out_w, out_h = (width + 1) // 2, (height + 1) // 2
    out = []
    for row in range(out_h):
        rows = [r * width for r in (2 * row, 2 * row + 1) if r < height]
        for col in range(out_w):
            cols = [c for c in (2 * col, 2 * col + 1) if c < width]
            out.append(sum(values[r + c] for r in rows for c in cols) / (len(rows) * len(cols)))
    return out_w, out_h, out


def code(mm):
    return min(255, int(math.sqrt(max(0.0, mm)) * 20 + 0.5))


def build(stream, start):
    layers, previous, header = [], None, None
    for message in messages(stream):
        hour, (width, height, south, west, dlat, dlon), total = decode(message)
        if hour != len(layers) + 1:
            raise ValueError("hodiny nejdou po sobě")
        hourly = total if previous is None else [t - p for t, p in zip(total, previous)]
        previous = total
        out_w, out_h, small = shrink(hourly, width, height)
        layers.append(bytes(code(v) for v in small))
        # Souřadnice jsou středy buněk zmenšené mřížky.
        header = (out_w, out_h, south + dlat / 2, west + dlon / 2, dlat * 2, dlon * 2)
        if len(layers) == HOURS:
            break
    if len(layers) < HOURS:
        raise ValueError("soubor skončil dřív")
    out_w, out_h, south, west, dlat, dlon = header
    return struct.pack(">4sqHHHffff", b"SRZ1", start, out_w, out_h, HOURS, south, west, dlat, dlon) + b"".join(layers)


if __name__ == "__main__":
    url, start = latest_run()
    with fetch(url) as response:
        data = build(response, start)
    with open(sys.argv[1], "wb") as out:
        out.write(gzip.compress(data, 9, mtime=0))
    print(url.rsplit("/", 1)[1], "->", len(gzip.compress(data, 9, mtime=0)), "B")
