# PortMapper

## What is this project?

When you work on several projects at once, it is easy to forget which app is running on which port. PortMapper shows every port in use on your computer, and which project or application is using it.

You can use it as a web dashboard or as a terminal command called `ports`. With either one you can:

- see each project's frontend, backend and database together
- see Docker containers, databases and desktop apps that use a port
- open a port in the browser
- stop what is using a port, and start it again later from the history

It is built for macOS, Windows and Linux, and needs no setup in your projects.

## Architecture

```
  Browser                         Terminal
  React dashboard                 "ports" command
        |                               |
        | /api requests                 | direct calls
        v                               |
  FastAPI routes                        |
        |                               |
        +---------------+---------------+
                        v
                    Services
      scanning | projects | control | integrations
                        |
                        v
  Operating system (psutil), Docker, macOS launchd
```

The dashboard and the terminal command share the same services, so they give the same results. The `ports` command does not need the backend to be running.

| Part | Built with |
|---|---|
| Backend and `ports` command | Python, FastAPI, psutil |
| Dashboard | React, Vite, TypeScript |
| Storage | No database. Ports are read live, and the history is a JSON file in `~/.portmapper`. |


### API routes

They are defined in `backend/app/routers/ports.py`. While the backend is running, you can also browse them at http://localhost:7077/docs.

| Route | What it does |
|---|---|
| `GET /api/ports` | Lists the ports in use and what you stopped |
| `GET /api/session` | Gives the dashboard the token it needs for the routes below |
| `POST /api/stop` | Stops what is using a port |
| `POST /api/history/{record_id}/start` | Starts something you stopped |
| `DELETE /api/history/{record_id}` | Removes an entry from the history |

## How it works

1. **Find the ports.** psutil lists the listening TCP ports and open UDP ports, with the process behind each one.
2. **Name the owner.** PortMapper takes the folder the process runs in and looks upwards for a project file such as `package.json`, `pyproject.toml` or `.git`. If it is not a project, you see the application's name. Container names come from `docker ps`.
3. **Group the results.** The parts of one project are shown together. Everything else is listed under Docker, databases and services, apps, or system.
4. **Keep it current.** The dashboard refreshes every 3 seconds while its tab is visible.
5. **Stop safely.** Before stopping anything, PortMapper checks that the same process is still on that port. It then asks the process to close, and offers a force stop if it is still running after 5 seconds.
6. **Start again.** When you stop something, PortMapper saves how it was started, so the history can run it again in the same folder. Entries disappear from the history once they are running again.

## How to run

You need [uv](https://docs.astral.sh/uv/) and Node.js 20.19+ or 22.12+. The commands are the same on every system.

**1. Start the backend** in one terminal:

```sh
cd backend
uv run uvicorn app.main:app --reload --port 7077
```

The first run also installs the Python packages. Keep port 7077, because the frontend sends its requests there.

**2. Start the frontend** in a second terminal:

```sh
cd frontend
npm install
npm run dev
```

**3. Open** http://localhost:5173.

### The `ports` command

Run these from `backend` with `uv run` in front, for example `uv run ports 3000`.

| Command | What it does |
|---|---|
| `ports` | List every port in use |
| `ports --projects` | List only your projects |
| `ports 3000` | Show what is using port 3000 |
| `ports open 3000` | Open port 3000 in the browser |
| `ports stop 3000` | Stop what is using port 3000 (asks first) |
| `ports stop 3000 5173 -y` | Stop several ports without asking |
| `ports history` | List what you stopped |
| `ports start 3000` | Start what you stopped on port 3000 |
| `ports ui` | Open the dashboard with one command instead of two servers (first run `npm install` and `npm run build` in `frontend`) |
| `ports --json` | Print JSON |

To use `ports` from any folder without `uv run`, first run `uv sync` in `backend`, then:

- **macOS and Linux:** from `backend`, run `ln -s "$(pwd)/.venv/bin/ports" ~/.local/bin/ports`. The folder `~/.local/bin` must exist and be in your `PATH`.
- **Windows:** add the full path of `backend\.venv\Scripts` to your `PATH`.

### Tests

```sh
cd backend
uv run pytest
```

## Good to know

**Projects**

- **Names** come from `package.json` or `pyproject.toml`, otherwise from the folder.
- **Parts are grouped together** when they are in the same Git repository, in folders such as `shop/frontend` and `shop/backend`, in neighbours such as `shop-frontend` and `shop-backend`, or in the project's Docker Compose file.

**Stopping and starting**

- **Only the operating system is protected.** Everything else can be stopped, including apps and PortMapper itself.
- **The history only covers what you stop with PortMapper**, not servers that close on their own. Desktop apps are listed but cannot be started from it, and PortMapper's own backend is not listed.
- **Servers started from the history run in the background.** Their output goes to `~/.portmapper/<port>.log`.
- **Few terminal variables are saved.** The history keeps a short list, such as `PATH` and `PORT`, because others can contain passwords. A server that needs other variables may not start from the history, but `.env` files still work.
- **Homebrew services** such as PostgreSQL are stopped as a service, because macOS restarts them if only the process is closed.

**Privacy and security**

- **PortMapper is only reachable from your own computer** when you run it as shown above. Other websites cannot use it to stop your programs.

**Differences between systems**

- **Testing so far:** PortMapper has mainly been used on macOS. The automated tests also pass on Linux and Windows, but it has not had everyday use there yet.
- **Other users' ports, without admin rights:** macOS leaves them out, Linux lists them as "Unknown", and Windows should show most of them.
- **On Windows, stopping is immediate.** Windows has no general way to ask a process to close first.
- **Servers inside WSL** appear in Windows as `wslrelay`. Run PortMapper inside WSL to see their project names.

**What is not listed**

- **Outgoing connections**, such as browser tabs, because they do not block a port.
