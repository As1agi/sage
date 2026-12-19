### SUBMISSION FOR EGERTON UNIVERSIRTY X PAYHERO HACKATHON 

# VoiceDesk / Duka AI — Gemini Business Agent

A Flask application that serves the Biz Agent React frontend and connects Gemini voice/text interpretation to the local payments ledger. Browser audio is transcribed with Gemini and the resulting command is executed through the payments service. PayHero integration status is exposed by the API.

## What changed

- Kept `gemini-3.5-transcribe` as the primary transcription model.
- Added an automatic fallback: if the primary transcription call errors or returns an empty response, the uploaded audio is sent to `GEMINI_TRANSCRIBE_FALLBACK_MODEL` (default `gemini-3.8-flash`) with an explicit transcription-only instruction.
- The fallback uses the documented `client.models.generate_content(model=..., contents=[uploaded_file, prompt])` audio-file pattern.
- Added resilient response-text extraction, structured errors, request IDs, provider error classification, cleanup of temporary local and Gemini files, audio-size/type checks, and a text-only test endpoint.
- Redesigned the responsive biz-agent UI with live Dashboard, Payments, and Assistant routes.

## Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add your Gemini API key to `.env`.
Use `.env.example` as the configuration template. For Vite-specific voice settings, copy `biz-agent/.env.example` to `biz-agent/.env`.

For PayHero M-Pesa STK Push payments, add your PayHero API username and password plus the
registered channel ID to `.env`:

```env
PAYHERO_API_USERNAME=your-api-username
PAYHERO_API_PASSWORD=your-api-password
PAYHERO_CHANNEL_ID=133
PAYHERO_CALLBACK_URL=https://your-public-domain.example/api/payments/payhero/callback
PAYHERO_API_BASE_URL=https://backend.payhero.co.ke
PAYHERO_PROVIDER=m-pesa
PAYHERO_CREDENTIAL_ID=
PAYHERO_REQUEST_TIMEOUT_SECONDS=20
```

You may instead paste the complete Basic Authorization token supplied by PayHero as
`PAYHERO_AUTH_TOKEN=Basic <authorization-token>`. Keep both the credentials and callback URL
on the server; never expose them in Vite/browser code.

## Run

```bash
python app.py
```

Open `http://127.0.0.1:5000`. For phone testing on the same Wi-Fi, open `http://YOUR_COMPUTER_LAN_IP:5000`. The Flask development server listens on `0.0.0.0` by default. Mobile microphone access generally requires HTTPS (except localhost), so use a trusted HTTPS development tunnel for recording from a phone.

## Configuration

- `GEMINI_TRANSCRIBE_MODEL`: primary dedicated transcription model.
- `GEMINI_TRANSCRIBE_FALLBACK_MODEL`: multimodal model used if primary transcription is empty or errors.
- `GEMINI_COMMAND_MODEL`: structured command interpreter.
- `GEMINI_API_VERSION`: defaults to `v1beta` for the Interactions API call.
- `MAX_AUDIO_MB`: upload limit (default 20 MB).
- `FLASK_HOST`: defaults to `0.0.0.0` for LAN testing.

Edit `config/command_system_prompt.txt` to define how Gemini interprets commands. The schema is in `CommandPayload` in `app.py`.

## Error handling

API error responses include `stage`, `code`, `hint`, and `request_id`. If command interpretation fails after successful transcription, the response also includes `transcript` so the recognized speech is not lost. Check the Flask log using the request ID for the corresponding stack trace.

## Privacy note

The app deletes its temporary local audio file after processing and attempts to delete the uploaded Gemini file after transcription. Gemini provider-side retention/processing is governed by Google's terms and settings for the API account. This prototype does not persist user recordings or command history.

## Security / production

This is a local development prototype. Before production, add authentication, CSRF protections where appropriate, request rate limits, persistent audit records, and a production WSGI server. Do not expose Flask debug mode or the development server to the public internet.
