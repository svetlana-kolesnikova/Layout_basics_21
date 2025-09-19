from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, unquote
import os, mimetypes, html

# корневая директория — папка, где лежит этот скрипт
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_FILE = os.path.join(BASE_DIR, "contacts.html")

# Поддерживаемые расширения будут определять mime-type автоматически через mimetypes
mimetypes.init()

class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # чистый путь без параметров
        req_path = unquote(self.path.split("?", 1)[0])

        if req_path == "/" or req_path == "" or req_path == "/index.html":
            # отдаём главную страницу
            return self.serve_file(HTML_FILE, "text/html; charset=utf-8")

        # локальный путь (отсекаем ведущий '/')
        local_path = os.path.normpath(os.path.join(BASE_DIR, req_path.lstrip("/")))

        # защита от directory traversal: путь должен начинаться с BASE_DIR
        if not local_path.startswith(BASE_DIR):
            self.send_error(403, "Forbidden")
            return

        # если это папка, попробуем отдать index.html внутри неё
        if os.path.isdir(local_path):
            local_path = os.path.join(local_path, "index.html")

        if os.path.exists(local_path) and os.path.isfile(local_path):
            # угадать mime type
            mime_type, _ = mimetypes.guess_type(local_path)
            if mime_type is None:
                mime_type = "application/octet-stream"
            # для текстовых файлов добавим charset
            if mime_type.startswith("text/") and "charset" not in mime_type:
                mime_type += "; charset=utf-8"
            return self.serve_file(local_path, mime_type)
        else:
            self.send_error(404, "File not found")

    def do_POST(self):
        # читаем Content-Length и тело
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")
        form = parse_qs(body)

        # печатаем в консоль (значения — списки)
        print("=== Данные из формы ===")
        for k, v in form.items():
            print(f"{k}: {v}")
        print("=======================")

        # берём имя для персонализации ответа (безопасно экранируем)
        name = form.get("name", [""])[0]
        name_safe = html.escape(name)

        # простой html-ответ "Спасибо"
        response_html = f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Спасибо</title>
</head>
<body style="font-family:Arial, sans-serif; max-width:700px; margin:40px auto;">
  <h1>Спасибо{', ' + name_safe if name_safe else ''}!</h1>
  <p>Ваше сообщение получено. Мы свяжемся с вами по указанному адресу.</p>
  <p><a href="/">Вернуться на страницу контактов</a></p>
</body>
</html>"""

        resp_bytes = response_html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(resp_bytes)))
        self.end_headers()
        self.wfile.write(resp_bytes)

    def serve_file(self, path, content_type):
        try:
            # открываем в бинарном режиме — это безопасно для картинок/шрифтов/т.д.
            with open(path, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except FileNotFoundError:
            self.send_error(404, "File not found")
        except Exception as e:
            # отлавливаем неожиданные ошибки
            print("Error serving file:", path, e)
            self.send_error(500, "Internal server error")

if __name__ == "__main__":
    HOST = "127.0.0.1"   # для доступа только с локальной машины
    PORT = 8000
    addr = (HOST, PORT)
    httpd = ThreadingHTTPServer(addr, SimpleHandler)
    print(f"Server running at http://{HOST}:{PORT}/")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down")
        httpd.server_close()
