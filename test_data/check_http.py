"""Проверка работающего FastAPI, расчётов и частотной характеристики."""
from pathlib import Path
import math
import sys
import requests
import numpy as np
from scipy.signal import freqz_sos

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from signal_processor import sections

URL = "http://127.0.0.1:8000"


def check(name, data, expected, **params):
    response = requests.post(URL+"/analyze", files={"file": (name, data)},
                             params=params, timeout=30)
    assert response.status_code == expected, response.text[:200]
    body = response.json()
    assert body["status"] == ("success" if expected == 200 else "error")
    print(name, params, expected)
    return body


if __name__ == "__main__":
    assert "Swagger UI" in requests.get(URL+"/docs", timeout=5).text
    assert "post" in requests.get(URL+"/openapi.json", timeout=5).json()["paths"]["/analyze"]
    raw = Path(__file__).with_name("raw_signal.txt").read_bytes()
    d = check("ecg.txt", raw, 200)
    y = d["filtered_signal"]
    assert len(y) == len(d["raw_signal"]) == 2500
    events = d["detected_events"]
    assert [e["r"] for e in events] == list(range(150, 2500, 200))
    assert events[0]["qtc_ms"] is None
    for i, e in enumerate(events):
        k = e["tangent_index"]
        assert e["q_onset"] < e["r"] < e["t_peak"] < k < e["t_end"]
        hit = k + (e["baseline"] - y[k])/e["slope"]
        assert e["t_end"] == round(hit) and e["slope"] < 0
        assert math.isclose(e["qt_ms"], (hit-e["q_onset"])*4)
        if i:
            assert math.isclose(e["qtc_ms"], e["qt_ms"]/math.sqrt(.8))
    csv = b"\n".join(b"0,"+line for line in raw.splitlines())
    assert check("ecg.csv", csv, 200, column=1) == dict(d, column=1)
    assert not check("flat.txt", b"2\n"*500, 200)["detected_events"]
    for name, data in [("bad.bin", raw), ("empty.txt", b""), ("nan.txt", b"NaN"),
                       ("short.txt", b"0"), ("bad.csv", b"1,abc")]:
        check(name, data, 400, column=int(name.endswith(".csv")))
    check("fs.txt", raw, 422, fs=80)
    check("column.txt", raw, 422, column=-1)
    for fs in (125, 250, 360, 500, 1000):
        f = np.r_[np.linspace(.01, .2), np.linspace(.5, 40, 1000),
                  np.linspace(50, fs/2, 2000)]
        _, h = freqz_sos(sections(fs), worN=f, fs=fs)
        db = 20*np.log10(abs(h))
        assert db[(f >= .5) & (f <= 40)].min() >= -.50001
        assert db[(f <= .2) | (f >= 50)].max() <= -39.99999
        print("Filter OK", fs)
