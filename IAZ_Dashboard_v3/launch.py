import os
import sys
import getpass
import socket
import threading
import webbrowser
import time


def main():
    mode = 'demo' if '--demo' in sys.argv else 'postgres'
    os.environ['DASHBOARD_MODE'] = mode
    if mode == 'postgres':
        os.environ['PGDATABASE'] = 'messages_exam'
        os.environ.setdefault('PGHOST', '127.0.0.1')
        os.environ.setdefault('PGPORT', '5432')
        os.environ.setdefault('PGUSER', 'postgres')
        if '--advanced' in sys.argv:
            for key in ('PGHOST','PGPORT','PGUSER'):
                os.environ[key] = input(f'{key} [{os.environ[key]}]: ').strip() or os.environ[key]
        print(f"PostgreSQL: {os.environ['PGUSER']} @ {os.environ['PGHOST']}:{os.environ['PGPORT']} / messages_exam")
        os.environ['PGPASSWORD'] = getpass.getpass('PostgreSQL password: ')
        try:
            from backend.setup_db import setup
            setup()
        except Exception as exc:
            print('\nPostgreSQL setup failed:', exc)
            print('Check PostgreSQL service and credentials. For fallback run START_DEMO.bat.')
            return 1
    from backend.main import app
    import uvicorn
    # У разі зайнятого 8000 обираємо інший локальний порт.
    sock = socket.socket()
    try:
        sock.bind(('127.0.0.1',8000))
    except OSError:
        sock.close()
        sock = socket.socket()
        sock.bind(('127.0.0.1',0))
    sock.listen(128)
    port = sock.getsockname()[1]
    url = f'http://127.0.0.1:{port}'
    print('Open:',url,flush=True)
    def open_when_ready():
        import urllib.request
        for _ in range(60):
            try:
                with urllib.request.urlopen(url,timeout=1) as r:
                    if r.status == 200:
                        webbrowser.open(url)
                        return
            except Exception:
                time.sleep(.3)
    threading.Thread(target=open_when_ready,daemon=True).start()
    server = uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,log_level='info'))
    server.run(sockets=[sock])
    return 0

if __name__ == '__main__':
    sys.exit(main())
