# site-francielifranco

Bilingual personal site for Francieli Rosa Franco (English at `/`, Português at `/pt-br/`).

Live: https://francielifranco.com/ (prod). Staging (noindex): see the stack deploy script. Old slug https://saffron-ledger-zfh9.here.now/ redirects to the domain.

Same static-site methodology as igorpiovezan.com: content in `content/*.json`, built by `scripts/build.py`, checked by `scripts/check_site.py` and `scripts/scan_secrets.py`.

## Build

```bash
python3 scripts/make_assets.py   # OG card and icons, only when artwork changes
python3 scripts/build.py --env prod --out dist
python3 scripts/check_site.py
python3 scripts/scan_secrets.py
```

`--env test` builds a noindex preview with `Disallow: /`.

## Configuration

`content/site.json`:

- `canonicalHost`: canonical base URL. Change it when a custom domain is connected, then rebuild.
- `ga4MeasurementId`: GA4 measurement ID. The tag loads only on the hosts in `analyticsHosts`, after consent.
- `analyticsHosts`: hostnames where analytics may run.

## Pages and files

- `/`, `/pt-br/`: profile
- `/privacy/`, `/pt-br/privacidade/`: privacy
- `/robots.txt`, `/sitemap.xml`, `/llms.txt`, `/llms-full.txt`
- `/assets/francieli-rosa-franco-cv-en.pdf`, `/assets/francieli-rosa-franco-cv-pt-br.pdf`

The hero and OG card use the 3:4 portrait in assets/photos/. The stable JPEG is published at /assets/francieli-rosa-franco.jpg. Run scripts/make_assets.py after replacing the portrait.
