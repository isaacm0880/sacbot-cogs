# VoiceLog (development preview)

Logs joins and leaves directly in voice channel text chat. Moves generate a leave in the old channel and a join in the new channel. Disabled by default.

Commands (replace [p] with your prefix):
- `[p]voicelog toggle true`
- `[p]voicelog bots false`
- `[p]voicelog exclude <voice channel>`
- `[p]voicelog events true true`
- `[p]voicelog settings`

Requires voice-state events and View Channel / Send Messages permissions in the relevant channels. Stage channels are not supported in this preview.

Dashboard integration, custom templates, session durations, expiry and automated runtime tests are pending. Do not treat this preview as a stable release.
