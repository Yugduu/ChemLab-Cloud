"""Run the original ChemLab Cloud React interface inside Streamlit."""
import asyncio
import os
from pathlib import Path
from uuid import UUID

import httpx
import streamlit as st
import streamlit.components.v1 as components

from backend import workspace
from backend.main import app

st.set_page_config(page_title="ChemLab Cloud", page_icon="⚗️", layout="wide", initial_sidebar_state="collapsed")
st.markdown("""<style>
[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"] {display:none;}
.block-container {padding:0!important;max-width:none!important;}
[data-testid="stMainBlockContainer"] {padding:0!important;}
[data-testid="stMain"] {background:#0f1827;}
iframe {display:block;border:0;width:100%;}
</style>""", unsafe_allow_html=True)


@st.cache_resource
def initialize_storage():
    url = os.environ.get("DATABASE_URL")
    if not url:
        try:
            url = st.secrets.get("DATABASE_URL")
        except FileNotFoundError:
            pass
    if url:
        workspace.configure_postgres(url)
    workspace.initialize()


async def dispatch(requests, owner):
    async def owned_app(scope, receive, send):
        scope = {**scope, "state": {**scope.get("state", {}), "workspace_owner": owner}}
        await app(scope, receive, send)

    results = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=owned_app), base_url="http://chemlab") as client:
        for request in requests:
            response = await client.request(request["method"], request["path"], content=request.get("body"),
                                            headers={"Content-Type": "application/json"})
            results.append({"id": request["id"], "status": response.status_code,
                            "data": response.json() if response.content else None})
    return results


initialize_storage()
frontend = Path(__file__).parent / "streamlit_frontend"
if not (frontend / "index.html").exists():
    st.error("The React build is missing. Upload the complete streamlit_frontend folder.")
    st.stop()
render_app = components.declare_component("chemlab_react", path=str(frontend))
st.session_state.setdefault("api_results", {})
incoming = render_app(responses=list(st.session_state.api_results.values()), key="chemlab", default=None)
if incoming:
    try:
        owner = "streamlit-" + str(UUID(incoming["owner"]))
        requests = incoming["requests"]
        if not isinstance(requests, list) or len(requests) > 30:
            raise ValueError("Invalid request batch")
        new_requests = []
        for request in requests:
            UUID(request["id"])
            if not request["path"].startswith("/api/") or request["method"] not in {"GET", "POST", "PATCH", "DELETE"}:
                raise ValueError("Invalid API request")
            if request.get("body") and len(request["body"]) > 100000:
                raise ValueError("Request too large")
            if request["id"] not in st.session_state.api_results:
                new_requests.append(request)
        if new_requests:
            results = asyncio.run(dispatch(new_requests, owner))
            for result in results:
                st.session_state.api_results[result["id"]] = result
            while len(st.session_state.api_results) > 150:
                del st.session_state.api_results[next(iter(st.session_state.api_results))]
            st.rerun()
    except (KeyError, TypeError, ValueError) as error:
        st.error(f"Invalid request from the interface. Refresh the page. {error}")
