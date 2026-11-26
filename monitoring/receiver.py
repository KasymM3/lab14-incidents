import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Hook(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        for alert in body["alerts"]:
            labels = dict(alert["labels"])
            name = labels.pop("alertname")
            status = alert["status"].upper()
            summary = alert["annotations"].get("summary")
            print(f"{self.path} [{status}] {name} {labels} :: {summary}", flush=True)
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


HTTPServer(("0.0.0.0", 8080), Hook).serve_forever()
