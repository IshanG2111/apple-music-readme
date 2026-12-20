# ASCII Profile Engine

Vercel-hosted SVG endpoints for the IshanG2111 GitHub profile: a procedural ASCII-dither hero and a Spotify listening card.

## Endpoints

- `/api/hero.svg` — generated monochrome topographic glyph composition.
- `/api/spotify.svg` — currently playing track, falling back to the most recently played track.
- `/spotify/login` — starts Spotify OAuth.
- `/spotify/callback` — exchanges the authorization code and displays the refresh token for one-time setup.
- `/health` — service health.

## Deploy

This project uses the existing Vercel Python/Flask setup.

1. Import this repository into Vercel (or connect the existing project).
2. Add environment variables:
   - `SPOTIFY_CLIENT_ID`
   - `SPOTIFY_CLIENT_SECRET`
   - `FLASK_SECRET_KEY` — a long random secret used to sign the OAuth state cookie
   - `SPOTIFY_REDIRECT_URI` — exactly `https://YOUR-VERCEL-DOMAIN/spotify/callback`
3. Add the same callback URL to the Spotify Developer Dashboard.
4. Deploy.
5. Visit `https://YOUR-VERCEL-DOMAIN/spotify/login`, approve the requested `user-read-currently-playing` and `user-read-recently-played` scopes, and copy the refresh token shown by the callback.
6. Add it to Vercel as `SPOTIFY_REFRESH_TOKEN`, then redeploy.

Keep all Spotify credentials in Vercel environment variables. Never commit tokens to Git.

Spotify access tokens expire after one hour; the server refreshes them on demand. Spotify refresh tokens may expire or be revoked, in which case the account must be connected again. See the [Spotify refresh-token documentation](https://developer.spotify.com/documentation/web-api/concepts/refresh-tokens).

## README embeds

```html
<img src="https://YOUR-VERCEL-DOMAIN/api/hero.svg" alt="Ishan Ghosh — ASCII-dither profile hero" width="100%" />
<img src="https://YOUR-VERCEL-DOMAIN/api/spotify.svg" alt="Spotify recently played track" width="100%" />
```

GitHub renders these as images, so the endpoints return self-contained SVG. The embedded image cannot run React or browser-side JavaScript; richer interactions belong on a companion site.

## Local development

```bash
pip install -r requirements.txt
flask --app app run --debug
``

The hero endpoint works without Spotify credentials. The music card displays a setup state until Spotify is connected.
