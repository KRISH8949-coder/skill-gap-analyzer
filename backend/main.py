import io, os, re, time, hashlib, hmac, secrets
from datetime import datetime, timedelta, timezone
import spacy
from report import build
from spacy.matcher import PhraseMatcher
from fastapi import FastAPI, Response, UploadFile, File, Form, HTTPException, Request, Depends, Header
from pydantic import BaseModel, Field
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer, util
from sqlalchemy import create_engine, Column, Integer, Float, String, JSON, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, Session

SKILLS = [s.strip() for s in """python,java,c++,c#,golang,rust,php,kotlin,swift,javascript,typescript,sql,bash,react,angular,vue,next.js,node.js,express,
fastapi,django,flask,spring boot,html,css,tailwind,rest api,graphql,microservices,android,ios,flutter,postgresql,mysql,mongodb,redis,oracle,
aws,azure,gcp,lambda,ec2,s3,docker,kubernetes,terraform,ansible,linux,git,github actions,ci/cd,jenkins,devops,monitoring,cybersecurity,networking,
machine learning,deep learning,nlp,computer vision,generative ai,llm,langchain,spacy,scikit-learn,pandas,numpy,tensorflow,pytorch,
data analysis,data visualization,statistics,excel,power bi,tableau,spark,hadoop,etl,data structures,algorithms,system design,oop,dbms,operating systems,
unit testing,selenium,agile,scrum,jira,figma,ui design,ux research,photoshop,digital marketing,seo,content writing,social media,google analytics,
sales,crm,accounting,financial analysis,tally,gst,project management,recruitment,customer service,communication,leadership,teamwork,problem solving""".split(",")]
nlp = spacy.blank("en")
matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
for s in SKILLS:
    matcher.add(s, [nlp.make_doc(s), nlp.make_doc(s + "s")])
model = SentenceTransformer("all-MiniLM-L6-v2")

Base = declarative_base()
now = lambda: datetime.now(timezone.utc).replace(tzinfo=None)
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(254), unique=True, nullable=False)
    password = Column(String(200), nullable=False)
class Token(Base):
    __tablename__ = "tokens"
    hash = Column(String(64), primary_key=True)
    user_id = Column(ForeignKey("users.id"), nullable=False)
    expires = Column(DateTime, nullable=False)
class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True)
    user_id = Column(ForeignKey("users.id"), nullable=False, index=True)
    data = Column(JSON)
    score = Column(Float)

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///local.db"))
Base.metadata.create_all(engine)
app = FastAPI()
hits = {}

def limit(key, n, seconds):
    t = time.time()
    recent = [x for x in hits.get(key, []) if t - x < seconds]
    if len(recent) >= n:
        raise HTTPException(429, "Too many attempts. Please try again later.")
    hits[key] = recent + [t]

sha = lambda t: hashlib.sha256(t.encode()).hexdigest()
def hashpw(pw, salt):
    return salt.hex() + ":" + hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1).hex()

class Creds(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=8, max_length=128)

def issue(db, user):
    t = secrets.token_urlsafe(32)
    db.add(Token(hash=sha(t), user_id=user.id, expires=now() + timedelta(days=7)))
    db.commit()
    return {"token": t, "email": user.email}

@app.post("/api/register")
def register(c: Creds, request: Request):
    limit("reg:" + request.headers.get("x-forwarded-for", request.client.host).split(",")[0], 10, 3600)
    with Session(engine) as db:
        if db.query(User).filter_by(email=c.email.lower()).first():
            raise HTTPException(409, "Account already exists. Please log in.")
        u = User(email=c.email.lower(), password=hashpw(c.password, os.urandom(16)))
        db.add(u); db.flush()
        return issue(db, u)

@app.post("/api/login")
def login(c: Creds):
    limit("login:" + c.email.lower(), 5, 300)
    with Session(engine) as db:
        u = db.query(User).filter_by(email=c.email.lower()).first()
        if not u or not hmac.compare_digest(u.password, hashpw(c.password, bytes.fromhex(u.password.split(":")[0]))):
            raise HTTPException(401, "Wrong email or password")
        return issue(db, u)

def user_id(authorization: str = Header("")):
    with Session(engine) as db:
        t = db.get(Token, sha(authorization.removeprefix("Bearer ")))
        if not t or t.expires < now():
            raise HTTPException(401, "Please log in again")
        return t.user_id

@app.post("/api/logout")
def logout(authorization: str = Header("")):
    with Session(engine) as db:
        db.query(Token).filter_by(hash=sha(authorization.removeprefix("Bearer "))).delete(); db.commit()
    return {}

@app.delete("/api/account")
def delete_account(uid: int = Depends(user_id)):
    with Session(engine) as db:
        for M in (Report, Token):
            db.query(M).filter_by(user_id=uid).delete()
        db.query(User).filter_by(id=uid).delete(); db.commit()
    return {}

def looks_like_resume(text):
    heads = {m.lower() for m in re.findall(r"(?im)^\W*(?:\w+ ){0,2}(education|skills|experience|projects?|certifications?|summary|objective|internships?)\b[^\n]{0,25}$", text)}
    contact = re.search(r"[\w.+-]+@[\w-]+\.\w+|\+?\d[\d -]{8,}\d", text)
    return bool(contact) and len(heads) >= 2 and 60 <= len(text.split()) <= 2500

@app.post("/api/analyze")
def analyze(resume: UploadFile = File(...), job: str = Form(..., min_length=30, max_length=10000), uid: int = Depends(user_id)):
    limit(f"an:{uid}", 10, 600)
    data = resume.file.read(5_000_001)
    if len(data) > 5_000_000:
        raise HTTPException(413, "PDF must be under 5 MB")
    try:
        pages = PdfReader(io.BytesIO(data)).pages
        text = "\n".join(p.extract_text() or "" for p in pages[:5])
    except Exception:
        raise HTTPException(400, "Please upload your resume as a PDF")
    if len(pages) > 5 or not looks_like_resume(text):
        raise HTTPException(400, "Please upload your resume. This file doesn't look like one (scanned images can't be read).")
    have = {nlp.vocab.strings[m] for m, _, _ in matcher(nlp(text))}
    need = {nlp.vocab.strings[m] for m, _, _ in matcher(nlp(job))}
    chunks = lambda t: [" ".join(t.split()[i:i+150]) for i in range(0, len(t.split()), 150)]
    sim = util.cos_sim(model.encode(chunks(job)), model.encode(chunks(text)))
    semantic = max(0.0, float(sim.max(dim=1).values.mean()))
    overlap = len(have & need) / len(need) if need else semantic
    score = round(100 * (0.7 * overlap + 0.3 * semantic), 1)
    low = text.lower()
    checks = [["Email address", "@" in text], ["GitHub or LinkedIn", "github" in low or "linkedin" in low],
              ["Education section", "education" in low], ["Projects section", "project" in low],
              ["Measurable results", bool(re.search(r"\d+\s*(%|\+|users)", low))], ["Length 150-800 words", 150 <= len(text.split()) <= 800]]
    first = next((l.strip() for l in text.splitlines() if l.strip()), "")
    name = first[:60].title() if re.fullmatch(r"[^\W\d_]+(?:[ .'-]+[^\W\d_]+){0,4}\.?", first) else ""
    out = {"name": name, "file": (resume.filename or "resume.pdf")[:100], "date": now().strftime("%d %b %Y"), "score": score,
           "matched": sorted(have & need), "missing": sorted(need - have), "checks": checks}
    with Session(engine) as db:
        r = Report(user_id=uid, data=out, score=score); db.add(r); db.commit()
        return {**out, "id": r.id}

@app.get("/api/history")
def history(uid: int = Depends(user_id)):
    with Session(engine) as db:
        rows = db.query(Report).filter_by(user_id=uid).order_by(Report.id.desc()).limit(20)
        return [{**r.data, "id": r.id} for r in rows]

@app.delete("/api/history/{rid}")
def delete_report(rid: int, uid: int = Depends(user_id)):
    with Session(engine) as db:
        db.query(Report).filter_by(id=rid, user_id=uid).delete(); db.commit()
    return {}

@app.get("/api/history/{rid}/pdf")
def pdf(rid: int, uid: int = Depends(user_id)):
    with Session(engine) as db:
        r = db.query(Report).filter_by(id=rid, user_id=uid).first()
        if not r:
            raise HTTPException(404, "Report not found")
        return Response(build(r.data), media_type="application/pdf")
