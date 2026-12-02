from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
import os
import sqlite3

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE = Path(__file__).resolve().parent.parent
MODE = os.getenv('DASHBOARD_MODE', 'postgres').lower()
DEMO = MODE == 'demo'
DEMO_PATH = Path(os.getenv('DASHBOARD_DEMO_PATH', str(BASE / 'demo.sqlite3')))
START, END = date(2026, 11, 1), date(2026, 11, 7)
app = FastAPI(title='Навчальний дашборд повідомлень')
app.mount('/static', StaticFiles(directory=BASE / 'frontend'), name='static')


def pg_settings():
    return dict(dbname=os.getenv('PGDATABASE', 'messages_exam'),
                user=os.getenv('PGUSER', 'postgres'),
                password=os.getenv('PGPASSWORD', ''),
                host=os.getenv('PGHOST', '127.0.0.1'),
                port=os.getenv('PGPORT', '5432'), connect_timeout=4)


def prepare_demo():
    with sqlite3.connect(DEMO_PATH) as conn:
        conn.execute('PRAGMA foreign_keys=ON')
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='messages'").fetchone():
            conn.executescript((BASE / 'database' / 'database.sql').read_text(encoding='utf-8'))


@contextmanager
def database():
    """Відкрити локальну БД; транзакція завершується автоматично."""
    if DEMO:
        conn = sqlite3.connect(DEMO_PATH, timeout=5)
        conn.execute('PRAGMA foreign_keys=ON')
        errors = (sqlite3.Error,)
    else:
        try:
            import psycopg
        except ImportError:
            raise HTTPException(503, 'Встановіть psycopg[binary] або запустіть окремий деморежим.')
        try:
            conn = psycopg.connect(**pg_settings())
        except psycopg.Error:
            raise HTTPException(503, 'Немає підключення до PostgreSQL. Перевірте сервер, пароль і навчальну базу.')
        errors = (psycopg.Error,)
    try:
        with conn:
            yield conn
    except errors as exc:
        print('Database error:', str(exc), flush=True)
        raise HTTPException(503, 'Помилка навчальної бази. Перевірте її налаштування.')
    finally:
        conn.close()


def sql(conn, statement, params=()):
    # У PostgreSQL параметри %s; в окремому резервному SQLite — ?.
    return conn.execute(statement.replace('%s', '?') if DEMO else statement, params)


def as_date(value):
    return value.isoformat(sep=' ') if isinstance(value, datetime) else str(value)


@app.get('/')
def home():
    return FileResponse(BASE / 'frontend' / 'index.html')


@app.get('/api/status')
def status():
    with database() as conn:
        sql(conn, 'SELECT COUNT(*) FROM messages').fetchone()
    return {'mode': 'demo' if DEMO else 'postgres', 'database': 'SQLite (резерв)' if DEMO else 'PostgreSQL'}


def channel_options(conn):
    return [{'id': i, 'name': name} for i, name in sql(conn, 'SELECT id, name FROM message_channels ORDER BY id').fetchall()]


@app.get('/api/channels')
def channels():
    with database() as conn:
        rows = sql(conn, '''SELECT c.id, c.name, COUNT(m.id),
            SUM(CASE WHEN m.delay_min > 30 THEN 1 ELSE 0 END)
            FROM message_channels c LEFT JOIN messages m ON c.id=m.channel_id
            GROUP BY c.id, c.name ORDER BY c.id''').fetchall()
    return [{'id': i, 'name': n, 'total': t, 'delayed': d} for i,n,t,d in rows]


def validate_period(start, end):
    if end < start or (end-start).days > 30:
        raise HTTPException(400, 'Оберіть період від 1 до 31 дня.')


def db_datetime(value):
    return value.isoformat(sep=' ', timespec='seconds') if DEMO else value


def get_rows(conn, start, end, channel):
    validate_period(start, end)
    return sql(conn, '''SELECT m.id, m.subject, m.arrived_at, m.delay_min, c.id, c.name
        FROM messages m JOIN message_channels c ON m.channel_id=c.id
        WHERE m.arrived_at >= %s AND m.arrived_at < %s
          AND (%s = 0 OR c.id = %s)
        ORDER BY m.arrived_at, m.id''',
        (db_datetime(datetime.combine(start, datetime.min.time())),
         db_datetime(datetime.combine(end+timedelta(days=1), datetime.min.time())), channel, channel)).fetchall()


@app.get('/api/dashboard')
def dashboard(start: date = START, end: date = END, channel: int = Query(0, ge=0)):
    with database() as conn:
        rows = get_rows(conn, start, end, channel)
        options = channel_options(conn)
    days = {(start+timedelta(days=i)).isoformat(): 0 for i in range((end-start).days+1)}
    totals = {}
    delayed = 0
    for _, _, arrived, delay, cid, name in rows:
        days[as_date(arrived)[:10]] += 1
        item = totals.setdefault(cid, {'id':cid, 'name':name, 'total':0, 'delayed':0})
        item['total'] += 1
        if delay > 30:
            item['delayed'] += 1
            delayed += 1
    return {'total':len(rows), 'delayed':delayed, 'channel_count':len(totals),
            'avg_delay':round(sum(r[3] for r in rows)/len(rows),1) if rows else 0, 'days':[{'day':k,'total':v} for k,v in days.items()],
            'by_channel':[totals[k] for k in sorted(totals)], 'channels':options}


@app.get('/api/messages')
def messages(start: date = START, end: date = END, channel: int = Query(0, ge=0)):
    with database() as conn:
        rows = get_rows(conn, start, end, channel)
    return [{'id':i,'subject':s,'arrived_at':as_date(a).replace(' ','T'), 'delay_min':d,
             'channel_id':c,'channel_name':n} for i,s,a,d,c,n in rows]


class Message(BaseModel):
    subject: str = Field(min_length=1, max_length=200)
    delay_min: int = Field(ge=0, le=10080)
    arrived_at: datetime
    channel_id: int = Field(gt=0)


def message_values(conn, data):
    if not data.subject.strip():
        raise HTTPException(400, 'Вкажіть тему повідомлення.')
    if data.arrived_at.tzinfo is not None:
        raise HTTPException(400, 'Вкажіть локальний час без часового поясу.')
    if not sql(conn,'SELECT id FROM message_channels WHERE id=%s',(data.channel_id,)).fetchone():
        raise HTTPException(400, 'Такого каналу немає.')
    return (data.subject.strip(), data.delay_min, db_datetime(data.arrived_at.replace(microsecond=0)), data.channel_id)


@app.post('/api/messages', status_code=201)
def add_message(data: Message):
    with database() as conn:
        # Блокуємо запис на час призначення наступного id.
        sql(conn, 'BEGIN IMMEDIATE' if DEMO else 'LOCK TABLE messages IN SHARE ROW EXCLUSIVE MODE')
        values = message_values(conn, data)
        mid = sql(conn, 'SELECT COALESCE(MAX(id),0)+1 FROM messages').fetchone()[0]
        sql(conn,'INSERT INTO messages (id,subject,delay_min,arrived_at,channel_id) VALUES (%s,%s,%s,%s,%s)',(mid,*values))
    return {'id':mid}


@app.put('/api/messages/{mid}')
def edit_message(mid: int, data: Message):
    with database() as conn:
        values = message_values(conn,data)
        cur = sql(conn,'UPDATE messages SET subject=%s,delay_min=%s,arrived_at=%s,channel_id=%s WHERE id=%s',(*values,mid))
        if not cur.rowcount:
            raise HTTPException(404,'Повідомлення не знайдено.')
    return {'id':mid}


@app.delete('/api/messages/{mid}')
def delete_message(mid: int):
    with database() as conn:
        if not sql(conn,'DELETE FROM messages WHERE id=%s',(mid,)).rowcount:
            raise HTTPException(404,'Повідомлення не знайдено.')
    return {'deleted':mid}


if DEMO:
    prepare_demo()
