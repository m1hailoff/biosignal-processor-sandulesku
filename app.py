from fastapi import FastAPI, File, Query, UploadFile
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import config as c
from service import analyze_file

app = FastAPI(title="Анализ ЭКГ • Вариант 12", version="1.0")


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"status":"error","detail":"Проверьте file, fs и column"}, 422)


@app.post("/analyze", summary="Рассчитать QT и QTc по ЭКГ")
def analyze(file: UploadFile = File(..., description="ЭКГ в TXT или CSV без заголовка"), fs: float = Query(c.DEFAULT_FS, gt=2*c.PASS_HZ[1], le=c.MAX_FS, description="Частота дискретизации, Гц"),
            column: int = Query(0, ge=0, description="Номер канала с нуля")):
    code, body = analyze_file(file.filename or "", file.file.read(c.MAX_BYTES+1), fs, column)
    return JSONResponse(body, status_code=code)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

