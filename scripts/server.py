import http.server
import json
import os
import socketserver
import subprocess
import sys

PORT = 8080

class Handler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/api/generate':
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            data = json.loads(body.decode('utf-8'))
            prompt = data.get('prompt', '5 New GitHub Repositories Every AI Developer Should Know')

            # Run pipeline
            try:
                subprocess.run([sys.executable, "scripts/pipeline.py", prompt], check=True)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success", "message": "Video production pipeline completed successfully!"}).encode('utf-8'))
            except Exception as e:  # noqa: BLE001
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        if self.path == '/' or self.path == '/index.html':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            html = """<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <title>Faceless Studio AI - Control Center</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 40px; }
        .container { max-width: 800px; margin: 0 auto; background: #1e293b; padding: 30px; border-radius: 12px; box-shadow: 0 10px 25px rgba(0,0,0,0.3); border: 1px solid #334155; }
        h1 { color: #38bdf8; margin-top: 0; }
        textarea { width: 100%; height: 100px; background: #0f172a; color: #fff; border: 1px solid #475569; border-radius: 8px; padding: 12px; font-size: 16px; margin-bottom: 20px; resize: none; }
        button { background: #38bdf8; color: #0f172a; border: none; padding: 12px 24px; font-size: 16px; font-weight: bold; border-radius: 8px; cursor: pointer; transition: background 0.2s; }
        button:hover { background: #7dd3fc; }
        #status { margin-top: 20px; padding: 15px; border-radius: 8px; background: #0f172a; display: none; border: 1px solid #334155; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Faceless Studio AI</h1>
        <p>Automatisierte lokale Videoproduktion für YouTube Shorts, Reels & TikTok.</p>
        <label for="prompt">Video-Thema / Prompt:</label><br><br>
        <textarea id="prompt">5 New GitHub Repositories Every AI Developer Should Know</textarea><br>
        <button onclick="generateVideo()">Video generieren</button>
        <div id="status"></div>
    </div>
    <script>
        async function generateVideo() {
            const prompt = document.getElementById('prompt').value;
            const statusDiv = document.getElementById('status');
            statusDiv.style.display = 'block';
            statusDiv.innerHTML = 'Generiere Pipeline-Assets (Research, TTS, Manifest)... Bitte warten.';

            try {
                const res = await fetch('/api/generate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ prompt })
                });
                const data = await res.json();
                if (data.status === 'success') {
                    statusDiv.innerHTML = '✅ Erfolgreich! ' + data.message + '<br>Ausgabedateien bereit in <code>output/</code>.';
                } else {
                    statusDiv.innerHTML = '❌ Fehler: ' + data.message;
                }
            } catch (err) {
                statusDiv.innerHTML = '❌ Netzwerkfehler: ' + err;
            }
        }
    </script>
</body>
</html>
"""
            self.wfile.write(html.encode('utf-8'))
        else:
            super().do_GET()

if __name__ == '__main__':
    os.makedirs("output", exist_ok=True)
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"Faceless Studio AI Server running at http://localhost:{PORT}")
        httpd.serve_forever()
