# Jarvis remote access (private Tailscale connection)

The Vercel site is only the dashboard. The Python agent and Ollama stay on the Windows PC.

## Security model

- Keep `dashboard/server.py` bound to `127.0.0.1`.
- Use **Tailscale Serve**, not Tailscale Funnel. Serve is reachable only by devices signed in to your tailnet.
- The API also requires the private `JARVIS_REMOTE_TOKEN` bearer token for remote requests.
- Never commit the token, paste it into GitHub, or share it in a screenshot.
- Keep sensitive actions behind Jarvis's approval flow.

## One-time Windows setup

1. Install Tailscale on the Windows PC and on each phone/other device. Sign every device in to the same Tailscale account/tailnet.
2. Open PowerShell in the repository root (the folder containing `agent` and `dashboard`).
3. Generate a private token and set the allowed Vercel origin:

```powershell
$token = [Convert]::ToBase64String([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
[Environment]::SetEnvironmentVariable("JARVIS_REMOTE_TOKEN", $token, "User")
[Environment]::SetEnvironmentVariable("JARVIS_ALLOWED_ORIGINS", "https://jarvis-command-center-mocha-seven.vercel.app", "User")
$env:JARVIS_REMOTE_TOKEN = $token
$env:JARVIS_ALLOWED_ORIGINS = "https://jarvis-command-center-mocha-seven.vercel.app"
Set-Clipboard $token
```

Keep the copied token private. If you lose it, generate a new one and restart the server.

4. Start the local Python dashboard server from the repository root:

```powershell
python dashboard/server.py
```

5. In a second PowerShell window, publish that local port privately to your tailnet:

```powershell
tailscale serve --bg 8765
tailscale serve status
```

Use the HTTPS `https://<device>.<tailnet>.ts.net` address shown by Serve. Do **not** use `tailscale funnel`.

## Connect each device

1. Open https://jarvis-command-center-mocha-seven.vercel.app/
2. Ensure the device is connected to the same Tailscale tailnet.
3. Enter the Windows PC's HTTPS `.ts.net` Serve address and paste the private token.
4. Select **Connect Agent**. The dashboard should report **Agent Connected**.
5. Use the chat box or start voice control. Your browser may ask for microphone permission.

The token is held in that browser tab's session storage. Enter it separately on each device. Disconnect to clear it from the current session.

## Troubleshooting

- **Connection failed:** confirm the PC is awake, Tailscale is connected, the Python server is running, and `tailscale serve status` shows port 8765.
- **401 Unauthorized:** the server's `JARVIS_REMOTE_TOKEN` and dashboard token do not match. Restart the Python server after changing the environment variable.
- **CORS error:** confirm the dashboard origin matches `JARVIS_ALLOWED_ORIGINS`. If the Vercel production domain changes, update this variable and restart the server.
- **Voice unavailable:** use a current Chrome or Edge browser over HTTPS and grant microphone permission.

If remote access is no longer needed, run `tailscale serve off` on the Windows PC.
