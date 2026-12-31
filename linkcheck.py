"""Website link checker: URL red-flag analysis plus an optional, safe live check of the page."""
import re, html, socket, ipaddress, time
from datetime import datetime, timezone
from urllib.parse import urlparse, urljoin
import config, detector

TRUSTED = {"linkedin.com", "naukri.com", "indeed.com", "glassdoor.com", "glassdoor.co.in", "internshala.com", "foundit.in",
           "monster.com", "shine.com", "apna.co", "wellfound.com", "remotive.com", "unstop.com", "freshersworld.com", "amazon.jobs",
           "google.com", "microsoft.com", "infosys.com", "tcs.com", "wipro.com", "accenture.com", "cognizant.com", "zoho.com",
           "flipkart.com", "hcltech.com", "deloitte.com", "ibm.com", "oracle.com", "sap.com"}
BRAND_OFFICIAL = {"linkedin": {"linkedin.com"}, "naukri": {"naukri.com"}, "indeed": {"indeed.com"}, "glassdoor": {"glassdoor.com", "glassdoor.co.in"},
                  "internshala": {"internshala.com"}, "foundit": {"foundit.in"}, "monster": {"monster.com"}, "amazon": {"amazon.com", "amazon.in", "amazon.jobs"},
                  "google": {"google.com"}, "microsoft": {"microsoft.com"}, "infosys": {"infosys.com"}, "tcs": {"tcs.com"}, "wipro": {"wipro.com"},
                  "accenture": {"accenture.com"}, "cognizant": {"cognizant.com"}, "flipkart": {"flipkart.com"}, "zoho": {"zoho.com"}}
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "cutt.ly", "rb.gy", "is.gd", "shorturl.at", "ow.ly", "tiny.cc", "rebrand.ly"}
RISKY_TLDS = {"xyz", "top", "click", "work", "tk", "ml", "ga", "cf", "gq", "buzz", "loan", "icu", "cyou", "rest", "monster", "country", "support", "men"}
FREE_HOSTS = {"forms.gle", "wa.me", "t.me", "telegram.me", "blogspot.com", "wixsite.com", "weebly.com", "000webhostapp.com", "webflow.io",
              "netlify.app", "vercel.app", "glitch.me", "carrd.co", "godaddysites.com"}
KEYWORDS = {"registration": 10, "payment": 10, "deposit": 15, "earn": 8, "income": 8, "whatsapp": 12, "telegram": 12, "lottery": 20, "kyc": 12,
            "verify": 8, "wallet": 12, "bonus": 8, "urgent": 8, "offerletter": 10, "offer-letter": 10, "dataentry": 6, "data-entry": 6,
            "typing": 6, "workfromhome": 6, "work-from-home": 6}
SENSITIVE = r"aadhaar|aadhar|pan card|bank account|account number|\botp\b|\bcvv\b|debit card|\bupi\b"
SECOND_LEVEL = {"co", "com", "org", "net", "gov", "edu", "ac", "nic"}
UA = {"User-Agent": "Mozilla/5.0 (compatible; JobShieldLinkChecker/1.0)"}


def registered_domain(host):
    parts = host.strip(".").split(".")
    if len(parts) >= 3 and parts[-2] in SECOND_LEVEL and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def normalise(raw):
    """Returns (info, error). Adds https:// when no scheme is typed."""
    u = (raw or "").strip().strip("<>\"'")
    if not u:
        return None, "Enter a website link."
    explicit = re.match(r"^[a-z][a-z0-9+.-]*://", u, re.I)
    if explicit and not u.lower().startswith(("http://", "https://")):
        return None, "Only http:// and https:// links can be checked."
    if not explicit:
        u = "https://" + u
    if len(u) > 2000 or re.search(r"\s", u):
        return None, "That does not look like a valid web address."
    try:
        p = urlparse(u)
        host = (p.hostname or "").lower()
    except ValueError:
        return None, "That does not look like a valid web address."
    is_ip = True
    try:
        ipaddress.ip_address(host)
    except ValueError:
        is_ip = False
    if not host or (not is_ip and "." not in host):
        return None, "That does not look like a valid web address."
    return {"url": u, "scheme": p.scheme, "typed_http": bool(explicit) and p.scheme == "http", "host": host, "is_ip": is_ip,
            "path": (p.path or "") + ("?" + p.query if p.query else ""), "netloc": p.netloc, "reg": registered_domain(host)}, None


def analyse_url(info):
    """Static checks on the address itself. Returns (points, reasons, trusted)."""
    pts, reasons = 0, []
    def add(p, level, msg):
        nonlocal pts
        pts += p; reasons.append((level, msg))
    host, reg, path = info["host"], info["reg"], info["path"].lower()
    full = (host + path).lower()
    if info["typed_http"]:
        add(12, "med", "The link uses http:// instead of https://, so the connection is not encrypted.")
    if info["is_ip"]:
        add(25, "high", "The address is a raw IP number instead of a company domain name.")
    if "@" in info["netloc"]:
        add(20, "high", 'The address contains "@", a trick used to disguise the real destination.')
    if "xn--" in host or not host.isascii():
        add(30, "high", "The domain uses look-alike (international) characters that can imitate a real brand.")
    if not info["is_ip"]:
        if reg in SHORTENERS:
            add(30, "med", "This is a shortened link, so the real destination is hidden.")
        if host.rsplit(".", 1)[-1] in RISKY_TLDS:
            add(12, "med", f'The domain ends in ".{host.rsplit(".", 1)[-1]}", an extension often used by throwaway scam sites.')
        if reg in FREE_HOSTS or (host == "docs.google.com" and path.startswith("/forms")):
            add(20, "med", "Hosted on a free page, form or messaging service. Real employers use their own company domain.")
        if host.count(".") >= 4:
            add(10, "med", "The address has an unusually long chain of sub-domains.")
        if host.count("-") >= 3:
            add(8, "low", "The domain name contains many hyphens.")
        if len(re.findall(r"\d", reg.split(".")[0])) >= 4:
            add(6, "low", "The domain name contains a long run of digits.")
        for brand, official in BRAND_OFFICIAL.items():
            tokens = re.split(r"[.\-_]", host)
            if (brand in tokens or (len(brand) >= 5 and brand in reg)) and reg not in official:
                add(25, "high", f'The address uses the name "{brand}" but is not an official {brand} domain ({reg}).')
                break
    kw = [(k, p) for k, p in KEYWORDS.items() if k in full]
    if kw:
        add(min(30, sum(p for _, p in kw)), "med", "The address contains suspicious words: " + ", ".join(k for k, _ in kw) + ".")
    if len(info["url"]) > 100:
        add(6, "low", "The address is very long.")
    trusted = reg in TRUSTED and host != "docs.google.com" and reg not in FREE_HOSTS
    return pts, reasons, trusted


def _is_public(host):
    """True only if every address the host resolves to is a normal public one (blocks local/internal targets)."""
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return None
    for i in infos:
        ip = ipaddress.ip_address(i[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return False
    return True


def fetch_page(url, max_hops=5, timeout=6):
    """Fetch the page without trusting redirects: every hop is checked, size is capped, nothing is executed."""
    import requests
    chain, cur = [url], url
    for _ in range(max_hops + 1):
        host = urlparse(cur).hostname or ""
        pub = _is_public(host)
        if pub is None:
            return {"error": "dns", "chain": chain}
        if pub is False:
            return {"error": "private", "chain": chain}
        try:
            r = requests.get(cur, headers=UA, timeout=timeout, allow_redirects=False, stream=True)
        except requests.exceptions.SSLError:
            return {"error": "ssl", "chain": chain}
        except requests.RequestException:
            return {"error": "unreachable", "chain": chain}
        if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("Location"):
            cur = urljoin(cur, r.headers["Location"]); chain.append(cur); r.close()
            if not cur.lower().startswith(("http://", "https://")):
                return {"error": "unreachable", "chain": chain}
            continue
        body = next(r.iter_content(400_000), b"")
        status, enc = r.status_code, r.encoding or "utf-8"
        r.close()
        raw = body.decode(enc, errors="ignore")
        m = re.search(r"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
        title = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip()[:150] if m else ""
        text = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", raw)
        text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))).strip()[:8000]
        return {"error": None, "final": cur, "chain": chain, "status": status, "title": title, "text": text,
                "has_password_field": bool(re.search(r'type=["\']?password', raw, re.I))}
    return {"error": "too_many_redirects", "chain": chain}


def _dns(host):
    """Looks a host name up. Returns ('ok', infos), ('nxdomain', None) = the name does not exist, or ('temp', None) = could not tell."""
    try:
        return "ok", socket.getaddrinfo(host, None)
    except socket.gaierror as e:
        if e.errno in (socket.EAI_NONAME, getattr(socket, "EAI_NODATA", -5)):
            return "nxdomain", None
        return "temp", None
    except UnicodeError:                      # not a valid host name at all
        return "nxdomain", None
    except OSError:
        return "temp", None


_NET = {"t": 0.0, "ok": False}


def internet_ok():
    """True when this computer can look up well-known sites. Without this, an offline PC would call every website 'non-existent'."""
    now = time.time()
    if now - _NET["t"] < (30 if _NET["ok"] else 8):
        return _NET["ok"]
    ok = any(_dns(p)[0] == "ok" for p in ("example.com", "www.google.com", "cloudflare.com"))
    _NET.update(t=now, ok=ok)
    return ok


def rdap_lookup(reg):
    """Public domain-registration record (RDAP). Returns {'state': 'registered'|'unknown', 'age_days', 'created'}."""
    unknown = {"state": "unknown", "age_days": None, "created": None}
    try:
        import requests
        r = requests.get(f"https://rdap.org/domain/{reg}", headers=UA, timeout=6)
        if r.status_code != 200:
            return unknown
        for e in r.json().get("events", []):
            if e.get("eventAction") == "registration":
                dt = datetime.fromisoformat(e["eventDate"].replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return {"state": "registered", "age_days": max(0, (datetime.now(timezone.utc) - dt).days), "created": dt.date().isoformat()}
        return {"state": "registered", "age_days": None, "created": None}
    except Exception:
        return unknown


def domain_age_days(reg):
    """Kept for compatibility: registration age in days, or None when unavailable."""
    return rdap_lookup(reg)["age_days"]


def _ago(days):
    if days < 1: return "today"
    if days == 1: return "1 day ago"
    if days < 60: return f"{days} days ago"
    if days < 730: return f"{days // 30} months ago"
    return f"{days // 365} years ago"


def analyse(raw, live=True):
    info, err = normalise(raw)
    if err:
        return {"error": err}
    pts, reasons, trusted = analyse_url(info)
    out = {"host": info["host"], "reg": info["reg"], "final": None, "title": "", "age_days": None, "created": None,
           "exists": None, "live_checked": False, "error": None}

    def add(p, level, msg):
        nonlocal pts
        pts += p; reasons.append((level, msg))

    source = "URL analysis"
    if live:
        source = "URL analysis + live page check"
        if not internet_ok():
            reasons.append(("low", "No internet connection was found, so the website was not opened and its age was not checked. Connect to the internet and check again for a full result."))
        else:
            out["live_checked"] = True
            rd = {"state": "unknown", "age_days": None, "created": None} if info["is_ip"] else rdap_lookup(info["reg"])
            age = rd["age_days"]
            out.update(age_days=age, created=rd["created"])
            state, _ = _dns(info["host"])
            if state == "nxdomain":
                out["exists"] = False
                if rd["state"] == "registered":
                    when = f" ({_ago(age)})" if age is not None else ""
                    add(50, "high", f"No website is online at {info['host']}. The domain {info['reg']} is registered{when} but does not lead to a working site. Scammers often register a name first and switch it on later.")
                elif info["host"] != info["reg"] and _dns(info["reg"])[0] == "ok":
                    add(55, "high", f"This address does not exist. The main website {info['reg']} exists, but {info['host']} is not a real page address.")
                else:
                    add(70, "high", f"This website does not exist. The domain name {info['host']} is not registered, or the link is misspelled. A real employer's link always works.")
            elif state == "temp":
                reasons.append(("low", "The domain name could not be looked up right now (temporary network problem). Try again in a moment."))
            else:
                out["exists"] = True
            if age is not None:
                on = f" on {rd['created']}" if rd["created"] else ""
                if age < 30:    add(40, "high", f"Recently created: this website's domain was registered {_ago(age)}{on}. Scam sites are usually set up just before they are used.")
                elif age < 90:  add(25, "med", f"Very new website: its domain was registered {_ago(age)}{on}.")
                elif age < 180: add(15, "med", f"New website: its domain was registered {_ago(age)}{on}, less than 6 months ago.")
                elif age >= 730: reasons.append(("good", f"The domain has existed for about {age // 365} years."))
            elif state != "nxdomain" and not info["is_ip"]:
                reasons.append(("low", "The domain's registration date could not be checked, so its age is unknown."))
            if out["exists"]:
                pg = fetch_page(info["url"])
                msgs = {"ssl": (25, "high", "The site's security certificate is invalid or expired."),
                        "dns": (35, "high", "The link redirects to a website that does not exist."),
                        "unreachable": (15, "med", "The website did not respond. It may be offline, blocking visitors, or not a real site."),
                        "private": (25, "high", "The address points to an internal or private network, not a public website."),
                        "too_many_redirects": (12, "med", "The link redirects too many times.")}
                if pg["error"]:
                    add(*msgs[pg["error"]])
                else:
                    out.update(final=pg["final"], title=pg["title"])
                    fin = urlparse(pg["final"]).hostname or ""
                    if registered_domain(fin) != info["reg"] and info["reg"] not in SHORTENERS:
                        add(15, "med", f"The link redirects to a different domain ({registered_domain(fin)}).")
                    elif len(pg["chain"]) >= 4:
                        add(8, "low", "The link passes through several redirects before loading.")
                    if pg["status"] in (404, 410):
                        add(20, "med", f"Page not found (HTTP {pg['status']}). This page does not exist on the website, so the job link may be fake or already removed.")
                    elif pg["status"] >= 400:
                        add(6, "low", f"The page returned an error (HTTP {pg['status']}).")
                    low = pg["text"].lower()
                    hits = [(ph, p) for ph, p in detector.SCAM_PHRASES.items() if ph in low]
                    if hits:
                        add(min(40, sum(p for _, p in hits)), "high", "The page text contains scam wording: " + ", ".join(ph for ph, _ in hits[:5]) + ".")
                    if re.search(SENSITIVE, low) or pg["has_password_field"]:
                        add(12, "med", "The page asks for sensitive details (bank, card, Aadhaar/PAN, OTP or a password).")
    if trusted and pts < 20:
        pts = max(0, pts - 25)
        reasons.insert(0, ("good", f"{info['reg']} belongs to a well-known job platform or company."))
    if not reasons:
        reasons.append(("good", "No common scam indicators found in this address."))
    if not live:
        reasons.append(("low", "Live check is off, so the website was not opened and its age was not checked. Tick the live check box for a full result."))
    score = int(max(0, min(100, pts)))
    if score >= config.RISK_FAKE:         verdict, color = "Likely FAKE", "#B42318"
    elif score >= config.RISK_SUSPICIOUS: verdict, color = "Suspicious", "#B54708"
    else:                                 verdict, color = "Looks Genuine", "#067647"
    out.update(score=score, verdict=verdict, color=color, reasons=reasons, source=source, trusted=trusted)
    return out
