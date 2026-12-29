"""Small loopback-only Prometheus target with two repeatable link states."""

import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer

CASES = {"healthy": 1, "uplink-down": 0}
ADDRESS = ("127.0.0.1", 9710)


def metrics(case):
    return (
        "# HELP lab_link_up Synthetic link state, 1 for up and 0 for down.\n"
        "# TYPE lab_link_up gauge\n"
        'lab_link_up{link="access"} 1\n'
        f'lab_link_up{{link="uplink"}} {CASES[case]}\n'
    )


def make_handler(case):
    payload = metrics(case).encode("utf-8")

    class MetricsHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/metrics":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    return MetricsHandler


def report():
    return "\n\n".join(f"**{case}**\n\n```text\n{metrics(case)}```" for case in CASES)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, default="healthy")
    parser.add_argument("--serve", action="store_true", help="Serve until Ctrl+C")
    args = parser.parse_args()
    if not args.serve:
        print(metrics(args.case), end="")
        return
    with HTTPServer(ADDRESS, make_handler(args.case)) as server:
        print(f"Serving {args.case} at http://127.0.0.1:9710/metrics (Ctrl+C to stop)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
