from math import isfinite
import config as c
from signal_processor import process_biosignal


def analyze_file(name, data, fs, column=0):
    try:
        if not name.lower().endswith((".txt",".csv")):
            raise ValueError("Разрешены только TXT и CSV")
        if len(data)>c.MAX_BYTES:
            raise ValueError("Файл слишком большой")
        if column<0:
            raise ValueError("Номер столбца должен быть неотрицательным")
        raw = []
        for n,line in enumerate(data.decode("utf-8-sig").splitlines(),1):
            if line.strip():
                fields = line.replace(";", " ").replace(",", " ").split()
                if "," in line or ";" in line:
                    fields = line.replace(";", ",").split(",")
                try:
                    value = float(fields[column])
                    if not isfinite(value) or abs(value)>c.MAX_ABS:
                        raise ValueError
                except (ValueError, IndexError):
                    raise ValueError(f"Ошибка данных в строке {n}")
                raw.append(value)
        if not raw:
            raise ValueError("Пустой файл")
        return 200, dict(status="success", fs=fs, column=column, **process_biosignal(raw,fs))
    except (ValueError, ArithmeticError) as err:
        return 400, dict(status="error", detail=str(err))

