
import socket
import threading
import os
import datetime

#server configuration and preparation for any relevant files
HOST, PORT = "127.0.0.1", 8080
ROOT = os.path.join(os.path.dirname(__file__), "www")
LOG_FILE = os.path.join(os.path.dirname(__file__), "server.log")

#list of mime types
MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".txt": "text/plain; charset=utf-8",
    ".pdf": "application/pdf",
    ".woff2": "font/woff2",
}

#function that builds an HTTP response with headers and body 
def http_response(code, reason, headers, body):
    lines = [f"HTTP/1.1 {code} {reason}"]
    for k,v in headers.items():
        lines.append(f"{k}: {v}")
    return ("\r\n".join(lines)+"\r\n\r\n").encode("utf-8")+body

#function that builds a 404 page when a non existing 
def build_404(path):
    body = f"<h1>404 Not Found</h1><p>File {path} not found.</p>"
    return body.encode("utf-8")

#function that logs every action that happens, showing its timestamp, request type, file requested and the response code
def log(addr, method, path, status):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {addr[0]} \"{method} {path}\" {status}\n")

#function that manages the type of content requested
def get_content_type(path):
    _, ext = os.path.splitext(path)
    return MIME_TYPES.get(ext.lower(), "application/octet-stream")



#handles the client connection with the server
def client(conn, addr):
    try:
        data = b""
        #reads data until the end of HTTP headers or up to 8192 bytes
        while b"\r\n\r\n" not in data and len(data) < 8192:
            chunk = conn.recv(1024)
            if not chunk:
                break
            data += chunk
        #no data received = connection terminated
        if not data:
            conn.close()
            return

        #decodes request
        request_text = data.decode("utf-8", errors="replace")
        request_line = request_text.splitlines()[0]
        method, path, _ = request_line.split()

        #sets the default page to index.html
        if path == "/":
            path = "/index.html"
        #builds path to requested files 
        full_path = os.path.normpath(os.path.join(ROOT, path.lstrip("/")))

        #checks if the file exists 
        if os.path.isfile(full_path):
            with open(full_path, "rb") as f:
                body = f.read()
            headers = {
                "Content-Type": get_content_type(full_path),
                "Content-Length": str(len(body))
            }
            resp = http_response(200, "OK", headers, body)
            code = 200, 
        else:
            #file not found = 404
            body = build_404(path)
            headers = {
                "Content-Type": "text/html; charset=utf-8",
                "Content-Length": str(len(body))
            }
            resp = http_response(404, "Not Found", headers, body)
            code = 404

        #send response to client
        conn.sendall(resp)

        #logs request to the file
        log(addr, method, path, code)

    except Exception as e:
        print(f"Errore con {addr}: {e}")
    finally:
        conn.close()

#main server loop
def serve():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen(5)

        #logs the start of the server 
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "
                    f"Server avviato su http://{HOST}:{PORT}\n")

        print(f"Server in ascolto su http://{HOST}:{PORT}")
        #accepts connections forever
        while True:
            conn, addr = s.accept()
            #each client is handled in a new thread
            threading.Thread(target=client, args=(conn, addr), daemon=True).start()

#entry point
if __name__=="__main__":
    #creates folders that dont exist yet
    if not os.path.isdir(ROOT): os.makedirs(ROOT)
    serve()
