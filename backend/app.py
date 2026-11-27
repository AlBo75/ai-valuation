
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pathlib import Path
import sqlite3, uuid, shutil, os, re
from datetime import datetime, timezone

# In the installed/frozen app, persist user data outside the executable bundle.
# In development, keep the data folder inside the source project.
import sys
if getattr(sys, "frozen", False):
    base = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "AI Valuation"
else:
    base = Path(__file__).resolve().parents[1] / "data"
DATA = base
DOCS = DATA / "documents"
DB = DATA / "valuation.sqlite3"
DATA.mkdir(parents=True, exist_ok=True)
DOCS.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="AI Valuation Local API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS companies(
          id TEXT PRIMARY KEY, name TEXT NOT NULL, ticker TEXT DEFAULT '',
          market TEXT DEFAULT 'MOEX', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS projects(
          id TEXT PRIMARY KEY, company_id TEXT NOT NULL, name TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'Черновик', created_at TEXT NOT NULL,
          FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS documents(
          id TEXT PRIMARY KEY, project_id TEXT NOT NULL, filename TEXT NOT NULL,
          stored_path TEXT NOT NULL, size_bytes INTEGER NOT NULL, created_at TEXT NOT NULL,
          FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS extracted_values(
          id TEXT PRIMARY KEY, document_id TEXT NOT NULL, metric TEXT NOT NULL,
          value TEXT NOT NULL, period TEXT DEFAULT '', unit TEXT DEFAULT '',
          page_number TEXT, evidence TEXT DEFAULT '', confidence TEXT DEFAULT 'review',
          created_at TEXT NOT NULL,
          FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE
        );
        """)
init_db()

def now(): return datetime.now(timezone.utc).isoformat()

class CompanyIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    ticker: str = Field(default="", max_length=32)
    market: str = Field(default="MOEX", max_length=32)

class ProjectIn(BaseModel):
    company_id: str
    name: str = Field(min_length=1, max_length=160)

@app.get("/health")
def health():
    return {"status":"ok", "database":str(DB), "storage":"local"}

@app.get("/companies")
def companies():
    with connect() as con:
        rows=con.execute("""SELECT c.*, COUNT(p.id) project_count FROM companies c
                          LEFT JOIN projects p ON p.company_id=c.id
                          GROUP BY c.id ORDER BY c.created_at DESC""").fetchall()
        return [dict(r) for r in rows]

@app.post("/companies")
def add_company(item: CompanyIn):
    ident=str(uuid.uuid4())
    with connect() as con:
        con.execute("INSERT INTO companies VALUES(?,?,?,?,?)",
                    (ident,item.name.strip(),item.ticker.strip(),item.market.strip(),now()))
    return {"id":ident, **item.model_dump()}

@app.get("/projects")
def projects():
    with connect() as con:
        rows=con.execute("""SELECT p.*, c.name company_name, c.ticker FROM projects p
                          JOIN companies c ON c.id=p.company_id ORDER BY p.created_at DESC""").fetchall()
        return [dict(r) for r in rows]

@app.post("/projects")
def add_project(item: ProjectIn):
    ident=str(uuid.uuid4())
    with connect() as con:
        exists=con.execute("SELECT id FROM companies WHERE id=?",(item.company_id,)).fetchone()
        if not exists: raise HTTPException(404,"Компания не найдена")
        con.execute("INSERT INTO projects VALUES(?,?,?,?,?)",
                    (ident,item.company_id,item.name.strip(),"Черновик",now()))
    return {"id":ident,"company_id":item.company_id,"name":item.name,"status":"Черновик"}

@app.get("/projects/{project_id}/documents")
def documents(project_id: str):
    with connect() as con:
        rows=con.execute("SELECT id,project_id,filename,size_bytes,created_at FROM documents WHERE project_id=? ORDER BY created_at DESC",(project_id,)).fetchall()
        return [dict(r) for r in rows]

@app.post("/projects/{project_id}/documents")
async def upload_document(project_id: str, file: UploadFile = File(...)):
    allowed={".pdf",".xlsx",".xls",".docx",".pptx",".csv"}
    suffix=Path(file.filename or "").suffix.lower()
    if suffix not in allowed: raise HTTPException(400,"Поддерживаются PDF, Excel, Word, PowerPoint и CSV")
    with connect() as con:
        if not con.execute("SELECT id FROM projects WHERE id=?",(project_id,)).fetchone():
            raise HTTPException(404,"Проект не найден")
    ident=str(uuid.uuid4())
    safe_name=f"{ident}{suffix}"
    target=DOCS/safe_name
    size=0
    with target.open("wb") as out:
        while chunk:=await file.read(1024*1024):
            size+=len(chunk)
            if size>100*1024*1024:
                target.unlink(missing_ok=True)
                raise HTTPException(413,"Файл больше 100 МБ")
            out.write(chunk)
    with connect() as con:
        con.execute("INSERT INTO documents VALUES(?,?,?,?,?,?)",
                    (ident,project_id,Path(file.filename).name,str(target),size,now()))
    return {"id":ident,"filename":Path(file.filename).name,"size_bytes":size,"storage":"local"}


# --- Local document extraction (deterministic; no cloud/LLM calls) ---
def extract_pdf_pages(path: Path):
    try:
        from pypdf import PdfReader
    except Exception as e:
        raise HTTPException(500, "PDF-модуль не установлен: " + str(e))
    reader = PdfReader(str(path))
    return [(i + 1, (page.extract_text() or "")) for i, page in enumerate(reader.pages)]

def extract_office_text(path: Path):
    ext = path.suffix.lower()
    if ext == ".pptx":
        from pptx import Presentation
        prs = Presentation(str(path))
        return [(i + 1, "\n".join(sh.text for sh in slide.shapes if getattr(sh, "has_text_frame", False)))
                for i, slide in enumerate(prs.slides)]
    if ext in (".xlsx", ".xls"):
        if ext == ".xls":
            return []
        from openpyxl import load_workbook
        wb = load_workbook(path, data_only=True, read_only=True)
        out = []
        for ws in wb.worksheets:
            lines = []
            for row in ws.iter_rows(values_only=True):
                vals = [str(v) for v in row if v is not None]
                if vals: lines.append(" | ".join(vals))
            out.append((ws.title, "\n".join(lines)))
        return out
    if ext == ".csv":
        return [(1, path.read_text(encoding="utf-8-sig", errors="replace"))]
    return []

METRICS = [
    ("Чистая прибыль", r"(?:чистая прибыль|прибыль за период)", "млрд руб."),
    ("ROE", r"(?:ROE|рентабельност[ьи] капитала)", "%"),
    ("NIM", r"(?:NIM|чистая процентная маржа)", "%"),
    ("CIR", r"(?:CIR|операционная эффективность)", "%"),
    ("Операционные доходы до резервов", r"операционные доходы до формирования резервов", "млрд руб."),
    ("Чистые процентные доходы до резервов", r"чистые процентные доходы до резервов", "млрд руб."),
]
def extract_metrics(pages, filename):
    rows=[]
    all_text="\n".join(t for _,t in pages)
    # Explicitly identify the reporting perimeter; never silently map group data to listed bank.
    perimeter = "Не определён"
    if re.search(r"ООО\\s*[«\"]?МТС\\s*Финтех", all_text, re.I):
        perimeter = "ООО «МТС Финтех» / группа"
    elif re.search(r"ПАО\\s*[«\"]?МТС\\s*[-–]?Банк", all_text, re.I):
        perimeter = "ПАО «МТС-Банк»"
    for page_no, text in pages:
        for metric, pattern, unit in METRICS:
            for m in re.finditer(pattern + r".{0,100}?(-?\d[\d\s]*(?:[,.]\d+)?)", text, re.I | re.S):
                raw = re.sub(r"\s+", " ", m.group(1)).strip()
                # Keep the exact printed number as text; do not infer units/periods.
                evidence = re.sub(r"\s+", " ", text[max(0,m.start()-45):m.end()+25]).strip()[:240]
                rows.append({"metric":metric,"value":raw,"period":"","unit":unit,
                             "page_number":page_no,"evidence":evidence,
                             "confidence":"review","perimeter":perimeter})
                break
    return perimeter, rows

@app.post("/documents/{document_id}/analyze")
def analyze_document(document_id: str):
    with connect() as con:
        doc = con.execute("SELECT * FROM documents WHERE id=?", (document_id,)).fetchone()
        if not doc: raise HTTPException(404, "Документ не найден")
        path = Path(doc["stored_path"])
        ext = path.suffix.lower()
        try:
            if ext == ".pdf":
                pages = extract_pdf_pages(path)
            else:
                pages = extract_office_text(path)
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(422, "Не удалось прочитать документ: " + str(e))
        perimeter, extracted = extract_metrics(pages, doc["filename"])
        con.execute("DELETE FROM extracted_values WHERE document_id=?", (document_id,))
        for item in extracted:
            con.execute("""INSERT INTO extracted_values
                (id,document_id,metric,value,period,unit,page_number,evidence,confidence,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (str(uuid.uuid4()),document_id,item["metric"],item["value"],item["period"],
                 item["unit"],item["page_number"],item["evidence"],item["confidence"],now()))
    text_chars = sum(len(t) for _,t in pages)
    return {"document_id":document_id,"filename":doc["filename"],"pages_read":len(pages),
            "text_characters":text_chars,"perimeter":perimeter,"items_found":len(extracted),
            "values":extracted,"note":"Черновое извлечение. Все значения требуют ручного подтверждения; изображённые таблицы и графики могут не распознаваться."}

@app.get("/documents/{document_id}/extracted")
def get_extracted(document_id: str):
    with connect() as con:
        rows=con.execute("SELECT * FROM extracted_values WHERE document_id=? ORDER BY page_number,id",(document_id,)).fetchall()
        return [dict(r) for r in rows]
