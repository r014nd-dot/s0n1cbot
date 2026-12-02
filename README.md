# 🤖 s0n1cb0t

## 🌟 Features

- Manage your **SonicBit** seedbox from Telegram: add magnets/torrent files, track and cancel downloads, browse, delete and stream files
- **Multiple account support** for separate accounts.
- **Sensitive data encrypted** at rest for enhanced security.

## 🚀 Quick Start (Manual setup)

### 1. Setup

Clone the repository:

```bash
git clone https://github.com/r014nd-dot/s0n1cbot.git
cd s0n1cbot
```


### 2. Configuration

Copy the sample config and fill in your credentials:

```bash
cp .env.example .env
# Edit .env and fill in your credentials
```

---

## 🐳 Docker Deployment

### 1. Build the Image

#### SQLite

```bash
docker build -t s0n1cbot .
```

### OR

#### PostgreSQL

```bash
docker build --build-arg DATABASE_TYPE=postgres -t s0n1cbot .
```

### 2. Run the Container

Mount a volume to persist the database:

```bash
docker run --env-file .env -v $(pwd)/data:/app/data s0n1cbot
```

---

## 📜 License

Distributed under the **MIT License**. See `LICENSE` for more information.
