import os, json, requests, sys
from pathlib import Path

def prompt_file() -> Path:
    while True:
        p = input("Enter the path to the file to upload: ").strip().strip('"').strip("'")
        if not p:
            print("Please enter a file path.")
            continue
        path = Path(p).expanduser().resolve()
        if path.is_file():
            return path
        print("That path isn't a file. Try again.")

def prompt_token() -> str:
    token = os.getenv("6XCHDLRWFbAymzg4dkSTuaLerE3ocL3J", "").strip()
    if token:
        use_env = input(f"Use GOFILE_TOKEN from environment ({token[:6]}…)? [Y/n]: ").strip().lower()
        if use_env in ("", "y", "yes"):
            return token
    # ask user
    while True:
        token = input("Enter your GoFile API token (required for direct link): ").strip()
        if token:
            return token
        print("Token is required to create a direct (auto-download) link.")

def upload_file(path: Path, token: str, folder_id: str | None = None) -> dict:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    with path.open("rb") as f:
        resp = requests.post(
            "https://upload.gofile.io/uploadfile",
            files={"file": (path.name, f)},
            data=({"folderId": folder_id} if folder_id else {}),
            headers=headers,
            timeout=180
        )
    try:
        data = resp.json()
    except Exception:
        raise RuntimeError(f"Unexpected response: {resp.status_code} {resp.text[:500]}")
    if data.get("status") != "ok":
        raise RuntimeError(f"Upload failed: {json.dumps(data, indent=2)}")
    return data

def extract_content_id(upload_json: dict) -> str:
    d = upload_json.get("data", {})
    # try common shapes
    for key in ("contentId", "fileId", "id"):
        if isinstance(d, dict) and key in d:
            return d[key]
    if "file" in d and isinstance(d["file"], dict):
        for key in ("contentId", "id"):
            if key in d["file"]:
                return d["file"][key]
    if "contents" in d and isinstance(d["contents"], list) and d["contents"]:
        first = d["contents"][0]
        for key in ("contentId", "id"):
            if key in first:
                return first[key]
    raise KeyError("Could not find contentId in upload response.\n" + json.dumps(upload_json, indent=2))

def create_direct_link(content_id: str, token: str) -> str:
    r = requests.post(
        f"https://api.gofile.io/contents/{content_id}/directlinks",
        headers={"Authorization": f"Bearer {token}"},
        json={},
        timeout=60
    )
    try:
        data = r.json()
    except Exception:
        raise RuntimeError(f"Unexpected response: {r.status_code} {r.text[:500]}")
    if data.get("status") != "ok":
        raise RuntimeError("Direct link error: " + json.dumps(data, indent=2))
    return data["data"]["url"]

def main():
    try:
        file_path = prompt_file()
        token = prompt_token()
        # optional: ask for folder
        folder_id = input("Optional: GoFile folderId to upload into (press Enter to skip): ").strip() or None

        print(f"\nUploading: {file_path}")
        up = upload_file(file_path, token, folder_id)
        print("Upload OK.")
        content_id = extract_content_id(up)
        print(f"contentId: {content_id}")

        print("Creating auto-download direct link…")
        direct_url = create_direct_link(content_id, token)
        print("\nAUTO-DOWNLOAD URL:")
        print(direct_url)

        # nice to also show the normal page link if present
        page = None
        for k in ("downloadPage", "page", "link"):
            if k in up.get("data", {}):
                page = up["data"][k]
                break
        if page:
            print("\n(Download page):")
            print(page)

    except KeyboardInterrupt:
        print("\nCancelled.")
    except Exception as e:
        print("\nError:", e)
        sys.exit(1)

if __name__ == "__main__":
    main()


def upload(path, folder_id=None):
    headers = {"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}
    with open(path, "rb") as f:
        r = requests.post(
            "https://upload.gofile.io/uploadfile",
            files={"file": f},
            data=({"folderId": folder_id} if folder_id else {}),
            headers=headers,
            timeout=120
        )
    up = r.json()
    print("RAW UPLOAD JSON:\n", json.dumps(up, indent=2))  # keep for debugging
    if up.get("status") != "ok":
        raise RuntimeError(up)

    data = up.get("data", {})
    # Try several known shapes
    if isinstance(data, dict) and "contentId" in data:
        return data["contentId"]
    if "fileId" in data:
        return data["fileId"]
    if "id" in data:
        return data["id"]
    if "contents" in data and isinstance(data["contents"], list) and data["contents"]:
        # older shape
        return data["contents"][0].get("contentId") or data["contents"][0].get("id")
    # Sometimes file info is nested under "file"
    if "file" in data and isinstance(data["file"], dict):
        return data["file"].get("contentId") or data["file"].get("id")

    raise KeyError("Could not find a contentId in upload response")

def make_direct_link(content_id):
    if not TOKEN:
        raise RuntimeError("Direct link creation requires an API token.")
    r = requests.post(
        f"https://api.gofile.io/contents/{content_id}/directlinks",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={},  # add expireTime/sourceIpsAllowed/domainsAllowed/auth if you want
        timeout=60
    )
    resp = r.json()
    print("RAW DIRECTLINK JSON:\n", json.dumps(resp, indent=2))
    if resp.get("status") != "ok":
        raise RuntimeError(resp)
    # API returns the URL and an id for management; prefer "url"
    return resp["data"]["url"]

if __name__ == "__main__":
    content_id = upload("path/to/your/file.zip")  # change path
    direct_url = make_direct_link(content_id)
    print("AUTO-DOWNLOAD URL:", direct_url)

