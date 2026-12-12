"""Fetch a single bounded public document, pinning the validated peer per hop."""

import http.client
import ipaddress
import re
import socket
import ssl
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from dataclasses import dataclass
from urllib.parse import quote, urljoin, urlsplit, urlunsplit


class InputError(ValueError):
    pass


class FetchError(Exception):
    pass


LIMIT = 262144
DNS = ThreadPoolExecutor(max_workers=4, thread_name_prefix="resolver")
DNS_SLOTS = threading.BoundedSemaphore(4)
SPECIAL = tuple(
    ipaddress.ip_network(x)
    for x in (
        "64:ff9b::/96",
        "64:ff9b:1::/48",
        "2002::/16",
        "2001::/32",
        "::ffff:0:0/96",
        "::/96",
        "192.0.0.0/24",
        "fec0::/10",
        "100::/64",
    )
)
TLS = ssl.create_default_context()


@dataclass
class Capture:
    origin: str
    status: int
    headers: list
    body: str
    complete: bool
    redirects: int
    final_url: str = ""


def parse_target(value):
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 2048
        or any(ord(c) < 33 or ord(c) == 127 or c == "\\" for c in value)
    ):
        raise InputError("Enter a public HTTP or HTTPS URL without spaces.")
    try:
        p = urlsplit(value)
        host = p.hostname
        port = p.port
        if (
            p.scheme not in ("http", "https")
            or not host
            or "%" in host
            or p.username is not None
            or p.password is not None
            or port not in (None, 443 if p.scheme == "https" else 80)
        ):
            raise ValueError
        host = host.encode("idna").decode("ascii")
        authority = f"[{host}]" if ":" in host else host
        if (
            host.rstrip(".").lower().endswith((".localhost", ".local", ".internal"))
            or "." not in host
            and ":" not in host
        ):
            raise ValueError
        return urlsplit(
            urlunsplit(
                (
                    p.scheme,
                    authority,
                    quote(p.path or "/", safe="/%!$&'()*+,;=:@-._~"),
                    quote(p.query, safe="/?%!$&'()*+,;=:@-._~"),
                    "",
                )
            )
        )
    except (ValueError, UnicodeError):
        raise InputError(
            "Use a public HTTP(S) host on its standard port, without credentials."
        ) from None


def public_addresses(host, port):
    rows = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    ips = list(dict.fromkeys(row[4][0] for row in rows))
    if not ips:
        raise FetchError("The hostname has no reachable address.")
    for raw in ips:
        ip = ipaddress.ip_address(raw)
        if (
            not ip.is_global
            or ip.is_multicast
            or ip.is_reserved
            or any(ip in net for net in SPECIAL)
        ):
            raise InputError("Only public internet addresses can be assessed.")
    return sorted(ips, key=lambda x: ":" in x)


def resolve(host, port, deadline):
    if not DNS_SLOTS.acquire(blocking=False):
        raise FetchError("The resolver is busy. Retry shortly.")
    future = DNS.submit(public_addresses, host, port)
    future.add_done_callback(lambda _: DNS_SLOTS.release())
    try:
        return future.result(timeout=max(0.05, min(4, deadline - time.monotonic())))
    except (OSError, FutureTimeout):
        raise FetchError("The hostname could not be resolved in time.") from None


def fetch_one(p, ips, deadline, body_limit=LIMIT):
    secure = p.scheme == "https"
    port = 443 if secure else 80
    for peer in ips[:3]:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        conn = http.client.HTTPConnection(p.hostname, port, timeout=min(4, remaining))
        timer = None
        sock = None
        try:
            sock = socket.create_connection((peer, port), timeout=min(4, remaining))
            if secure:
                sock = TLS.wrap_socket(
                    sock, server_hostname=p.hostname, do_handshake_on_connect=False
                )

            # Interrupt a peer that keeps extending a read by sending individual bytes.
            def interrupt(peer_socket=sock):
                try:
                    peer_socket.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

            timer = threading.Timer(max(0.01, deadline - time.monotonic()), interrupt)
            timer.daemon = True
            timer.start()
            if secure:
                sock.do_handshake()
            conn.sock = sock
            conn.request(
                "GET",
                p.path + ("?" + p.query if p.query else ""),
                headers={
                    "Host": p.netloc,
                    "User-Agent": "AIHPRA/1.0 (passive document assessment)",
                    "Accept": "text/html,application/xhtml+xml,*/*;q=0.1",
                    "Accept-Encoding": "identity",
                    "Connection": "close",
                },
            )
            with conn.getresponse() as response:
                headers = response.getheaders()
                if sum(len(k) + len(v) for k, v in headers) > 65536:
                    raise FetchError(
                        "The response headers exceed the collection limit."
                    )
                body = (
                    b""
                    if response.status in (301, 302, 303, 307, 308)
                    else response.read(body_limit + 1)
                )
                declared = response.getheader("Content-Length")
                complete = len(body) <= body_limit and (
                    declared is None or declared.strip() == str(len(body))
                )
                return response.status, headers, body[:body_limit], complete
        except ssl.SSLCertVerificationError:
            raise FetchError(
                "TLS certificate verification failed. No page was assessed."
            ) from None
        except (OSError, http.client.HTTPException):
            continue
        finally:
            if timer:
                timer.cancel()
            conn.close()
            if sock:
                sock.close()
    raise FetchError(
        "The public page did not return a readable response within the time limit."
    )


def collect(
    url,
    *,
    allowed_origin=None,
    deadline=None,
    max_redirects=3,
    body_limit=LIMIT,
    permit=None,
):
    deadline = min(deadline or float("inf"), time.monotonic() + 12)
    for hop in range(max_redirects + 1):
        p = parse_target(url)
        if allowed_origin and f"{p.scheme}://{p.netloc}" != allowed_origin:
            raise FetchError("Cross-origin redirect withheld.")
        if time.monotonic() >= deadline:
            raise FetchError("Collection deadline exceeded.")
        if permit:
            permit(p.geturl())
        ips = resolve(p.hostname, 443 if p.scheme == "https" else 80, deadline)
        status, headers, data, complete = fetch_one(
            p, ips[:1] if permit else ips, deadline, body_limit
        )
        header = {k.lower(): v for k, v in headers}
        if status in (301, 302, 303, 307, 308) and "location" in header:
            url = urljoin(p.geturl(), header["location"])
            continue
        if header.get("content-encoding", "identity").lower() != "identity":
            complete, data = False, b""
        charset = re.search(
            r"""charset\s*=\s*["']?([a-z0-9_.-]+)""",
            header.get("content-type", ""),
            re.I,
        )
        encoding = charset[1].lower() if charset else "utf-8"
        # Limit decoding to text codecs; unknown encodings lose negative coverage.
        allowed = {
            "utf-8",
            "utf8",
            "us-ascii",
            "ascii",
            "windows-1252",
            "iso-8859-1",
            "utf-16",
            "utf-16le",
            "utf-16be",
        }
        try:
            if encoding not in allowed:
                raise ValueError
            body = data.decode(encoding)
            if "\x00" in body:
                raise ValueError
        except (ValueError, UnicodeError):
            complete, body = False, ""
        return Capture(
            f"{p.scheme}://{p.netloc}", status, headers, body, complete, hop, p.geturl()
        )
    raise FetchError("The page exceeded the redirect limit.")
