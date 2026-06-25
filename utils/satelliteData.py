from sgp4.api import Satrec, jday
from datetime import datetime
import requests

TLE_URL = "https://celestrak.org/NORAD/elements/stations.txt"

def load_tles():
    data = requests.get(TLE_URL).text.strip().splitlines()

    sats = []
    for i in range(0, len(data), 3):
        name = data[i].strip()
        line1 = data[i+1].strip()
        line2 = data[i+2].strip()
        sats.append((name, Satrec.twoline2rv(line1, line2)))
    return sats


def get_positions(sats):
    now = datetime.utcnow()
    jd, fr = jday(now.year, now.month, now.day,
                  now.hour, now.minute, now.second)

    positions = []

    for name, sat in sats:
        e, r, v = sat.sgp4(jd, fr)
        if e == 0:
            x, y, z = r  # km in TEME frame

            # crude conversion to lat/lon (simple approximation)
            lon = (y / (abs(x) + 1e-9)) * 180 / 3.14159
            lat = (z / (abs(r[0]) + abs(r[1]) + abs(r[2]) + 1e-9)) * 90

            positions.append((name, lat, lon))

    return positions

