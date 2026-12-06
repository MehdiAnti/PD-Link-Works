# PD-Link-Works

A Telegram bot that extracts direct download links, thumbnails and file sizes from Pixeldrain and RedGIFs URLs.

Deployed on [Render.com](https://render.com) and kept alive using [UptimeRobot](https://uptimerobot.com/).

## Features

- `/start` and `/help` commands.
- Processes single Pixeldrain file links.
- Processes Pixeldrain gallery links.
- Supports multiple Pixeldrain links in one message.
- Processes RedGIFs video links.
- Extracts direct video and download URLs.
- Extracts thumbnail URLs.
- Retrieves Pixeldrain file sizes through its API.
- Retrieves RedGIFs video sizes using HTTP HEAD requests.
- Uses HTTP Range requests as a fallback when file size is unavailable.
- Displays file sizes in B, KB, MB, GB or TB.
- Splits long Telegram responses into multiple messages.
- Works on Render.com with uptime monitoring.

## Requirements

- Python 3.10+
- Flask
- Requests

## Setup Locally

1. Clone the repository:

```bash
git clone https://github.com/MehdiAnti/PD-Link-Works.git
cd PD-Link-Works
```

2. Create and activate a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

On Windows:

```powershell
venv\Scripts\activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Set environment variables:

Linux / macOS:

```bash
export TELEGRAM_TOKEN=your-telegram-bot-token
export PORT=5000
```

Windows PowerShell:

```powershell
$env:TELEGRAM_TOKEN="your-telegram-bot-token"
$env:PORT="5000"
```

5. Run locally:

```bash
python main.py
```

The bot will be available at:

```text
http://localhost:5000
```

## Deployment on Render.com

1. Connect your GitHub repository to Render.com.

2. Create a Web Service:

   - Environment: Python 3
   - Build Command:

```bash
pip install -r requirements.txt
```

   - Start Command:

```bash
gunicorn main:app
```

3. Add the environment variable:

```text
TELEGRAM_TOKEN=your-telegram-bot-token
```

4. Deploy the service.

5. Set the Telegram webhook by opening:

```text
https://YOUR-RENDER-APP-URL/set_webhook
```

6. Optionally, use UptimeRobot to ping your Render URL every 5 minutes.

## Usage

Send Pixeldrain links:

```text
https://pixeldrain.com/u/ID
https://pixeldrain.com/l/ID
```

Send RedGIFs links:

```text
https://www.redgifs.com/watch/ID
```

The bot responds with:

- Direct file or video URL
- Thumbnail URL
- File size

## Example Responses

### Pixeldrain

```text
1. ID: ABCDEFGH
   File: https://pixeldrain.com/api/file/ABCDEFGH
   Thumbnail: https://pixeldrain.com/api/file/ABCDEFGH/thumbnail
   Size: 125.40 MB
```

### RedGIFs

```text
Title: Example

File:
https://media.redgifs.com/Example.mp4

Thumbnail:
https://media.redgifs.com/Example.jpg

Size: 1.22 MB
```

## Commands

- `/start` - Welcome message.
- `/help` - Instructions.

## Notes

- Multiple Pixeldrain links can be processed in one message.
- Pixeldrain galleries are supported.
- Only the first RedGIFs link in a message is processed.
- File sizes are retrieved without intentionally downloading the full video.
- If a service does not provide file-size information, the bot displays `Unknown`.

## License

This project is licensed under the MIT License.

## Contributing

Contributions are welcome! Please submit bug reports, feature requests or pull requests via GitHub.

## Disclaimer

This project is provided as-is.

The author is not responsible for any misuse, data loss or damages resulting from using this bot or the provided code.

Use it at your own risk.
