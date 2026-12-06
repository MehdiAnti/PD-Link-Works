import os
import re
import json
import requests
from flask import Flask, request, jsonify

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
if not TELEGRAM_TOKEN:
    raise RuntimeError("TELEGRAM_TOKEN environment variable is missing")

BOT_API = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"

REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

REQUEST_TIMEOUT = 15

app = Flask(__name__)


@app.route("/mame", methods=["GET"])
def mame():

    return "Hell yeah, 85 ;)", 200


@app.route("/health", methods=["GET"])
def health():

    return "OK", 200


def send_message(chat_id, text):

    url = f"{BOT_API}/sendMessage"

    try:
        response = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": text,
            },
            timeout=8,
        )

        print("TELEGRAM STATUS:", response.status_code)
        print("TELEGRAM RESPONSE:", response.text)

    except requests.RequestException as error:

        print("TELEGRAM ERROR:", str(error))


def fetch_html(url):

    try:
        response = requests.get(
            url,
            headers=REQUEST_HEADERS,
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        return response.text

    except requests.RequestException:
        return None


def format_size(size):

    if size is None or size < 0:
        return "Unknown"

    units = ["B", "KB", "MB", "GB", "TB"]

    value = float(size)

    for unit in units:

        if value < 1024 or unit == units[-1]:
            return f"{value:.2f} {unit}"

        value /= 1024

    return "Unknown"


def get_pixeldrain_size(file_id):

    url = f"https://pixeldrain.com/api/file/{file_id}/info"

    try:
        response = requests.get(
            url,
            headers=REQUEST_HEADERS,
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        data = response.json()

        size = data.get("size")

        if size is None:
            return "Unknown"

        return format_size(int(size))

    except (
        requests.RequestException,
        ValueError,
        TypeError,
        AttributeError,
    ):
        return "Unknown"


def get_redgifs_size(video_url):

    if not video_url:
        return "Unknown"

    try:
        response = requests.head(
            video_url,
            headers=REQUEST_HEADERS,
            allow_redirects=True,
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        content_length = response.headers.get("Content-Length")

        if content_length:
            return format_size(int(content_length))

    except (
        requests.RequestException,
        ValueError,
        TypeError,
    ):
        pass

    try:
        range_headers = {
            **REQUEST_HEADERS,
            "Range": "bytes=0-0",
        }

        response = requests.get(
            video_url,
            headers=range_headers,
            allow_redirects=True,
            stream=True,
            timeout=REQUEST_TIMEOUT,
        )

        content_range = response.headers.get("Content-Range", "")

        match = re.search(
            r"/(\d+)$",
            content_range,
        )

        if match:
            return format_size(int(match.group(1)))

        if response.status_code == 200:

            content_length = response.headers.get("Content-Length")

            if content_length:
                return format_size(int(content_length))

        response.close()

    except (
        requests.RequestException,
        ValueError,
        TypeError,
    ):
        pass

    return "Unknown"


def extract_pixeldrain_ids_from_html(html):

    ids = re.findall(
        r"/file/([A-Za-z0-9]{8})/info",
        html,
    )

    seen = set()

    return [
        file_id for file_id in ids if not (
            file_id in seen or seen.add(file_id)
        )
    ]


def process_pixeldrain_link(link):

    match = re.search(
        r"https://pixeldrain\.com/(l|u)/([A-Za-z0-9]+)",
        link,
    )

    if not match:
        return []

    link_type, link_id = match.groups()

    if link_type == "u":

        file_ids = [link_id]

    else:

        html = fetch_html(link)

        if not html:
            return []

        file_ids = extract_pixeldrain_ids_from_html(html)

    files = []

    for file_id in file_ids:

        file_url = (
            f"https://pixeldrain.com/api/file/{file_id}"
        )

        thumbnail_url = (
            f"https://pixeldrain.com/api/file/{file_id}/thumbnail"
        )

        size = get_pixeldrain_size(file_id)

        files.append({
            "file_id": file_id,
            "file_url": file_url,
            "thumbnail_url": thumbnail_url,
            "size": size,
        })

    return files


def extract_redgifs_value(html_text, key):

    match = re.search(
        rf'"{re.escape(key)}"\s*:\s*"(.*?)"',
        html_text,
    )

    if not match:
        return ""

    try:
        return json.loads(
            f'"{match.group(1)}"'
        )

    except json.JSONDecodeError:
        return (
            match.group(1)
            .replace("\\/", "/")
        )


def process_redgifs_link(link):

    html_text = fetch_html(link)

    if not html_text:

        return {
            "title": "Error",
            "file_url": "",
            "thumbnail_url": "",
            "size": "Unknown",
        }

    title = extract_redgifs_value(
        html_text,
        "headline",
    ) or "No Title"

    video_url = extract_redgifs_value(
        html_text,
        "contentUrl",
    )

    video_url = video_url.replace(
        "-silent",
        "",
    )

    thumbnail_url = extract_redgifs_value(
        html_text,
        "thumbnailUrl",
    )

    size = get_redgifs_size(video_url)

    return {
        "title": title,
        "file_url": video_url,
        "thumbnail_url": thumbnail_url,
        "size": size,
    }


def is_pixeldrain_link(text):

    return re.findall(
        r"https://pixeldrain\.com/(?:l|u)/[A-Za-z0-9]+",
        text,
    )


def is_redgifs_link(text):

    return re.findall(
        r"https?://(?:www\.|v3\.)?redgifs\.com/watch/[A-Za-z0-9]+",
        text,
    )


def send_welcome(chat_id, username, user_id):

    text = (
        f'Hello <a href="tg://user?id={user_id}">{username}</a>!\n\n'
        "Send your Pixeldrain URL to get direct links, "
        "thumbnails and file sizes,\n"
        "or a RedGIFs URL to get its video, thumbnail and size.\n\n"
        "Example: https://pixeldrain.com/l/ID or /u/ID\n"
        "Example: https://www.redgifs.com/watch/ID"
    )

    requests.post(
        f"{BOT_API}/sendMessage",
        json={
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
        },
        timeout=8,
    )


@app.route("/webhook", methods=["POST"])
def webhook():

    update = request.get_json(silent=True) or {}

    msg = (
        update.get("message")
        or update.get("edited_message")
        or {}
    )

    chat = msg.get("chat") or {}

    chat_id = chat.get("id")

    if not chat_id:
        return jsonify({"ok": False}), 400

    text = msg.get("text", "").strip()

    if text == "/start":

        user_id = msg.get("from", {}).get("id")
        username = msg.get("from", {}).get("first_name", "there")

        send_welcome(
            chat_id,
            username,
            user_id,
        )

    elif text == "/help":

        help_text = (
            "Send a valid Pixeldrain link:\n"
            "https://pixeldrain.com/l/ID  -> Gallery\n"
            "https://pixeldrain.com/u/ID  -> Single file\n\n"
            "Or send a RedGIFs link:\n"
            "https://www.redgifs.com/watch/ID\n\n"
            "I'll reply with direct links, thumbnails and file sizes."
        )

        send_message(
            chat_id,
            help_text,
        )

    else:

        pixeldrain_links = is_pixeldrain_link(text)
        redgifs_links = is_redgifs_link(text)

        if pixeldrain_links:

            all_files = []

            for link in pixeldrain_links:

                files = process_pixeldrain_link(link)

                if files:
                    all_files.extend(files)

            if not all_files:

                send_message(
                    chat_id,
                    "⚠️ No files found or link inaccessible.",
                )

            else:

                response_lines = []

                for i, file_data in enumerate(all_files, 1):

                    line = (
                        f"{i}. ID: {file_data['file_id']}\n"
                        f"   File: {file_data['file_url']}\n"
                        f"   Thumbnail: {file_data['thumbnail_url']}\n"
                        f"   Size: {file_data['size']}"
                    )

                    response_lines.append(line)

                chunk_size = 3500
                message = ""

                for line in response_lines:

                    line_text = line + "\n\n"

                    if len(message) + len(line_text) > chunk_size:

                        send_message(
                            chat_id,
                            message,
                        )

                        message = line_text

                    else:

                        message += line_text

                if message:

                    send_message(
                        chat_id,
                        message,
                    )

        elif redgifs_links:

            link = redgifs_links[0]

            data = process_redgifs_link(link)

            if not data["file_url"]:

                send_message(
                    chat_id,
                    "⚠️ RedGIFs link inaccessible or error occurred.",
                )

            else:

                msg_text = (
                    f"Title: {data['title']}\n\n"
                    f"File:\n{data['file_url']}\n\n"
                    f"Thumbnail:\n{data['thumbnail_url']}\n\n"
                    f"Size: {data['size']}"
                )

                send_message(
                    chat_id,
                    msg_text,
                )

        else:

            send_message(
                chat_id,
                "Send a valid Pixeldrain or RedGIFs link",
            )

    return jsonify({"ok": True}), 200


@app.route("/set_webhook", methods=["GET"])
def set_webhook():

    host = request.host_url.rstrip("/")
    webhook_url = f"{host}/webhook"

    response = requests.post(
        f"{BOT_API}/setWebhook",
        data={
            "url": webhook_url,
        },
        timeout=8,
    )

    return (
        response.text,
        response.status_code,
    )


if __name__ == "__main__":

    port = int(os.environ.get("PORT", 5000))

    app.run(
        host="0.0.0.0",
        port=port,
    )
