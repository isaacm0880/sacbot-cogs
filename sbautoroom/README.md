# sb-autoroom

Initial development preview. Configure with `sb!sb-autoroom add <source voice channel> <destination category>`; remove with `sb!sb-autoroom remove <source>`. Set a naming template with `sb!sb-autoroom name <source> {user}'s Room`.

Requires Manage Channels and Move Members for the bot, plus access to the source and destination. Tracks created rooms and owners persistently. Empty rooms are cleaned up on voice activity and startup. Dashboard, owner controls, ownership transfer, and VoiceLog event consumption are pending. Test in a dedicated category first.
