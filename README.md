# Rubigram

A first-version Android client for chatting with a Rubika bot through the Rubika Bot API.

## Included
- Bot token validation using `getMe`.
- Incoming update polling using `getUpdates`.
- A chat list built from conversations that have sent updates to the bot.
- Replies using `sendMessage`.
- Token stored in the app-private local data directory and removed on logout.
- GitHub Actions workflow for building a debug APK.

## Important limitation
This is a **bot client**, not a human Rubika account client. A bot token does not log in as a person and cannot enumerate all chats in a human account. The chat list can only show conversations exposed to the bot by the Bot API. The exact response fields and API methods must be verified against the current Rubika Bot API and tested with a real bot token.

## Build
1. Open the **Actions** tab.
2. Run **Build Rubigram APK** (or push a commit to `main`).
3. Open the completed workflow run.
4. Download the `Rubigram-debug-apk` artifact.

Never put a real bot token in source code, issues, or commits. Enter it only in the installed app.
