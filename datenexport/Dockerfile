FROM python:3.13-alpine
RUN apk add --no-cache tzdata
WORKDIR /app
COPY icon.png logo.png server.py index.html ui.js ./
CMD ["python", "-u", "server.py"]
