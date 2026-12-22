# Deploying exam-prep

This guide puts exam-prep online for free:

| Part     | Where      | How                                                            |
| -------- | ---------- | -------------------------------------------------------------- |
| API      | Render     | `render.yaml` Blueprint builds `backend/Dockerfile` (gunicorn) |
| Database | Neon       | Free PostgreSQL; its URL goes into `DATABASE_URL` on Render    |
| Frontend | Vercel     | `frontend/vercel.json`, the API URL set at build time          |

It takes about 15 minutes. You need a GitHub account with this repository, a
[Neon](https://neon.tech), a [Render](https://render.com) and a
[Vercel](https://vercel.com) account. All three can be created with "Sign up with
GitHub". Create the Neon database first, as in [Move to Neon](#move-to-neon), step 1,
and keep its connection string at hand.

The names below are the ones in `render.yaml`: the API is `exam-prep-api`. (Earlier
versions also created a Render database, `exam-prep-db`.) The Vercel project is called `exam-prep`. If a name
is taken, the provider adds a suffix to the URL, so always copy URLs from the
dashboards rather than typing them.

Dashboards change their wording from time to time. If a button is named slightly
differently from what is written here, look for the closest match.

> **Free tier limits:**
> - **Neon free plan:** 0.5 GB of storage; the database sleeps after 5 minutes without
>   queries and wakes up on the next one. (A Render free database would expire after
>   30 days, which is why the app moved to Neon.)
> - **Render free web service:** it sleeps after 15 minutes without traffic, and
>   the first request after that takes about a minute.
> - **Vercel's Hobby plan:** for personal, non-commercial projects.

## Step 1: API and database on Render (Blueprint)

1. Go to <https://dashboard.render.com> and log in.
2. Click **New** (top right), then **Blueprint**.
3. Under **Connect a repository**, find **exam-prep**.
   - If it isn't listed, click **Configure GitHub** / **Connect GitHub**. Give
     Render access to the `exam-prep` repository, then come back.
4. Click **Connect** next to the repository.
5. Fill in the form:
   - **Blueprint Name**: `exam-prep`
   - **Branch**: `main`
   - **Blueprint Path**: leave the default, `render.yaml`
6. Render lists what it will create: the web service **exam-prep-api** (free). It
   asks for the four values the Blueprint leaves to you. Paste these:

   | Variable | What to paste |
   | -------- | ------------- |
   | `DATABASE_URL` | The Neon connection string (direct, not pooled). |
   | `DJANGO_ALLOWED_HOSTS` | Leave it **empty**. The API's `*.onrender.com` host is allowed automatically. Only add a custom domain here, such as `api.example.com`. |
   | `CORS_ALLOWED_ORIGINS` | `https://exam-prep.vercel.app` |
   | `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://exam-prep.vercel.app` |

   You don't know the Vercel URL yet. `https://exam-prep.vercel.app` is what it
   will be if the name is free; step 3 fixes it if it differs.

   You don't paste anything else. The Blueprint does the rest:
   - It generates `DJANGO_SECRET_KEY`.
   - It sets `DJANGO_DEBUG=0`.
   - It sets the health check to `/api/health/`.
7. Click **Deploy Blueprint** (on some accounts the button says **Apply**).
8. Open the **exam-prep-api** service and click **Logs**. The first build takes a
   few minutes. The service is live when the logs show the migrations followed by
   `Listening at: http://0.0.0.0:...`, and the service shows **Live**.
   - Migrations run on every deploy when the container starts. Render's
     "pre-deploy command" needs a paid plan, so it isn't used.
9. Copy the service URL shown under the service name at the top of the page, for
   example `https://exam-prep-api.onrender.com`. Check it in a browser:
   - `https://exam-prep-api.onrender.com/api/health/` shows
     `{"status": "ok", "database": "ok"}`
   - `https://exam-prep-api.onrender.com/api/docs/` shows the API docs

## Step 2: Frontend on Vercel

1. Go to <https://vercel.com/new> (or **Add New… → Project** on the dashboard).
2. Under **Import Git Repository**, click **Import** next to **exam-prep**.
   - If it isn't listed, click **Adjust GitHub App Permissions** and give Vercel
     access to the repository.
3. On **Configure Project**:
   - **Project Name**: `exam-prep`
   - **Root Directory**: click **Edit**, choose **frontend** and click
     **Continue**. This step matters: `frontend/vercel.json` sets the build
     command (`npm run build`), the output folder (`dist/frontend/browser`), the
     fallback that makes routes such as `/decks/3` work on reload, and the cache
     headers.
   - **Framework Preset**: leave whatever Vercel picks; `vercel.json` takes
     precedence.
   - **Build and Output Settings**: leave them alone.
   - **Environment Variables**: add one:

     | Key | Value |
     | --- | ----- |
     | `API_URL` | The Render URL from step 1.9 followed by `/api`, for example `https://exam-prep-api.onrender.com/api` |

4. Click **Deploy** and wait for "Congratulations". Click **Continue to Dashboard**.
5. Copy the site's address under **Domains**, for example
   `https://exam-prep.vercel.app`.

How the API URL works:

- `API_URL` is built into the app by `npm run build` (`frontend/scripts/build.mjs`).
  If you change it later, you must redeploy the frontend.
- A build without `API_URL` calls `http://localhost:8000/api`.
- Link previews (Open Graph) use Vercel's production URL automatically. If you add
  a custom domain, also set `SITE_URL=https://your-domain` so previews use it.

## Step 3: Connect the frontend to the API

If the Vercel address from step 2.5 is exactly `https://exam-prep.vercel.app`,
skip this step. Otherwise:

1. In Render, open **exam-prep-api** and click **Environment** in the left menu.
2. Click **Edit** and set both variables to the Vercel address. Use only the
   scheme and host, with no path:
   - `CORS_ALLOWED_ORIGINS` = `https://your-project.vercel.app`
   - `DJANGO_CSRF_TRUSTED_ORIGINS` = `https://your-project.vercel.app`
3. Click **Save, rebuild, and deploy** (or **Save Changes**, then **Manual Deploy
   → Deploy latest commit**).

To allow several frontends, separate them with commas, for example a custom
domain and the `vercel.app` one.

To also allow Vercel's preview deployments, add the variable
`CORS_ALLOWED_ORIGIN_REGEXES` with this value:
`^https://exam-prep-[a-z0-9-]+\.vercel\.app$`. Preview URLs are
`exam-prep-<branch or hash>-<your account>.vercel.app`, so this allows every
deployment of this project and no one else's.

## Step 4: Add the demo account (run seed_demo once)

`seed_demo` creates the user **demo** (password **exam-prep-demo**) with three
sample decks, card progress and a study streak. Running it again resets that
account. Other users are never touched.

Free Render services have no shell. Instead, run the command on your own computer
against the database:

1. Copy the Neon connection string (Neon → your project → **Connect**, pooling off,
   **Show password**). It contains the database password, so don't paste it anywhere
   public.
2. In a terminal, from the repository, with the backend's virtualenv set up (see
   the README):

   PowerShell (Windows):

   ```powershell
   cd backend
   $env:DATABASE_URL = "<Neon connection string>"
   $env:DATABASE_SSL_REQUIRE = "1"
   .venv\Scripts\python manage.py seed_demo
   Remove-Item Env:DATABASE_URL, Env:DATABASE_SSL_REQUIRE
   ```

   bash (macOS/Linux):

   ```bash
   cd backend
   DATABASE_URL="<Neon connection string>" DATABASE_SSL_REQUIRE=1 \
     .venv/bin/python manage.py seed_demo
   ```

   It prints `Demo user "demo" is ready with 3 decks and 26 cards.`
3. Log in to the Vercel site as `demo` / `exam-prep-demo`.

On a public site, anyone can use the demo account. To use a different password,
add `--password 'something-else'`.

On a paid Render instance you can run it in the service's **Shell** tab instead:
`python manage.py seed_demo`.

### An admin user (optional)

Create one the same way, with `createsuperuser` in place of `seed_demo`. Then log
in at `https://exam-prep-api.onrender.com/admin/`.

## Step 5: Check that it all works

1. Open the Vercel site. You should see the landing page.
2. Click **Create a free account**, register, and create a deck from a few lines
   of notes.
   - The first request may take up to a minute while the free API wakes up.
3. Log out and log in as `demo` to see the sample decks and the dashboard.

## Move to Neon

Render's free database expires 30 days after it is created. Neon's free plan doesn't
expire (0.5 GB of storage; the database sleeps after 5 minutes without queries and wakes
up in well under a second). This section moves the data from **exam-prep-db** on Render
to Neon, keeping every user, password, deck, card, progress and study history, then
points the API at Neon. It takes about 15 minutes, and the app is down for a couple of
them while the data is copied.

### 1. Create the Neon database

1. Go to <https://neon.tech> and click **Sign up** (top right). **Continue with GitHub**
   is the quickest.
2. Neon asks you to create a project (or click **New project** on the projects page):
   - **Project name**: `exam-prep`
   - **Postgres version**: `17` (the same as Render's)
   - **Cloud service provider**: **AWS**
   - **Region**: **AWS Europe Central 1 (Frankfurt)**. Render runs the API in Frankfurt,
     so the database is a few milliseconds away instead of a continent.
   - Click **Create project**.
3. On the project's dashboard, click **Connect** (top right). The **Connect to your
   database** dialog opens with **Branch** `production` (or `main`), **Database**
   `neondb` and **Role** `neondb_owner`. Leave those.
4. Turn **Connection pooling** **off**, click **Show password**, and copy the connection
   string. It looks like

   ```
   postgresql://neondb_owner:<password>@ep-calm-sky-a1b2c3d4.eu-central-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require
   ```

   The host has no `-pooler` in it. Keep the string somewhere private: it contains the
   password.

**Pooled or direct?** With pooling on, the host is `ep-...-pooler...` and connections go
through PgBouncer, which lets thousands of short-lived connections (serverless
functions) share a few database connections. exam-prep doesn't need that: it runs two
gunicorn workers that keep their connections open for 10 minutes. And PgBouncer's
transaction mode gets in the way of what this move does: Django's migrations (they run
on every deploy) and `copy_database`, which reads big tables with server-side cursors.
So use the **direct** string, both for the copy and on Render. If you ever use the pooled
one, the app notices the `-pooler` host and turns server-side cursors off by itself.

### 2. Get the old database's address

In Render, open **exam-prep-db**, click **Connect** (top right), choose **External** and
copy the **External Database URL** (it ends in `.render.com/examprep`). Add
`?sslmode=require` to the end: Render only accepts encrypted connections from outside.

### 3. Stop the API while copying

So that nobody writes to the old database during the copy: open **exam-prep-api** in
Render, go to **Settings**, scroll to the bottom and click **Suspend Web Service**
(confirm). The site shows errors until you resume it in step 5.

### 4. Copy the data (Windows PowerShell)

From the repository, with the backend's virtualenv set up as for local development
(see the README):

```powershell
cd backend
$old = "postgresql://examprep:<password>@<host>.frankfurt-postgres.render.com/examprep?sslmode=require"
$new = "postgresql://neondb_owner:<password>@ep-<name>.eu-central-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

# What would be copied, without writing anything:
.venv\Scripts\python manage.py copy_database --from $old --to $new --dry-run

# Migrate Neon and copy everything (ids and password hashes stay the same):
.venv\Scripts\python manage.py copy_database --from $old --to $new

# Compare both sides: the row counts must match, and migrations must be applied.
.venv\Scripts\python manage.py check_database --url $old
.venv\Scripts\python manage.py check_database --url $new

Remove-Variable old, new
```

Keep the double quotes around the URLs: the `&` in Neon's string means something else
to PowerShell without them. `copy_database` refuses to write into a database that already
has data; if a first attempt stopped halfway, run it again with `--force`, which
replaces what is in Neon (never what is in Render).

### 5. Point the API at Neon

1. In Render, open **exam-prep-api** → **Environment**.
2. Next to `DATABASE_URL`, click **Edit** (the pencil), paste the **Neon** string from
   step 1 and click **Save, rebuild, and deploy** (on some accounts **Save changes**,
   then **Manual Deploy → Deploy latest commit**).
3. Go to **Settings** and click **Resume Web Service**.
4. When the service shows **Live**, open `https://<your-api>.onrender.com/api/health/`.
   It should say `{"status": "ok", "database": "ok"}`. Log in on the site and check that
   your decks are there.

`render.yaml` leaves `DATABASE_URL` to you (`sync: false`), so Blueprint syncs don't
overwrite it. Removing the database from `render.yaml` doesn't delete **exam-prep-db**;
it stays until it expires or you delete it. If a Blueprint sync ever leaves `DATABASE_URL`
empty or still pointing at the old database, `/api/health/` shows it; set it again as in
this step.

### Rolling back

Until you delete **exam-prep-db**, going back is one setting: in **exam-prep-api** →
**Environment**, set `DATABASE_URL` back to the old database's **Internal Database URL**
(**exam-prep-db** → **Connect** → **Internal**) and save. Anything written while the app
used Neon stays only in Neon; to keep it, copy it back the other way with `--force`
before switching (`--from $new --to $old --force`, with the API suspended).

Once everything has worked on Neon for a few days, delete **exam-prep-db** in Render
(**Settings → Delete Database**), or let it expire.

## Environment variables

`backend/.env.example` describes every backend variable. These are the ones that
matter for this deployment:

| Variable | Where | Set by | Notes |
| -------- | ----- | ------ | ----- |
| `DJANGO_SECRET_KEY` | Render | Blueprint (generated) | The app refuses to start without it when `DJANGO_DEBUG=0`. |
| `DATABASE_URL` | Render | you | The Neon connection string (direct, not pooled), see [Move to Neon](#move-to-neon). |
| `DJANGO_DEBUG` | Render | Blueprint (`0`) | Never `1` in production. |
| `DJANGO_MIGRATE_ON_START` | Render | Blueprint (`1`) | Migrations run when the container starts. |
| `WEB_CONCURRENCY` | Render | Blueprint (`2`) | gunicorn workers. |
| `DJANGO_ALLOWED_HOSTS` | Render | you (optional) | Extra host names, such as a custom domain. `RENDER_EXTERNAL_HOSTNAME` is always allowed. |
| `CORS_ALLOWED_ORIGINS` | Render | you | The Vercel site, e.g. `https://exam-prep.vercel.app`. A trailing slash is ignored. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Render | you | The same address. The API itself uses JWTs, not cookies, so this only matters for cookie-based forms. |
| `CORS_ALLOWED_ORIGIN_REGEXES` | Render | you (optional) | For Vercel preview deployments, see step 3. |
| `DJANGO_SECURE_HSTS_SECONDS` | Render | you (optional) | 30 days by default; raise it to `31536000` once HTTPS works. |
| `API_URL` | Vercel | you | The API's base URL including `/api`. Read at build time. |
| `SITE_URL` | Vercel | you (optional) | Only with a custom domain, for link previews. |

## Troubleshooting

| Symptom | Likely cause |
| ------- | ------------ |
| The Blueprint deploy fails on the health check | Look at the service's **Logs**. A `DJANGO_SECRET_KEY must be set` error means the variable is missing. A `400` on `/api/health/` means the request came in on a host that isn't allowed: add it to `DJANGO_ALLOWED_HOSTS`. |
| The browser console shows a CORS error | `CORS_ALLOWED_ORIGINS` on Render doesn't match the address in the browser bar. Fix it as in step 3. |
| The frontend calls `http://localhost:8000/api` | `API_URL` wasn't set on Vercel when it built. Add it, then **Deployments → ⋯ → Redeploy**. |
| Login takes a long time and then works | The free API was asleep. This is normal on the free plan. |
| Reloading `/decks/3` gives Vercel's 404 page | The Root Directory isn't `frontend`, so `vercel.json` wasn't used. Fix it under **Settings → Build and Deployment**, then redeploy. |
| `/api/health/` returns 503 | The database can't be reached. Check `DATABASE_URL` on Render and that the Neon project exists. A Render database may have expired (free plan, 30 days). |
| `seed_demo` or `copy_database` can't connect from your computer | Use Neon's string with its `?sslmode=require` (for a Render database, the **External** URL plus `?sslmode=require`). Run `manage.py check_database --url "<url>"` to see what is wrong. |

## Other ways to deploy

### Without the Blueprint (Render, by hand)

1. Click **New → Postgres** and create the database.
2. Click **New → Web Service** and pick the repository. Set **Language** to
   **Docker**, **Root Directory** to `backend` and **Health Check Path** to
   `/api/health/`.
3. Add the variables from the table above. For `DATABASE_URL`, paste the
   database's **Internal Database URL**.

### Railway

1. Click **New Project → Deploy from GitHub repo** and set **Root Directory** to
   `/backend`.
2. Add **New → Database → PostgreSQL**, and set
   `DATABASE_URL=${{Postgres.DATABASE_URL}}` on the API.
3. Click **Generate Domain** and put that host in `DJANGO_ALLOWED_HOSTS`.
4. Set the healthcheck path to `/api/health/`.

Railway has trial credit, then needs a paid plan.

### Netlify instead of Vercel

Set **Base directory** to `frontend`; `frontend/netlify.toml` covers the rest.
Add `API_URL` under **Site configuration → Environment variables**.

### Neon or Supabase for the database

Copy their connection string into `DATABASE_URL` (see [Move to Neon](#move-to-neon)).
If the string has no `sslmode` in it, also set `DATABASE_SSL_REQUIRE=1`.

### Your own server

`docker-compose.prod.yml` runs PostgreSQL, the API and the frontend. Put an HTTPS
proxy such as Caddy in front of it.

```bash
cp .env.prod.example .env.prod   # fill in the secrets and your domains
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml exec backend python manage.py seed_demo
```

## Before you go live

- `https://<api>/api/health/` returns `{"status": "ok", "database": "ok"}`.
- `DJANGO_DEBUG` is `0`, and `DJANGO_SECRET_KEY` is random and not committed
  anywhere.
- CORS allows only your frontend addresses.
- The frontend was built with the right `API_URL`.
- You know when the free database expires, and you have a backup plan, such as
  `pg_dump` with the External Database URL.
- `python manage.py check --deploy` reports no issues with your production
  variables. CI runs it on every push.
