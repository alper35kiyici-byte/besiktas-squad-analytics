import os
import requests

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATA_DIR, exist_ok=True)

URLS = {
    "superlig_2526.csv": "https://www.football-data.co.uk/mmz4281/2526/T1.csv",
    "superlig_2627.csv": "https://www.football-data.co.uk/mmz4281/2627/T1.csv",
}

def main():
    for filename, url in URLS.items():
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        out_path = os.path.join(DATA_DIR, filename)
        with open(out_path, "wb") as f:
            f.write(resp.content)
        print(f"Saved {filename} ({len(resp.content)} bytes)")

if __name__ == "__main__":
    main()
