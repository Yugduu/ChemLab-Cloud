# ChemLab Cloud

ChemLab Cloud is a local chemistry workspace. It combines a virtual lab, an interactive molecule catalog, five chemistry calculators, an equation balancer, and a research notebook. The dashboard shows your latest activity and offers clearly labeled suggestions when you first start.

## Run locally

Use Python 3.11–3.13 and Node.js 22.12 or later on an LTS release. The app was developed with Python 3.13 and Node.js 24. [Vite prerequisites](https://vite.dev/guide/)

From the project folder on Windows, install the dependencies and start the API in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

In a second PowerShell window, from the same folder, start the frontend.

```powershell
npm.cmd ci
npm.cmd run dev
```

On macOS or Linux, use `python3 -m venv .venv`, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python` in the remaining Python commands, and use `npm` in place of `npm.cmd`.

Open [ChemLab Cloud](http://localhost:5173). The [interactive API documentation](http://127.0.0.1:8000/docs) is available while the backend runs. If port 5173 is busy, Vite prints the available address. Keep the API on port 8000 so Vite can proxy `/api` requests.

To verify a production frontend build, run `npm run build` or `npm.cmd run build` on Windows. Use `npm run preview` with the API running to try that build locally.

## Deploy with Streamlit Community Cloud

Streamlit hosts the original React interface in a custom component. Its API requests are passed to the existing FastAPI application within the Python process. Run it locally with `python -m streamlit run streamlit_app.py` after installing `requirements.txt`. The sidebar, search, themes, simulations, molecular viewer, calculators and notebook use the same React components as the local website.

Push `streamlit_app.py`, `requirements.txt`, the complete `backend` directory and the prebuilt `streamlit_frontend` directory to GitHub. At https://share.streamlit.io choose Create app, select your repository and its branch, set Main file path to `streamlit_app.py`, select Python 3.13 in Advanced settings, and deploy. Streamlit supplies a new `streamlit.app` address.

The notebook is isolated by a random identifier stored in each browser. Without `DATABASE_URL`, notebooks use the server's SQLite database and may reset when the cloud server is replaced. For durable storage, set a managed Postgres `DATABASE_URL` in Streamlit secrets. Do not commit secrets to GitHub.

To rebuild the component on Windows after changing React source, set `$env:VITE_STREAMLIT='true'`, run `npm.cmd run build -- --base ./ --outDir streamlit_frontend`, then clear the variable with `Remove-Item Env:VITE_STREAMLIT`. Upload the complete rebuilt directory.

## Deploy the container

The `Dockerfile` builds the React frontend and serves it together with FastAPI. Use one container replica, route HTTPS traffic to the service, and attach a persistent disk at `/data`. The app reads the host’s `PORT` variable and defaults to `8080`. Set the host’s health check path to `/api/health`. Mount a fresh volume to start with an empty hosted notebook database. [Railway Dockerfile docs](https://docs.railway.com/builds/dockerfiles) · [Railway volumes](https://docs.railway.com/volumes)

To try the container on a machine with Docker, run these commands from the project folder and open [localhost:8080](http://localhost:8080).

```sh
docker build -t chemlab-cloud .
docker run --rm -p 127.0.0.1:8080:8080 -v chemlab-data:/data chemlab-cloud
```

Hosted notebooks and recent activity are private to the browser that created them. The app uses a secure cookie to recognize that browser. Clearing site cookies or switching browsers opens a fresh notebook. The local development database is separate from the deployed database.

### Run the frontend and API on Vercel

Deploy this repository with the Vite framework preset. In the Vercel project, connect a managed Postgres database through the Marketplace (for example, Neon), and make its pooled connection string available to the API as `DATABASE_URL`. Select Production and any Preview environments you plan to deploy. The API creates its own tables in an empty database. Keep the connection string in Vercel's environment settings.

Leave `CHEMLAB_API_ORIGIN` unset. The root `vercel.mjs` forwards chemistry requests to the Python function and serves the React app for direct links. After deploying, verify `/api/health` and `/lab`, run a simulation, and save and reload a notebook entry. Local SQLite data is separate from the Vercel database.

### Use Vercel with an existing Docker backend

Deploy the Docker service above with a persistent disk first. Confirm that the backend's public HTTPS `/api/health` returns `{"status":"ok"}`. In the Vercel project settings, set `CHEMLAB_API_ORIGIN` to that service's HTTPS origin, without `/api` or another path, and deploy this repository with the Vite framework preset.

The root `vercel.mjs` sends `/api/*` to the Docker service and serves the React app for direct links to pages like `/lab`. API requests stay on the Vercel site from the browser's perspective, so the notebook cookie is scoped to that site. Keep the API backend on a different hostname from the Vercel frontend. After deployment, verify `/api/health` and `/lab` on the Vercel domain, run a simulation, and save and reload a notebook entry.

## Modules and models

- **Virtual Lab** uses ideal strong acid–strong base titration at 25 °C, conservation of solute during dilution, and an irreversible first-order rate law. The forms give the assumptions for each educational simulation. Pandas orders and deduplicates the numerical series before Recharts plots it.
- **Molecular Explorer** includes Water, Glucose, Caffeine, Ethanol, Methane, Benzene, and Acetic acid. Native RDKit calculates properties, detects a small set of structural motifs, draws 2D structures, and generates representative 3D conformers with ETKDG. 3Dmol.js displays the models with drag, zoom, and reset controls. [RDKit guide](https://www.rdkit.org/docs/GettingStartedInPython.html) · [3Dmol.js viewer documentation](https://www.3dmol.org/doc/GLViewer.html) · [β-D-glucose record](https://pubchem.ncbi.nlm.nih.gov/compound/64689)
- **Chemical Calculator** handles molar mass, molarity, dilution, mass-percent composition, and moles. Its formula parser accepts case-sensitive symbols, nested parentheses or brackets, Unicode subscripts, and hydrate dots. Formula calculations use abridged standard atomic weights. Elements without standard weights require an isotope-specific calculation outside the current calculator. [CIAAW atomic-weight table](https://ciaaw.org/abridged-atomic-weights.htm)
- **Reaction Explorer** solves conservation of atoms with exact rational arithmetic and displays the smallest positive whole-number coefficients for a unique balance. Enter neutral formulas on both sides. Optional state annotations such as `(aq)` are ignored by the solver. The library supplies classifications and explanations for five educational equations. Custom equations get an atom balance, with reaction identity and feasibility left unspecified.
- **Research Workspace** stores experiment inputs, outputs, and chart points alongside molecule records, observations, and standalone notes. The default database is `~/.chemlab-cloud/workspace.sqlite3`. To use another location, set `CHEMLAB_DB_PATH` to a writable database file before starting the API. Research is local to that database. The theme preference is local to the browser.

### Molecular viewer compatibility

If the server cannot load native RDKit, it logs a warning and serves bundled reference records for the seven molecules. Their molecular weights, SMARTS matches, and 2D drawings were generated using the official RDKit JavaScript distribution. The fallback 3D conformers come from PubChem and are labeled with their compound IDs in the viewer. No network request is needed to open the bundled models. If the browser lacks WebGL, the 2D view remains available. [RDKit JavaScript](https://www.rdkitjs.com/) · [PubChem 3D conformers](https://pubchem.ncbi.nlm.nih.gov/docs/3d-structure-viewer)

## Code layout

`src/pages` contains the React screens. `src/components` holds the shared forms, molecular view, and charts. `src/styles.css` defines the Tailwind-based layout and color tokens for both themes.

`backend/main.py` defines the FastAPI routes. `backend/formulas.py`, `calculators.py`, `molecules.py`, `simulations.py`, and `reactions.py` cover chemistry and validation. `backend/workspace.py` handles SQLite. `backend/data` contains the atomic-weight table and molecular fallback records.

## Dashboard illustration

The decorative banner at `public/hero-molecule.webp` was made with the built-in image generation tool.

<details>
<summary>Image prompt</summary>

Create a premium scientific editorial hero illustration for the right half of a wide chemistry dashboard banner. A single oversized sculptural ball-and-stick molecular model, glossy translucent cobalt blue glass spheres joined by polished blue cylindrical bonds, several smaller pale ice-blue terminal atoms, angled diagonally for depth. The main cluster fills the center-right, the model clearly legible at small scale, with dramatic blue rim lighting, clean realistic reflections, crisp contours and dimensional shading. A few very subtle out-of-focus molecules sit deep behind it. Background is seamless very dark midnight navy (#101d39), brighter royal-blue haze at far right. The left quarter should smoothly fade to almost solid midnight navy so the image merges with a UI banner. Quiet, sophisticated computational chemistry journal art. Wide landscape crop, model fully in frame with a little surrounding air, do not place anything noteworthy on the far left. No text, no letters, no numbers, no logo, no labels, no overlays.

</details>
