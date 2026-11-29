# sb-channelexport

Administrator-only channel history export. Use `/sb-channelexport export source: output:` or `sb!sb-channelexport export #source #output`. Exports accessible text-channel history to static HTML in chronological order, including embed text and attachment links. Attachments are not downloaded; links may expire. Output must not be visible to members who cannot view the source. Complete member cache required. Exports exceeding Discord upload limits fail without uploading partial history. Threads and deleted messages are not included.

The output channel is optional; when omitted, the current text channel receives the export. Filenames include the source channel name and ID (for example `channel-general-123456789.html`).
