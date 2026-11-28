# SacBot Cogs development roadmap

Use Python-identifier installable folders `sbvoicelog`, `sbembedbuilder`, `sbautopublish`, `sbwelcomer`, and `sbautoroom`. Visible names and command groups use the `sb-` prefix; SacBot's prefix is `sb!`.

All five cogs must be independently installable through Red Downloader, use guild-scoped Red Config, and expose authenticated Red-Web-Dashboard third-party pages before stable release.

## EmbedBuilder
- Optional native embed timestamp: disabled, time of posting, or custom date/time with explicit timezone. Preserve existing timestamps on edit unless changed. Include a Discord inline timestamp generator with all seven display formats and live preview.
- Visual editor for text, embeds, buttons and select menus; live preview, drafts, templates and JSON import/export.
- Post to selected channel, edit in place, delete with confirmation, duplicate, import bot-authored messages by link, open in Discord.
- Persist message IDs and interaction definitions; validate role hierarchy, channel permissions, component limits and mention policy. Components V2 only after compatibility verification.

## AutoPublish
- Per-channel announcement publishing; bot/webhook filters, exclusions, delay, durable bounded queue, rate-limit handling, logging and duplicate prevention.

## VoiceLog
- Join, leave and move events in the associated voice channel text chat; configurable templates, exclusions, bot inclusion, optional session duration and expiry. Optional streaming, camera and mute events. Integrate with AutoRoom.

## Welcomer
- Independent welcome/goodbye channels and templates, embeds, optional DMs, random templates and deletion timer.
- Human, bot and total counts, ordinal formatting, role exclusions and configurable offsets. Require complete member data for exact counts.
- Dashboard preview and send-test buttons use actual server owner details and current member counts; suppress mentions and avoid triggering real membership actions.

## AutoRoom
- Multiple join-to-create channels, configurable destination and naming, limits, ownership, empty-room cleanup, restart reconciliation.
- Owner controls: rename, limit, lock/unlock, hide/unhide, permit/deny, kick, transfer, claim and info. Persistent control panel and dashboard administration.

## Architecture and release gates
- Verify installed Dashboard companion API before implementing registration; no modifications to dashboard server itself.
- Recheck authenticated user's guild membership and permissions server-side on every mutation; enforce bot permissions and role hierarchy.
- Shared pure utilities may be packaged as a Red Downloader shared library after verifying its installation/update behavior. Do not assume sibling cog directories are importable.
- No arbitrary template execution; suppress mass mentions by default.
- Test guild isolation, restart recovery, concurrent events, deleted channels/messages, permission failures and unload behavior.
- Stable release requires passing CI and live testing on SacBot, including dashboard pages and persistence.

Initial implementation: VoiceLog join/leave/move baseline and an authenticated Dashboard guild settings page. Extended VoiceLog controls, other cogs, and runtime testing are not yet implemented.
