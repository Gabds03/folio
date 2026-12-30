FROM node:22.16.0-bookworm-slim AS ui
WORKDIR /ui
COPY package*.json ./
RUN npm ci
COPY index.html main.* ./
RUN npm run build
FROM python:3.12.11-slim
WORKDIR /desk
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py schema.sql test_app.py ./
COPY --from=ui /ui/dist dist
USER 10001
CMD ["uvicorn","app:app","--host","0.0.0.0"]
