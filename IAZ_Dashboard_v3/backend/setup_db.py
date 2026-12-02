"""Підготовка окремої навчальної бази PostgreSQL без видалення даних."""
import os
from pathlib import Path
import psycopg
from psycopg import sql
from backend.main import pg_settings


def setup():
    cfg = pg_settings()
    name = cfg['dbname']
    if name != 'messages_exam':
        raise RuntimeError('Автоматичне створення дозволене лише для messages_exam.')
    with psycopg.connect(**{**cfg, 'dbname':'postgres'}, autocommit=True) as conn:
        if not conn.execute('SELECT 1 FROM pg_database WHERE datname=%s',(name,)).fetchone():
            conn.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name)))
    with psycopg.connect(**cfg) as conn:
        existing = conn.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'").fetchall()
        names = {x[0] for x in existing}
        if not names:
            # Виконуємо SQL по командах у транзакції psycopg.
            script = (Path(__file__).resolve().parent.parent / 'database' / 'database.sql').read_text(encoding='utf-8')
            script = '\n'.join(line for line in script.splitlines() if not line.startswith('--'))
            for statement in script.split(';'):
                if statement.strip() and statement.strip().upper() not in ('BEGIN','COMMIT'):
                    conn.execute(statement)
            print('Створено 2 таблиці та 29 навчальних записів.')
        elif names == {'message_channels','messages'}:
            conn.execute('SELECT id,name FROM message_channels LIMIT 1')
            conn.execute('SELECT id,subject,delay_min,arrived_at,channel_id FROM messages LIMIT 1')
            print('Навчальна база вже існує. Записи збережено.')
        else:
            raise RuntimeError('База messages_exam має інші таблиці. Не змінюю її автоматично.')


if __name__ == '__main__':
    setup()
