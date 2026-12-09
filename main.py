
import os
import re
import uuid
import shutil
import tempfile
from urllib.parse import urlparse

import yt_dlp
import uvicorn

from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from starlette.background import BackgroundTask

app = FastAPI()
jobs = {}

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TikGrab</title>
<link rel="icon" type="image/png" href="/favicon.png">
<style>
* { box-sizing: border-box; }

body {
    margin: 0;
    min-height: 100vh;
    background: #fafafa;
    color: #171717;
    font-family: Arial, sans-serif;
    display: flex;
    justify-content: center;
    align-items: flex-start;
}

main {
    width: 100%;
    max-width: 480px;
    padding: 35px 22px;
}

h1 {
    text-align: center;
    font-size: 36px;
    letter-spacing: -1.5px;
    margin: 20px 0 8px;
}

.subtitle {
    text-align: center;
    color: #777;
    font-size: 14px;
    margin-bottom: 32px;
}

input[type=url] {
    width: 100%;
    padding: 16px;
    border: 1px solid #ddd;
    border-radius: 8px;
    font-size: 14px;
    background: white;
    outline: none;
}

input:focus { border-color: #777; }

button, .download {
    display: block;
    width: 100%;
    padding: 15px;
    border: 0;
    border-radius: 8px;
    background: #171717;
    color: white;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
    text-align: center;
    text-decoration: none;
}

button { margin-top: 12px; }
button:disabled { opacity: .5; cursor: wait; }

#results { margin-top: 28px; }

.option {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 15px;
    border: 1px solid #e5e5e5;
    border-radius: 8px;
    background: white;
    margin-bottom: 9px;
    cursor: pointer;
}

.option.selected {
    border-color: #171717;
}

.option input { accent-color: #171717; }

.option-info { flex: 1; }

.option-title {
    font-size: 14px;
    font-weight: 600;
}

.option-meta {
    color: #777;
    font-size: 12px;
    margin-top: 5px;
}

.recommendation {
    color: #666;
    font-size: 12px;
    margin-top: 6px;
    line-height: 1.5;
}

#preview {
    display: none;
    margin-top: 25px;
}

#preview h3 {
    font-size: 15px;
    margin-bottom: 12px;
}

video {
    width: 100%;
    max-height: 520px;
    background: #111;
    border-radius: 8px;
}

.download { margin-top: 14px; }

#status {
    text-align: center;
    color: #777;
    font-size: 13px;
    margin-top: 18px;
    line-height: 1.5;
}

.error { color: #c0392b !important; }
</style>
</head>
<body>
<main>
    <h1>tikgrab</h1>
    <div class="subtitle">Simple TikTok video downloader</div>

    <form id="form">
        <input
            id="url"
            type="url"
            placeholder="Paste TikTok video URL..."
            required
        >
        <button id="find" type="submit">Find video options</button>
    </form>

    <section id="results"></section>

    <section id="preview">
        <h3>Preview</h3>
        <video id="player" controls playsinline></video>
        <a id="download" class="download">Download video</a>
    </section>

    <div id="status"></div>
</main>

<script>
const form = document.getElementById("form");
const results = document.getElementById("results");
const status = document.getElementById("status");
const findButton = document.getElementById("find");
const preview = document.getElementById("preview");
const player = document.getElementById("player");
const download = document.getElementById("download");

let currentURL = "";
let currentJob = null;

function message(text, error = false) {
    status.textContent = text;
    status.className = error ? "error" : "";
}

function resetPreview() {
    player.pause();
    player.removeAttribute("src");
    player.load();
    preview.style.display = "none";
    currentJob = null;
}

form.addEventListener("submit", async (e) => {
    e.preventDefault();

    currentURL = document.getElementById("url").value.trim();
    results.innerHTML = "";
    resetPreview();

    findButton.disabled = true;
    findButton.textContent = "Finding options...";
    message("Checking available playback formats...");

    try {
        const response = await fetch("/formats", {
            method: "POST",
            headers: {"Content-Type": "application/x-www-form-urlencoded"},
            body: new URLSearchParams({url: currentURL})
        });

        const data = await response.json();

        if (!response.ok) throw new Error(data.detail);

        if (!data.formats.length) {
            throw new Error("No supported playback formats found.");
        }

        results.innerHTML = data.formats.map((f, i) => `
            <label class="option ${i === 0 ? "selected" : ""}">
                <input type="radio" name="format"
                    value="${f.id}" ${i === 0 ? "checked" : ""}>
                <div class="option-info">
                    <div class="option-title">
                        ${f.resolution} · ${f.codec}
                    </div>
                    <div class="option-meta">
                        ${f.size} · ${f.bitrate}
                    </div>
                    ${i === 0 ? `
                        <div class="recommendation">
                            Most likely to offer the highest available quality.
                        </div>` : ""}
                </div>
            </label>
        `).join("");

        results.querySelectorAll(".option").forEach(option => {
            option.addEventListener("click", () => {
                results.querySelectorAll(".option")
                    .forEach(el => el.classList.remove("selected"));
                option.classList.add("selected");
                const radio = option.querySelector("input");
                radio.checked = true;
                prepareVideo(radio.value);
            });
        });

        message("Select a format to prepare its preview.");
        prepareVideo(data.formats[0].id);

    } catch (error) {
        message(error.message || "Something went wrong.", true);
    } finally {
        findButton.disabled = false;
        findButton.textContent = "Find video options";
    }
});

async function prepareVideo(formatId) {
    resetPreview();
    message("Preparing preview...");

    try {
        const response = await fetch("/prepare", {
            method: "POST",
            headers: {"Content-Type": "application/x-www-form-urlencoded"},
            body: new URLSearchParams({
                url: currentURL,
                format_id: formatId
            })
        });

        const data = await response.json();

        if (!response.ok) throw new Error(data.detail);

        currentJob = data.job_id;
        player.src = "/file/" + currentJob;
        download.href = "/download/" + currentJob;
        preview.style.display = "block";

        message("Preview ready.");

    } catch (error) {
        message(error.message || "Could not prepare video.", true);
    }
}
</script>
</body>
</html>
"""


def validate_url(url):
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()

    if (
        parsed.scheme != "https"
        or not (
            host == "tiktok.com"
            or host.endswith(".tiktok.com")
        )
    ):
        raise HTTPException(
            status_code=400,
            detail="Please enter a valid TikTok URL."
        )

    return url.strip()


def get_options(url):
    options = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
        "socket_timeout": 30,
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        info = ydl.extract_info(url, download=False)

    formats = []

    for f in info.get("formats", []):
        fid = f.get("format_id", "")

        # Only direct playback candidates
        if not (
            fid.startswith("h264_")
            or fid.startswith("bytevc1_")
        ):
            continue

        if f.get("vcodec") in (None, "none"):
            continue

        height = f.get("height") or 0
        width = f.get("width") or 0
        bitrate = f.get("tbr") or 0

        formats.append({
            "id": fid,
            "height": height,
            "bitrate": bitrate,
            "width": width,
            "resolution": (
                f"{width}x{height}" if width and height
                else "Unknown resolution"
            ),
            "codec": (
                "H.265" if fid.startswith("bytevc1_")
                else "H.264"
            ),
            "size": (
                f"{f['filesize'] / 1024 / 1024:.2f} MB"
                if f.get("filesize")
                else "Size unknown"
            ),
            "bitrate_label": bitrate,
        })

    # Highest resolution first, then bitrate
    formats.sort(
        key=lambda f: (f["height"], f["bitrate"]),
        reverse=True
    )

    for f in formats:
        f["bitrate"] = (
            f"{f['bitrate_label']:.0f} kbps"
            if f["bitrate_label"]
            else "Bitrate unknown"
        )

    # Remove duplicate format IDs
    unique = {}
    for f in formats:
        unique[f["id"]] = f

    return info, list(unique.values())


@app.get("/favicon.png", include_in_schema=False)
def favicon():
    return FileResponse(os.path.join(os.path.dirname(__file__), "tikgrab.png"), media_type="image/png")


@app.get("/", response_class=HTMLResponse)
def homepage():
    return HTML


@app.post("/formats")
def formats(url: str = Form(...)):
    url = validate_url(url)

    try:
        _, available = get_options(url)
        return {"formats": available}

    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.post("/prepare")
def prepare(url: str = Form(...), format_id: str = Form(...)):
    url = validate_url(url)

    # Only accept a format ID returned by our extractor
    if not re.fullmatch(r"(h264_|bytevc1_)[A-Za-z0-9_.-]+", format_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid playback format."
        )

    folder = tempfile.mkdtemp(prefix="tikgrab_")

    try:
        options = {
            "format": format_id,
            "outtmpl": os.path.join(folder, "%(id)s.%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "socket_timeout": 30,
        }

        with yt_dlp.YoutubeDL(options) as ydl:
            ydl.download([url])

        files = [
            os.path.join(folder, f)
            for f in os.listdir(folder)
            if os.path.isfile(os.path.join(folder, f))
            and not f.endswith((".part", ".ytdl"))
        ]

        if not files:
            raise Exception("Video file was not created.")

        filepath = max(files, key=os.path.getsize)
        job_id = str(uuid.uuid4())

        jobs[job_id] = {
            "path": filepath,
            "folder": folder,
            "filename": "tiktok-video" + os.path.splitext(filepath)[1],
        }

        return {"job_id": job_id}

    except Exception as e:
        shutil.rmtree(folder, ignore_errors=True)
        raise HTTPException(status_code=422, detail=str(e))


@app.get("/file/{job_id}")
def preview_file(job_id: str):
    job = jobs.get(job_id)

    if not job or not os.path.isfile(job["path"]):
        raise HTTPException(status_code=404, detail="Video not found.")

    return FileResponse(
        job["path"],
        media_type="video/mp4",
        content_disposition_type="inline"
    )


@app.get("/download/{job_id}")
def download_file(job_id: str):
    job = jobs.get(job_id)

    if not job or not os.path.isfile(job["path"]):
        raise HTTPException(status_code=404, detail="Video not found.")

    return FileResponse(
        job["path"],
        media_type="video/mp4",
        filename=job["filename"],
        background=BackgroundTask(
            lambda: (
                jobs.pop(job_id, None),
                shutil.rmtree(job["folder"], ignore_errors=True)
            )
        )
    )


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
