# Gmail OAuth 2.0 Setup

The app uses Google's official Gmail API with least-privilege scopes:

- `gmail.readonly` — read messages/threads
- `gmail.send` — send approved replies

No password is ever requested or stored.

## Steps

1. **Create a Google Cloud project**
   - Go to https://console.cloud.google.com → New Project.

2. **Enable the Gmail API**
   - APIs & Services → Library → search "Gmail API" → Enable.

3. **Configure the OAuth consent screen**
   - APIs & Services → OAuth consent screen.
   - User type: **External** (or Internal if you have Google Workspace).
   - App name: "Local AI Email Responder". Add your email as a test user.
   - Scopes: add `.../auth/gmail.readonly` and `.../auth/gmail.send`.

4. **Create OAuth credentials**
   - APIs & Services → Credentials → Create Credentials → OAuth client ID.
   - Application type: **Web application**.
   - Authorized redirect URIs: `http://localhost:8000/api/auth/google/callback`
     (add your deployed URL too if not local).

5. **Configure `.env`**

   ```
   GOOGLE_CLIENT_ID=xxxxx.apps.googleusercontent.com
   GOOGLE_CLIENT_SECRET=GOCSPX-xxxxx
   GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback
   ```

6. **Connect**
   - Start the backend, open the dashboard → Settings → **Connect Gmail**.
   - Complete Google's consent screen. Tokens are stored encrypted (Fernet) in the DB.

## Token handling

- Access + refresh tokens are encrypted at rest with a key derived from `API_SECRET_KEY`.
- Access tokens auto-refresh when expired.
- **Disconnect** in Settings revokes stored tokens.

## Scopes note

`gmail.modify` is intentionally NOT requested — we never change labels/read state.
