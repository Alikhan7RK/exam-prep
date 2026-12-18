# Deploying exam-prep

exam-prep has three parts:

| Part     | What it is                                 | Where it can run                                   |
| -------- | ------------------------------------------ | -------------------------------------------------- |
| API      | Django on gunicorn (`backend/Dockerfile`)  | Render or Railway (Docker), any Docker host        |
| Database | PostgreSQL                                 | Render, Railway, Neon or Supabase                  |
| Frontend | Static Angular build                       | Vercel or Netlify, or nginx (`frontend/Dockerfile`) |

The browser loads the frontend from one domain and calls the API on another, so
the API must allow the frontend's origin (CORS). The API URL is built into the
frontend at build time.

The steps below deploy the API and database on **Render** and the frontend on
**Vercel** or **Netlify**. **Railway** is covered as an alternative. Free tiers
and their limits change often: check each provider's pricing page before relying
on them.

## 1. Before you start

- Push the repository to GitHub. All three providers deploy from a GitHub repo.
- Generate a secret key for Django and keep it somewhere safe (not in git):

  ```bash
  python -c "import secrets; print(secrets.token_urlsafe(50))"
  ```

- Decide on names. This guide uses `exam-prep-api` (API) and `exam-prep`
  (frontend), so the URLs look like `https://exam-prep-api.onrender.com` and
  `https://exam-prep.vercel.app`. Use your own names, and copy the real URLs
  from each provider's dashboard.

## 2. Environment variables for the API

The backend reads all its settings from environment variables. `backend/.env.example`
describes every one. For a hosted deployment, set these:

| Variable | Required | Example | Notes |
| -------- | -------- | ------- | ----- |
| `DJANGO_SECRET_KEY` | yes | *(the key from step 1)* | The app refuses to start without it when `DJANGO_DEBUG=0`. |
| `DATABASE_URL` | yes | `postgres://user:pass@host:5432/db` | Copy it from the database's dashboard. Without it the app falls back to SQLite inside the container, which is lost on every deploy. |
| `DJANGO_ALLOWED_HOSTS` | yes | `exam-prep-api.onrender.com` | The API's own host name, without `https://`. Comma-separated if there are several. |
| `CORS_ALLOWED_ORIGINS` | yes | `https://exam-prep.vercel.app` | The frontend's origin: scheme, no trailing slash. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | for the admin | `https://exam-prep-api.onrender.com` | Needed to log in to `/admin/` over HTTPS. |
| `DATABASE_SSL_REQUIRE` | sometimes | `1` | Set it when the database is reached over the internet (Neon, Supabase, Render's *external* URL). It isn't needed for Render's internal URL. |
| `DJANGO_DEBUG` | no | `0` | Already `0` in the Docker image. Never set it to `1` in production. |
| `DJANGO_SECURE_HSTS_SECONDS` | no | `2592000` | HSTS lasts 30 days by default. Raise it to `31536000` once HTTPS works. |
| `WEB_CONCURRENCY` | no | `2` | Number of gunicorn workers. 2 suits a small instance. |
| `DJANGO_LOG_LEVEL` | no | `INFO` | Logs are JSON lines on the console. Set `DJANGO_LOG_FORMAT=plain` for plain text. |

- **`PORT`:** the platform sets it, and gunicorn listens on it.
- **Migrations:** they run automatically when the container starts. Set
  `DJANGO_MIGRATE_ON_START=0` to run them yourself.
- **HTTPS:** the app expects the platform's proxy to terminate HTTPS and set
  `X-Forwarded-Proto`. Render and Railway both do. Plain HTTP requests are
  redirected to HTTPS, except `/api/health/`.

## 3. API and database on Render

### 3a. Create the database

1. In the Render dashboard choose **New → Postgres**.
2. Name it `exam-prep-db`, pick the region you will use for the API, and pick
   the free plan if you want it. Render's free databases expire after a fixed
   period, so check the current limits and upgrade or back up before then.
3. When it is ready, copy the **Internal Database URL**.

### 3b. Create the web service

1. Choose **New → Web Service** and connect the GitHub repository.
2. Set **Language/Runtime** to **Docker** and **Root Directory** to `backend`.
   Render then builds `backend/Dockerfile`.
3. Pick the same region as the database, and an instance type. Free instances
   sleep when idle, so the first request after a pause takes a while.
4. Under **Environment**, add the variables from section 2:

   ```
   DJANGO_SECRET_KEY=<your key>
   DATABASE_URL=<Internal Database URL from 3a>
   DJANGO_ALLOWED_HOSTS=exam-prep-api.onrender.com
   CORS_ALLOWED_ORIGINS=https://exam-prep.vercel.app
   DJANGO_CSRF_TRUSTED_ORIGINS=https://exam-prep-api.onrender.com
   ```

   You don't know the frontend URL yet. Put in your best guess and fix it in
   step 6.
5. Under **Advanced**, set **Health Check Path** to `/api/health/`.
6. Create the service and wait for the first deploy. The logs show the
   migrations, then gunicorn starting.
7. Check it:

   ```bash
   curl https://exam-prep-api.onrender.com/api/health/
   # {"status":"ok","database":"ok"}
   ```

   The API docs are at `https://exam-prep-api.onrender.com/api/docs/`.

### 3c. Create an admin user (optional)

Free Render services have no shell. Instead, run `createsuperuser` on your own
machine against the database's **External Database URL**:

```bash
cd backend
DATABASE_URL="<External Database URL>" DATABASE_SSL_REQUIRE=1 \
  python manage.py createsuperuser
```

## 4. Alternative: API and database on Railway

Railway gives new accounts trial credit and then needs a paid plan, so check its
current pricing first.

1. Create a project with **New Project → Deploy from GitHub repo**.
2. In the service's settings, set **Root Directory** to `/backend`. Railway
   finds `backend/Dockerfile` and builds it.
3. Add a database with **New → Database → PostgreSQL**.
4. In the API service's **Variables**:
   - Add `DATABASE_URL` as a reference to the Postgres service's
     `DATABASE_URL` variable. In the raw editor that is
     `DATABASE_URL=${{Postgres.DATABASE_URL}}`.
   - Add the other variables from section 2.
5. Under **Settings → Networking**, click **Generate Domain**. Use that host
   name for `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`.
6. Under **Settings → Deploy**, set the healthcheck path to `/api/health/`.
7. Check it with `curl https://<your-domain>/api/health/`.

## 5. Other PostgreSQL providers

Neon and Supabase have free PostgreSQL tiers that work with any API host. Copy
the connection string into `DATABASE_URL` and set `DATABASE_SSL_REQUIRE=1`.

## 6. Frontend on Vercel or Netlify

The frontend needs one setting, **`API_URL`**. It is the API's base URL
including `/api`, for example `https://exam-prep-api.onrender.com/api`.
`npm run build` builds it into the app, so changing it later needs a redeploy.

### Vercel

1. **Add New → Project**, then import the repository.
2. Set **Root Directory** to `frontend`. `frontend/vercel.json` already sets the
   build command (`npm run build`), the output directory
   (`dist/frontend/browser`) and the rewrite that makes routes like
   `/decks/3` work on reload.
3. Under **Environment Variables**, add `API_URL` with the value above.
4. Deploy, then copy the site's URL, for example `https://exam-prep.vercel.app`.

### Netlify

1. **Add new site → Import an existing project**, then pick the repository.
2. Set **Base directory** to `frontend`. `frontend/netlify.toml` sets the build
   command, the publish directory, Node 24 and the SPA redirect.
3. Under **Site configuration → Environment variables**, add `API_URL`.
4. Deploy, then copy the site's URL, for example `https://exam-prep.netlify.app`.

### Connect the two

Set the API's `CORS_ALLOWED_ORIGINS` to the frontend's exact URL, for example
`https://exam-prep.vercel.app`, then redeploy or restart the API. List every
origin you use, comma-separated, such as a custom domain as well as the
`vercel.app` one.

Open the frontend, register an account and create a deck. If that works, the
deployment is done.

## 7. Self-hosting with Docker Compose

On your own server, `docker-compose.prod.yml` runs PostgreSQL, the API and the
frontend:

```bash
cp .env.prod.example .env.prod   # fill in the secrets and your domains
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
```

Put an HTTPS reverse proxy in front of ports 8000 (API) and 4200 (frontend),
such as Caddy or Traefik. Then set `DJANGO_SECURE_SSL_REDIRECT=1`, and set
`DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` and `API_URL` to your domains.
Back up the `postgres-data` volume, for example with `pg_dump`.

## 8. Troubleshooting

| Symptom | Likely cause |
| ------- | ------------ |
| The API won't start: `DJANGO_SECRET_KEY must be set` | `DJANGO_SECRET_KEY` is missing. |
| `400 Bad Request` from the API | The host name is not in `DJANGO_ALLOWED_HOSTS`. |
| The browser console shows CORS errors | `CORS_ALLOWED_ORIGINS` doesn't match the frontend's URL exactly (scheme, no trailing slash). |
| The frontend calls `http://localhost:8000/api` | `API_URL` wasn't set when the frontend was built. Set it and redeploy. |
| Endless redirects | The proxy doesn't send `X-Forwarded-Proto`. Fix the proxy, or set `DJANGO_SECURE_SSL_REDIRECT=0` if the proxy redirects to HTTPS itself. |
| `/api/health/` returns 503 | The database can't be reached. Check `DATABASE_URL`, and set `DATABASE_SSL_REQUIRE=1` for external URLs. |
| Data disappears after a deploy | `DATABASE_URL` is not set, so the app is using SQLite inside the container. |
| Reloading `/decks/3` gives 404 | The SPA rewrite is missing. Make sure the root/base directory is `frontend`, so `vercel.json` or `netlify.toml` is used. |

## Before you go live

Work through this list before the first real users arrive:

- `DJANGO_DEBUG` is `0`.
- `DJANGO_SECRET_KEY` is long, random and not committed anywhere.
- `DATABASE_URL` points to PostgreSQL, and backups are set up.
- `https://<api>/api/health/` returns `{"status": "ok", "database": "ok"}`.
- CORS allows only your frontend origins.
- The frontend was built with the right `API_URL`.
- `python manage.py check --deploy` reports no issues with your production
  variables (CI runs it on every push).
