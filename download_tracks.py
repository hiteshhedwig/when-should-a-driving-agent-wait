"""Optional public-data refresh. No API key. Reproduce the original half-second sample."""

import argparse
import csv
import hashlib
from io import StringIO
from urllib.parse import urlencode
from urllib.request import urlopen

from study import ROOT

DATA = ROOT / ".local-data"
BASE = "https://data.transportation.gov/resource/8ect-6jqj.csv?"
START = 1118846978900
FIELDS = "vehicle_id,frame_id,global_time,lane_id,local_y,v_length,v_vel,following"
CHUNKS = range(0, 9000, 1000)


TEST_START = 1118847842000


def url(start, later=False):
    lower, upper = (1118847880000, 1118848742000) if later else (1118846979700, 1118847879700)
    return BASE + urlencode(
        {
            "$select": FIELDS,
            "$where": (
                f"location='us-101' AND global_time >= {lower} "
                f"AND global_time < {upper} AND frame_id % 5 = 0 "
                f"AND frame_id >= {start} AND frame_id < {start + 1000}"
            ),
            "$order": "frame_id,vehicle_id,global_time",
            "$limit": "50000",
        }
    )


def fetch(later=False):
    DATA.mkdir(exist_ok=True)
    for start in CHUNKS:
        dest = DATA / (("later-" if later else "") + f"us101-{start}.csv")
        if not dest.is_file():
            with urlopen(url(start, later), timeout=120) as response:
                data = response.read()
            rows = list(csv.reader(StringIO(data.decode("utf8"))))
            offset = 0
            while len(rows) - 1 - offset == 50000:
                offset += 50000
                with urlopen(
                    url(start, later) + "&%24offset=" + str(offset), timeout=120
                ) as response:
                    extra = response.read()
                header, body = extra.split(b"\n", 1)
                if header != data.split(b"\n", 1)[0]:
                    raise ValueError("Pagination header mismatch")
                data += body
                rows.extend(csv.reader(StringIO(body.decode("utf8"))))
            if rows[0] != FIELDS.split(",") or len(rows) <= 1:
                raise ValueError("Malformed public dataset")
            if not all(
                len(r) == 8 and start <= int(r[1]) < start + 1000 and int(r[1]) % 5 == 0
                for r in rows[1:]
            ):
                raise ValueError("Unexpected frame or malformed row")
            dest.write_bytes(data)
        print(dest.name, hashlib.sha256(dest.read_bytes()).hexdigest(), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--later", action="store_true")
    fetch(p.parse_args().later)
