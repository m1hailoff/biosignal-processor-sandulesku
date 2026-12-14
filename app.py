from fastapi import FastAPI, File, Query, UploadFile
import config as c

app = FastAPI(title="ЭКГ | Вариант 12")

@app.post("/analyze")
def analyze(file: UploadFile = File(...), fs: float = Query(c.DEFAULT_FS)):
    raise NotImplementedError

