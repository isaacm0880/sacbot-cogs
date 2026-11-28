# VoiceLog (development preview)

Logs joins and leaves directly in voice channel text chat. Moves generate a leave in the old channel and a join in the new channel. Disabled by default.

Commands (replace [p] with your prefix):
- `[p]voicelog toggle true`
- `[p]voicelog bots false`
- `[p]voicelog exclude <voice channel>`
- `[p]voicelog events true true`
- `[p]voicelog settings`

Requires voice-state events and View Channel / Send Messages permissions in the relevant channels. Stage channels are not supported in this preview.

Dashboard integration: a guild-specific settings page is registered via the Dashboard companion cog. Open the guild's Third Parties tab or the VoiceLog settings link in the dashboard. Guild administrators and users with Manage Server permission may change enabled, bot, join and leave settings; bot owners also have access. Channel exclusions remain command-only in this preview. Dashboard 1.8.2 / Dashboard companion cog are required for web access.\n\nCustom templates, session durations, expiry and automated runtime tests are pending. Do not treat this preview as a stable release.
