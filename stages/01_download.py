import requests
import os

urls = {
    "chemicals.zip": "https://api.pharmgkb.org/v1/download/file/data/chemicals.zip",
    "clinicalAnnotations.zip": "https://api.pharmgkb.org/v1/download/file/data/clinicalAnnotations.zip",
    "genes.zip": "https://api.pharmgkb.org/v1/download/file/data/genes.zip",
    "relationships.zip": "https://api.pharmgkb.org/v1/download/file/data/relationships.zip",
    "variants.zip": "https://api.pharmgkb.org/v1/download/file/data/variants.zip"
}

os.makedirs("download", exist_ok=True)

for name, url in urls.items():
    print(f"Downloading {name} from {url}...")
    response = requests.get(url, stream=True)
    if response.status_code == 200:
        with open(f"download/{name}", "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
    else:
        print(f"Failed to download {name}: {response.status_code}")
        exit(1)
