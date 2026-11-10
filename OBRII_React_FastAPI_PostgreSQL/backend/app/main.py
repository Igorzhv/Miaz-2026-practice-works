"""OBRII: synthetic-only training analytics. No live operational feeds."""
import os, random, json, asyncio
from pathlib import Path
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from datetime import datetime, timedelta, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Integer, String, DateTime, Float, Text, func, select, text, URL
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker

ROOT = Path(__file__).resolve().parents[2]
LEGACY = ROOT / "frontend" / "legacy"
DIST = ROOT / "frontend" / "dist"
from dotenv import load_dotenv
load_dotenv(ROOT / '.env')
# PostgreSQL is the default database. SQLite is available only for automated offline tests.
if os.getenv('OBRII_TEST_SQLITE') == '1':
    DATA_DIR = ROOT / 'data'
    DATA_DIR.mkdir(exist_ok=True)
    DATABASE_URL = f"sqlite:///{(DATA_DIR / 'obrii_test.sqlite3').as_posix()}"
    engine = create_engine(DATABASE_URL, connect_args={'check_same_thread': False})
else:
    DATABASE_URL = URL.create(
        drivername='postgresql+psycopg',
        username=os.getenv('PG_USER', 'postgres'),
        password=os.getenv('PG_PASSWORD', ''),
        host=os.getenv('PG_HOST', '127.0.0.1'),
        port=int(os.getenv('PG_PORT', '5432')),
        database=os.getenv('PG_DATABASE', 'obrii'),
    )
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(engine)
class Base(DeclarativeBase): pass
class Event(Base):
    __tablename__ = 'events'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(180))
    category: Mapped[str] = mapped_column(String(80))
    region: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(40))
    source: Mapped[str] = mapped_column(String(100), default='Синтетичне джерело')
    description: Mapped[str] = mapped_column(Text, default='')
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    symbol: Mapped[str] = mapped_column(String(50), default='SFGPUCI----K---')
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
class Audit(Base):
    __tablename__='audit_log'
    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String(30))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    before: Mapped[str] = mapped_column(Text, default='')
    after: Mapped[str] = mapped_column(Text, default='')

REGIONS = [
    ('Вінницька',49.23,28.47),('Київська',50.45,30.52),('Львівська',49.84,24.03),
    ('Одеська',46.48,30.73),('Полтавська',49.59,34.55),('Черкаська',49.44,32.06),
    ('Житомирська',50.25,28.66),('Хмельницька',49.42,26.99),('Тернопільська',49.55,25.59),
    ('Чернівецька',48.29,25.94),('Івано-Франківська',48.92,24.71),('Рівненська',50.62,26.25),
    ('Волинська',50.75,25.33),('Закарпатська',48.62,22.30),('Кіровоградська',48.51,32.26),
    ('Дніпропетровська',48.46,35.05),('Миколаївська',46.97,32.00),('Сумська',50.91,34.80),
    ('Чернігівська',51.50,31.29),('Харківська',49.99,36.23)
]
CATEGORIES = ['Інформаційне повідомлення','Аналітичний матеріал','Геопросторові дані','Моніторинг джерел','Звіт про обмін']
STATUSES = ['Підтверджено','На перевірці','Архів']
SYMBOLS = ['SFGPUCI----K---','SFGPUCA----K---','SFGPUCR----K---','SFGPUCF----K---']

def as_dict(e):
    return {k:getattr(e,k).isoformat() if isinstance(getattr(e,k),datetime) else getattr(e,k) for k in ['id','title','category','region','status','source','description','latitude','longitude','symbol','occurred_at','updated_at']}

def seed(db, n=600):
    rng=random.Random(20261109)
    now=datetime.now(timezone.utc)
    for i in range(n):
        region,lat,lon=rng.choice(REGIONS)
        category=rng.choice(CATEGORIES)
        db.add(Event(title=f'{category} № {i+1:04d}', category=category,region=region,status=rng.choices(STATUSES,[.68,.22,.10])[0],
            source=f'Навчальне джерело {rng.randint(1,12):02d}',description='Синтетичний запис для перевірки процесів інформаційно-аналітичного забезпечення. Не описує реальну військову обстановку.',
            latitude=round(lat+rng.uniform(-.12,.12),5),longitude=round(lon+rng.uniform(-.12,.12),5),
            symbol=rng.choice(SYMBOLS),occurred_at=now-timedelta(days=rng.randrange(30),hours=rng.randrange(24))))
    db.commit()

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(func.count(Event.id)))==0: seed(db)
    yield

app=FastAPI(title='ОБРІЙ API',description='Навчальна система — лише синтетичні дані',lifespan=lifespan)
app.mount('/assets', StaticFiles(directory=LEGACY / 'assets'), name='assets')
app.mount('/legacy-assets', StaticFiles(directory=LEGACY / 'assets'), name='legacy-assets')
@app.get('/legacy', include_in_schema=False)
def legacy_dashboard():
    return FileResponse(LEGACY / 'index.html')
@app.get('/', include_in_schema=False)
def homepage():
    if (DIST / 'index.html').exists():
        return FileResponse(DIST / 'index.html')
    return RedirectResponse('/legacy')
if (DIST / 'assets').exists():
    app.mount('/react-assets', StaticFiles(directory=DIST / 'assets'), name='react-assets')
def get_db():
    with SessionLocal() as db: yield db
class EventIn(BaseModel):
    title: str = Field(min_length=2,max_length=180)
    category: str
    region: str
    status: str
    source: str = 'Синтетичне джерело'
    description: str = ''
    latitude: float = Field(ge=44,le=53)
    longitude: float = Field(ge=21,le=41)
    symbol: str = 'SFGPUCI----K---'
    occurred_at: datetime
class EventPatch(BaseModel):
    title: str | None = None
    category: str | None = None
    region: str | None = None
    status: str | None = None
    source: str | None = None
    description: str | None = None
    latitude: float | None = Field(default=None,ge=44,le=53)
    longitude: float | None = Field(default=None,ge=21,le=41)
    symbol: str | None = None
    occurred_at: datetime | None = None
class Hub:
    def __init__(self): self.clients=set()
    async def broadcast(self):
        for ws in list(self.clients):
            try: await ws.send_json({'type':'changed','at':datetime.now(timezone.utc).isoformat()})
            except Exception: self.clients.discard(ws)
hub=Hub()
@app.websocket('/ws')
async def ws_endpoint(ws:WebSocket):
    await ws.accept();hub.clients.add(ws)
    try:
        while True: await ws.receive_text()
    except WebSocketDisconnect: hub.clients.discard(ws)
@app.get('/health')
def health(): return {'ok':True,'data':'SYNTHETIC','database':'PostgreSQL' if os.getenv('OBRII_TEST_SQLITE') != '1' else 'SQLite test'}
@app.get('/events')
def events(region:str|None=None,category:str|None=None,status:str|None=None,limit:int=1000,db:Session=Depends(get_db)):
    q=select(Event).order_by(Event.occurred_at.desc())
    if region: q=q.where(Event.region==region)
    if category: q=q.where(Event.category==category)
    if status: q=q.where(Event.status==status)
    return [as_dict(e) for e in db.scalars(q.limit(min(max(limit,1),2000))).all()]
@app.get('/stats')
def stats(db:Session=Depends(get_db)):
    ev=db.scalars(select(Event)).all()
    statuses={s:sum(e.status==s for e in ev) for s in STATUSES}
    categories={c:sum(e.category==c for e in ev) for c in CATEGORIES}
    regions={r[0]:sum(e.region==r[0] for e in ev) for r in REGIONS}
    # PostgreSQL may return timezone-aware timestamps, while older demo rows
    # (or SQLite test rows) may be timezone-naive. Normalize both to UTC.
    def utc_datetime(value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    now = datetime.now(timezone.utc)
    event_times = [utc_datetime(e.occurred_at) for e in ev]
    days = []
    for i in reversed(range(14)):
        day_end = now - timedelta(days=i)
        day_start = day_end - timedelta(days=1)
        days.append({
            'date': day_end.strftime('%d.%m'),
            'count': sum(day_start < occurred <= day_end for occurred in event_times),
        })
    return {'total':len(ev),'statuses':statuses,'categories':categories,'regions':regions,'days':days,'verified_pct':round(100*statuses['Підтверджено']/len(ev),1) if ev else 0}
@app.post('/events',status_code=201)
async def create(payload:EventIn,db:Session=Depends(get_db)):
    e=Event(**payload.model_dump());db.add(e);db.flush();db.add(Audit(event_id=e.id,action='create',after=json.dumps(as_dict(e),ensure_ascii=False)));db.commit();db.refresh(e)
    await hub.broadcast();return as_dict(e)
@app.patch('/events/{event_id}')
async def patch(event_id:int,payload:EventPatch,db:Session=Depends(get_db)):
    e=db.get(Event,event_id)
    if not e: raise HTTPException(404,'Запис не знайдено')
    before=json.dumps(as_dict(e),ensure_ascii=False)
    for key,val in payload.model_dump(exclude_unset=True).items():
        if val is not None: setattr(e,key,val)
    e.updated_at=datetime.now(timezone.utc)
    db.add(Audit(event_id=e.id,action='update',before=before,after=json.dumps(as_dict(e),ensure_ascii=False)));db.commit();db.refresh(e)
    await hub.broadcast();return as_dict(e)
@app.delete('/events/{event_id}')
async def delete(event_id:int,db:Session=Depends(get_db)):
    e=db.get(Event,event_id)
    if not e: raise HTTPException(404,'Запис не знайдено')
    db.add(Audit(event_id=e.id,action='delete',before=json.dumps(as_dict(e),ensure_ascii=False)));db.delete(e);db.commit()
    await hub.broadcast();return {'deleted':event_id}
@app.get('/audit')
def audit(limit:int=100,db:Session=Depends(get_db)):
    rows=db.scalars(select(Audit).order_by(Audit.at.desc()).limit(min(limit,500))).all()
    return [{'id':r.id,'event_id':r.event_id,'action':r.action,'at':r.at.isoformat()} for r in rows]
@app.post('/reset-demo')
async def reset_demo(db:Session=Depends(get_db)):
    db.query(Audit).delete();db.query(Event).delete();db.commit();seed(db)
    await hub.broadcast();return {'ok':True,'count':600}

# Additional training modules. All coordinates and observations are fabricated.
class Incident(Base):
    __tablename__ = 'training_incidents'
    id: Mapped[int] = mapped_column(primary_key=True)
    category: Mapped[str] = mapped_column(String(60))
    region: Mapped[str] = mapped_column(String(80))
    title: Mapped[str] = mapped_column(String(180))
    severity: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(40))
    source: Mapped[str] = mapped_column(String(120), default='Навчальний набір')
    description: Mapped[str] = mapped_column(Text, default='')
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

class Document(Base):
    __tablename__ = 'training_documents'
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(180))
    kind: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(50))
    region: Mapped[str] = mapped_column(String(80))
    pages: Mapped[int] = mapped_column(Integer, default=1)
    size_kb: Mapped[int] = mapped_column(Integer, default=1)
    owner: Mapped[str] = mapped_column(String(100), default='Навчальна група')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

INCIDENT_KINDS = ['Артилерійський удар', 'Застосування КАБ', 'Удар БпЛА', 'Ракетний удар', 'Інша подія']
DOCUMENT_KINDS = ['Аналітична довідка', 'Звіт', 'Вхідний документ', 'Вихідний документ', 'Інформаційне повідомлення']
DOC_STATUSES = ['Опрацьовано', 'На опрацюванні', 'Потребує уточнення']

def demo_record(row):
    return {c.name: (getattr(row,c.name).isoformat() if isinstance(getattr(row,c.name),datetime) else getattr(row,c.name)) for c in row.__table__.columns}

def seed_extra(db):
    rng = random.Random(20261110)
    now = datetime.now(timezone.utc)
    if not db.scalar(select(func.count(Incident.id))):
        for i in range(280):
            region,lat,lon = rng.choice(REGIONS)
            kind = rng.choices(INCIDENT_KINDS,[30,24,22,10,14])[0]
            db.add(Incident(category=kind, region=region, title=f'{kind} — навчальний випадок №{i+1:03d}',
                severity=rng.choice(['Низька','Середня','Висока']), status=rng.choice(['Підтверджено','На перевірці']),
                source='СИНТЕТИЧНИЙ НАБІР — НЕ DEEPSTATE',
                description='Вигадана подія. Координати згенеровано випадково; вони не відповідають реальним ударам.',
                latitude=round(lat+rng.uniform(-.18,.18),5),longitude=round(lon+rng.uniform(-.18,.18),5),
                occurred_at=now-timedelta(days=rng.randrange(90),hours=rng.randrange(24))))
    if not db.scalar(select(func.count(Document.id))):
        for i in range(340):
            kind = rng.choice(DOCUMENT_KINDS)
            db.add(Document(title=f'{kind} №{i+1:04d}',kind=kind,status=rng.choices(DOC_STATUSES,[.65,.25,.10])[0],
                region=rng.choice(REGIONS)[0],pages=rng.randint(1,48),size_kb=rng.randint(40,4200),
                owner=f'Навчальна група {rng.randint(1,9)}',created_at=now-timedelta(days=rng.randrange(150))))
    db.commit()

# Additional tables are created without touching existing events and audit history.
_original_lifespan = app.router.lifespan_context
@asynccontextmanager
async def extended_lifespan(app):
    async with _original_lifespan(app):
        Base.metadata.create_all(engine)
        with SessionLocal() as db:
            seed_extra(db)
        yield
app.router.lifespan_context = extended_lifespan

class IncidentInput(BaseModel):
    category: str
    region: str
    title: str = Field(min_length=2)
    severity: str = 'Середня'
    status: str = 'На перевірці'
    source: str = 'Навчальний набір'
    description: str = ''
    latitude: float = Field(ge=44,le=53)
    longitude: float = Field(ge=21,le=41)
    occurred_at: datetime

class DocumentInput(BaseModel):
    title: str = Field(min_length=2)
    kind: str
    status: str
    region: str
    pages: int = Field(ge=1,le=10000)
    size_kb: int = Field(ge=0)
    owner: str = 'Навчальна група'
    created_at: datetime

@app.get('/incidents')
def list_incidents(db:Session=Depends(get_db)):
    return [demo_record(e) for e in db.scalars(select(Incident).order_by(Incident.occurred_at.desc()).limit(2000))]

@app.post('/incidents',status_code=201)
async def create_incident(payload:IncidentInput,db:Session=Depends(get_db)):
    e=Incident(**payload.model_dump());db.add(e);db.commit();db.refresh(e);await hub.broadcast();return demo_record(e)

@app.patch('/incidents/{item_id}')
async def update_incident(item_id:int,payload:IncidentInput,db:Session=Depends(get_db)):
    e=db.get(Incident,item_id)
    if not e:raise HTTPException(404,'Подію не знайдено')
    for k,v in payload.model_dump().items():setattr(e,k,v)
    db.commit();db.refresh(e);await hub.broadcast();return demo_record(e)

@app.delete('/incidents/{item_id}')
async def delete_incident(item_id:int,db:Session=Depends(get_db)):
    e=db.get(Incident,item_id)
    if not e:raise HTTPException(404,'Подію не знайдено')
    db.delete(e);db.commit();await hub.broadcast();return {'deleted':item_id}

@app.get('/documents')
def list_documents(db:Session=Depends(get_db)):
    return [demo_record(e) for e in db.scalars(select(Document).order_by(Document.created_at.desc()).limit(3000))]

@app.post('/documents',status_code=201)
async def create_document(payload:DocumentInput,db:Session=Depends(get_db)):
    e=Document(**payload.model_dump());db.add(e);db.commit();db.refresh(e);await hub.broadcast();return demo_record(e)

@app.patch('/documents/{item_id}')
async def update_document(item_id:int,payload:DocumentInput,db:Session=Depends(get_db)):
    e=db.get(Document,item_id)
    if not e:raise HTTPException(404,'Документ не знайдено')
    for k,v in payload.model_dump().items():setattr(e,k,v)
    db.commit();db.refresh(e);await hub.broadcast();return demo_record(e)

@app.delete('/documents/{item_id}')
async def delete_document(item_id:int,db:Session=Depends(get_db)):
    e=db.get(Document,item_id)
    if not e:raise HTTPException(404,'Документ не знайдено')
    db.delete(e);db.commit();await hub.broadcast();return {'deleted':item_id}

@app.get('/expanded-stats')
def expanded_stats(db:Session=Depends(get_db)):
    inc=db.scalars(select(Incident)).all()
    docs=db.scalars(select(Document)).all()
    kinds={k:sum(e.category==k for e in inc) for k in INCIDENT_KINDS}
    doc_kinds={k:sum(e.kind==k for e in docs) for k in DOCUMENT_KINDS}
    statuses={k:sum(e.status==k for e in docs) for k in DOC_STATUSES}
    def utc(value):return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
    now=datetime.now(timezone.utc)
    trend=[{'date':(now-timedelta(days=i)).strftime('%d.%m'),**{k:sum(e.category==k and now-timedelta(days=i+1)<utc(e.occurred_at)<=now-timedelta(days=i) for e in inc) for k in INCIDENT_KINDS}} for i in reversed(range(30))]
    return {'incidents_total':len(inc),'incident_kinds':kinds,'incident_trend':trend,
        'documents_total':len(docs),'document_kinds':doc_kinds,'document_statuses':statuses,
        'pages_total':sum(d.pages for d in docs),'size_mb':round(sum(d.size_kb for d in docs)/1024,1)}
