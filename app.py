import os
import math
import base64
import html
import requests
from flask import Flask, Response, redirect, request, jsonify

app = Flask(__name__)
SPOTIFY_API = "https://api.spotify.com/v1"
TOKEN_URL = "https://accounts.spotify.com/api/token"
GLYPHS = " .,:;irsXA253hMHGS#9B&@"

def svg_response(svg):
    return Response(svg, mimetype="image/svg+xml", headers={
        "Cache-Control": "s-maxage=300, stale-while-revalidate=600",
        "X-Content-Type-Options": "nosniff"
    })

def esc(value):
    return html.escape(str(value or ""), quote=True)

def hero_svg():
    paths = []
    for j in range(15):
        pts = []
        for i in range(49):
            x = i * 20
            y = 105 + j * 23 + math.sin(i * .23 + j * .42) * 17 + math.sin(i * .09 - j * .7) * 9
            pts.append(f"{x:.1f},{y:.1f}")
        paths.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="#b7f36b" stroke-opacity="{0.08 + j*.009:.3f}" stroke-width="1"/>')
    glyphs = []
    for y in range(14):
        for x in range(58):
            v = (math.sin(x*.31+y*.22)+math.cos(x*.12-y*.43)+2)/4
            if v > .38:
                glyphs.append(f'<text x="{x*11}" y="{y*13+32}" fill="#e9ebdf" opacity="{v*.22:.2f}" font-size="10">{GLYPHS[min(18,int(v*18))]}</text>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="520" viewBox="0 0 1200 520">
    <defs><linearGradient id="fade" x2="1" y2="1"><stop stop-color="#10120f"/><stop offset="1" stop-color="#070807"/></linearGradient><pattern id="scan" width="3" height="4" patternUnits="userSpaceOnUse"><path d="M0 3.5H3" stroke="#fff" opacity=".035"/></pattern></defs>
    <rect width="1200" height="520" fill="url(#fade)"/><g>{''.join(glyphs)}</g><g transform="translate(80 65)">{''.join(paths)}</g>
    <rect width="1200" height="520" fill="url(#scan)"/>
    <g font-family="monospace"><text x="64" y="55" fill="#b7f36b" font-size="15" letter-spacing="4">IS / GH — PERSONAL ARCHIVE</text><text x="1135" y="55" fill="#85877d" font-size="13" text-anchor="end">IND / 2027 · BUILD 001</text>
    <text x="64" y="290" fill="#e7e7dc" font-size="94" font-weight="700" letter-spacing="-5">ISHAN GHOSH<tspan fill="#b7f36b">.</tspan></text>
    <text x="68" y="345" fill="#c2c6b9" font-size="22">SOFTWARE ENGINEERING · APPLIED AI · CREATIVE COMPUTING</text>
    <path d="M64 385H1136" stroke="#41463c"/><text x="64" y="425" fill="#b7f36b" font-size="13">ENGINEER BY DISCIPLINE. BUILDER BY CURIOSITY.</text><text x="1136" y="425" fill="#85877d" font-size="13" text-anchor="end">GITHUB / ISHANG2111</text></g></svg>'''
    return svg

def spotify_token():
    refresh = os.getenv("SPOTIFY_REFRESH_TOKEN")
    client = os.getenv("SPOTIFY_CLIENT_ID")
    secret = os.getenv("SPOTIFY_CLIENT_SECRET")
    if not all([refresh, client, secret]):
        raise RuntimeError("Spotify is not connected. Visit /spotify/login after setting client credentials.")
    auth = base64.b64encode(f"{client}:{secret}".encode()).decode()
    r = requests.post(TOKEN_URL, headers={"Authorization": f"Basic {auth}"}, data={
        "grant_type": "refresh_token", "refresh_token": refresh
    }, timeout=12)
    r.raise_for_status()
    data = r.json()
    return data["access_token"], data.get("refresh_token")

def spotify_track():
    token, rotated = spotify_token()
    headers = {"Authorization": f"Bearer {token}"}
    now = requests.get(f"{SPOTIFY_API}/me/player/currently-playing", headers=headers, timeout=12)
    if now.status_code == 200 and now.content:
        payload = now.json()
        if payload.get("item"):
            return payload["item"], "NOW PLAYING", None
    if now.status_code not in (200, 204):
        now.raise_for_status()
    recent = requests.get(f"{SPOTIFY_API}/me/player/recently-played?limit=1", headers=headers, timeout=12)
    recent.raise_for_status()
    items = recent.json().get("items", [])
    if not items:
        return None, "NO RECENT TRACK", rotated
    return items[0]["track"], "LAST PLAYED", rotated

def album_data(track):
    album = track.get("album", {})
    images = album.get("images", [])
    art = ""
    if images:
        try:
            res = requests.get(images[0]["url"], timeout=8)
            res.raise_for_status()
            mime = res.headers.get("content-type", "image/jpeg").split(";")[0]
            art = "data:" + mime + ";base64," + base64.b64encode(res.content).decode()
        except requests.RequestException:
            art = ""
    return art

def spotify_svg():
    try:
        track, status, rotated = spotify_track()
        if not track:
            title, artist, art, link, status = "No recent track", "Play something on Spotify", "", "https://open.spotify.com/", "WAITING"
        else:
            title = track.get("name", "Unknown track")
            artist = " · ".join(a.get("name", "") for a in track.get("artists", []))
            art = album_data(track)
            link = track.get("external_urls", {}).get("spotify", "https://open.spotify.com/")
        safe_title, safe_artist = esc(title), esc(artist)
        cover = f'<image href="{art}" x="34" y="34" width="142" height="142" preserveAspectRatio="xMidYMid slice"/>' if art else '<rect x="34" y="34" width="142" height="142" fill="#20251d"/><text x="105" y="115" text-anchor="middle" fill="#b7f36b" font-size="34">♫</text>'
        error = ""
    except Exception as exc:
        safe_title, safe_artist, link, status = "SPOTIFY OFFLINE", "Connect Spotify or check Vercel environment variables", "https://developer.spotify.com/dashboard", "SETUP REQUIRED"
        cover = '<rect x="34" y="34" width="142" height="142" fill="#20251d"/><text x="105" y="115" text-anchor="middle" fill="#b7f36b" font-size="34">♫</text>'
        error = str(exc)[:120]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="720" height="220" viewBox="0 0 720 220"><rect x="1" y="1" width="718" height="218" rx="10" fill="#10120f" stroke="#41463c"/>{cover}<g font-family="monospace"><text x="202" y="53" fill="#b7f36b" font-size="13" letter-spacing="3">◉ {esc(status)}</text><text x="202" y="105" fill="#e7e7dc" font-size="27" font-weight="bold">{safe_title[:38]}</text><text x="202" y="137" fill="#a1a69a" font-size="17">{safe_artist[:48]}</text><text x="202" y="184" fill="#777e70" font-size="11">LISTENING HISTORY / SPOTIFY WEB API</text><a href="{esc(link)}"><text x="686" y="184" fill="#b7f36b" font-size="11" text-anchor="end">OPEN TRACK ↗</text></a></g></svg>'''

@app.get("/")
def index():
    return redirect("/api/hero.svg")

@app.get("/api/hero.svg")
def hero():
    return svg_response(hero_svg())

@app.get("/api/spotify.svg")
def spotify():
    return svg_response(spotify_svg())

@app.get("/spotify/login")
def spotify_login():
    client = os.getenv("SPOTIFY_CLIENT_ID")
    redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI")
    if not client or not redirect_uri:
        return jsonify(error="Set SPOTIFY_CLIENT_ID and SPOTIFY_REDIRECT_URI in Vercel first."), 503
    scope = "user-read-currently-playing user-read-recently-played"
    state = secrets.token_urlsafe(24)
    url = "https://accounts.spotify.com/authorize?response_type=code&client_id=" + client + "&scope=" + requests.utils.quote(scope) + "&state=" + state + "&redirect_uri=" + requests.utils.quote(redirect_uri, safe="")
    response = make_response(redirect(url))
    secret = os.getenv("FLASK_SECRET_KEY")
    if not secret:
        return jsonify(error="Set FLASK_SECRET_KEY in Vercel before connecting Spotify."), 503
    signed = URLSafeTimedSerializer(secret).dumps(state, salt="spotify-oauth-state")
    response.set_cookie("spotify_oauth_state", signed, max_age=600, httponly=True, secure=True, samesite="Lax")
    return response

@app.get("/spotify/callback")
def spotify_callback():
    code = request.args.get("code")
    state = request.args.get("state")
    cookie = request.cookies.get("spotify_oauth_state")
    secret = os.getenv("FLASK_SECRET_KEY")
    try:
        expected = URLSafeTimedSerializer(secret).loads(cookie, salt="spotify-oauth-state", max_age=600) if secret and cookie else None
    except (BadSignature, SignatureExpired):
        expected = None
    if not state or state != expected:
        return jsonify(error="Spotify OAuth state validation failed. Restart at /spotify/login."), 400
    if not code:
        return jsonify(error="Spotify authorization was not completed.", detail=request.args.get("error")), 400
    client, secret, redirect_uri = os.getenv("SPOTIFY_CLIENT_ID"), os.getenv("SPOTIFY_CLIENT_SECRET"), os.getenv("SPOTIFY_REDIRECT_URI")
    auth = base64.b64encode(f"{client}:{secret}".encode()).decode()
    r = requests.post(TOKEN_URL, headers={"Authorization": f"Basic {auth}"}, data={
        "grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri
    }, timeout=12)
    r.raise_for_status()
    data = r.json()
    # The refresh token is shown only in this private, no-store callback response.
    response = make_response(Response("<h2>Spotify connected</h2><p>Copy this refresh token into Vercel as SPOTIFY_REFRESH_TOKEN, then redeploy.</p><pre>" + esc(data.get("refresh_token", "No refresh token returned")) + "</pre><p>Do not share this token. It grants access to your listening history.</p>", mimetype="text/html", headers={"Cache-Control":"no-store, private"}))
    response.delete_cookie("spotify_oauth_state")
    return response

@app.get("/health")
def health():
    return jsonify(ok=True, hero="/api/hero.svg", spotify="/api/spotify.svg")
