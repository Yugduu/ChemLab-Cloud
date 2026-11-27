FROM node:22-bookworm-slim AS frontend
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY index.html vite.config.js ./
COPY public ./public
COPY src ./src
RUN VITE_HOSTED_WORKSPACE=true npm run build

FROM python:3.13-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CHEMLAB_DB_PATH=/data/workspace.sqlite3 \
    CHEMLAB_CONTAINER_UID=10001
RUN groupadd --gid 10001 chemlab && useradd --uid 10001 --gid 10001 --no-create-home chemlab
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY backend ./backend
COPY --from=frontend /app/dist ./dist
EXPOSE 8080
CMD ["python", "-m", "backend.production"]
