from __future__ import annotations

import argparse
import errno
import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from local_plan.plan_store import PlanStore, PlanValidationError


PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_ROOT = PROJECT_ROOT / "local_plan" / "frontend"
MAX_BODY_BYTES = 1_000_000
HOST = "127.0.0.1"
SERVICE_NAME = "myblog-local-plan"


class PlanRequestHandler(BaseHTTPRequestHandler):
    store: PlanStore
    frontend_root: Path
    site_root: Path

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/health":
            self._json({"ok": True, "service": SERVICE_NAME})
        elif path == "/api/plan":
            self._handle_load()
        elif path.startswith("/api/"):
            self._json({"error": "요청한 API를 찾을 수 없습니다."}, HTTPStatus.NOT_FOUND)
        elif path == "/plan":
            self.send_response(HTTPStatus.MOVED_PERMANENTLY)
            self.send_header("Location", "/plan/")
            self.end_headers()
        elif path.startswith("/plan/"):
            self._serve_static(self.frontend_root, path[len("/plan/"):])
        else:
            self._serve_static(self.site_root, path.lstrip("/"), quarto_routes=True)

    def do_POST(self) -> None:
        if not self._origin_allowed():
            return
        if urlparse(self.path).path == "/api/projects":
            self._handle_add()
        else:
            self._json({"error": "요청한 API를 찾을 수 없습니다."}, HTTPStatus.NOT_FOUND)

    def do_PUT(self) -> None:
        if not self._origin_allowed():
            return
        prefix = "/api/projects/"
        path = urlparse(self.path).path
        if path.startswith(prefix):
            self._handle_update(unquote(path[len(prefix):]))
        else:
            self._json({"error": "요청한 API를 찾을 수 없습니다."}, HTTPStatus.NOT_FOUND)

    def do_DELETE(self) -> None:
        if not self._origin_allowed():
            return
        prefix = "/api/projects/"
        path = urlparse(self.path).path
        if path.startswith(prefix):
            self._handle_delete(unquote(path[len(prefix):]))
        else:
            self._json({"error": "요청한 API를 찾을 수 없습니다."}, HTTPStatus.NOT_FOUND)

    def _handle_load(self) -> None:
        try:
            self._json({"plan": self.store.load()})
        except PlanValidationError as exc:
            self._json({"error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def _handle_add(self) -> None:
        try:
            project = self.store.add_project(self._read_json())
            self._json({"project": project}, HTTPStatus.CREATED)
        except PlanValidationError as exc:
            self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def _handle_update(self, project_id: str) -> None:
        try:
            project = self.store.update_project(project_id, self._read_json())
            self._json({"project": project})
        except KeyError:
            self._json({"error": "계획 항목을 찾을 수 없습니다."}, HTTPStatus.NOT_FOUND)
        except PlanValidationError as exc:
            self._json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def _handle_delete(self, project_id: str) -> None:
        try:
            self.store.delete_project(project_id)
            self._json({"ok": True})
        except KeyError:
            self._json({"error": "계획 항목을 찾을 수 없습니다."}, HTTPStatus.NOT_FOUND)
        except PlanValidationError as exc:
            self._json({"error": str(exc)}, HTTPStatus.CONFLICT)

    def _read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise PlanValidationError("잘못된 요청 크기입니다.") from exc
        if length <= 0 or length > MAX_BODY_BYTES:
            raise PlanValidationError("요청 내용이 비어 있거나 너무 큽니다.")
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise PlanValidationError("JSON 요청을 읽을 수 없습니다.") from exc

    def _origin_allowed(self) -> bool:
        origin = self.headers.get("Origin")
        if origin:
            parsed = urlparse(origin)
            if parsed.hostname not in {HOST, "localhost"}:
                self._json({"error": "로컬 화면에서 보낸 요청만 허용됩니다."}, HTTPStatus.FORBIDDEN)
                return False
        return True

    def _serve_static(self, root: Path, relative: str, *, quarto_routes: bool = False) -> None:
        relative = unquote(relative)
        candidates = []
        if not relative:
            candidates.append(root / "index.html")
        else:
            target = root / relative
            candidates.append(target)
            if relative.endswith("/"):
                candidates.append(target / "index.html")
                if quarto_routes:
                    candidates.append(root / f"{relative.rstrip('/')}.html")
            elif quarto_routes and not Path(relative).suffix:
                candidates.extend((target / "index.html", root / f"{relative}.html"))

        resolved_root = root.resolve()
        candidate = None
        for item in candidates:
            resolved = item.resolve()
            try:
                resolved.relative_to(resolved_root)
            except ValueError:
                continue
            if resolved.is_file():
                candidate = resolved
                break
        if candidate is None:
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        content = candidate.read_bytes()
        flat_pretty_route = (
            quarto_routes
            and relative.endswith("/")
            and candidate == (root / f"{relative.rstrip('/')}.html").resolve()
        )
        if flat_pretty_route:
            content = content.replace(b"<head>", b'<head><base href="/">', 1)
        mime_type, _ = mimetypes.guess_type(candidate.name)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime_type or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def _json(self, payload, status: HTTPStatus = HTTPStatus.OK) -> None:
        content = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format: str, *args) -> None:
        print(f"[{self.log_date_time_string()}] {format % args}")


def create_server(data_path: Path, site_root: Path, port: int) -> ThreadingHTTPServer:
    if not data_path.is_file():
        raise PlanValidationError(f"계획 파일을 찾을 수 없습니다: {data_path}")
    if not FRONTEND_ROOT.is_dir():
        raise PlanValidationError(f"일정 화면 파일을 찾을 수 없습니다: {FRONTEND_ROOT}")
    store = PlanStore(data_path)
    store.load()
    if not (site_root / "index.html").is_file():
        raise PlanValidationError(f"로컬 블로그 빌드를 찾을 수 없습니다: {site_root}")
    handler = type(
        "ConfiguredPlanRequestHandler",
        (PlanRequestHandler,),
        {"store": store, "frontend_root": FRONTEND_ROOT, "site_root": site_root.resolve()},
    )
    return ThreadingHTTPServer((HOST, port), handler)


def main() -> None:
    parser = argparse.ArgumentParser(description="블로그와 개인 계획을 함께 제공하는 로컬 전용 서버")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--site", type=Path, default=PROJECT_ROOT / ".local-build")
    args = parser.parse_args()

    try:
        data_path = args.data.expanduser().resolve(strict=True)
        site_root = args.site.expanduser().resolve(strict=True)
        server = create_server(data_path, site_root, args.port)
    except (FileNotFoundError, PlanValidationError) as exc:
        parser.error(str(exc))
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            parser.error(
                f"127.0.0.1:{args.port} 포트가 이미 사용 중입니다. "
                "실행 중인 로컬 블로그를 닫거나 해당 포트를 사용하는 프로그램을 확인해 주세요."
            )
        raise

    print(f"로컬 블로그 + 일정: http://{HOST}:{server.server_port}/")
    print("종료하려면 Control-C를 누르세요.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n서버를 종료합니다.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
