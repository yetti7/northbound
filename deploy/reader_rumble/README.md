# Reader Rumble image runtime

Node v22.23.5 / @napi-rs/canvas 1.2.1, Linux glibc amd64/arm64 sources are pinned by
URLs and cryptographic integrity in manifest.json. build_runtime.py downloads only
those archives, verifies hashes, extracts bounded allowlisted files, preserves font
notices/copyright, and installs a read-only /opt/northbound/reader-rumble payload.
The Dockerfile builds this payload in a build stage and copies it into the existing
application image. No additional application service, container or worker exists.
Only Linux amd64 has been executed in the current Dev validation; ARM64 sources are
pinned but require later architecture validation.

## Fonts

The browser and shared drawing retain Arial and Georgia declarations. Only the
server adapter resolves them to the approved Liberation Sans / Gelasio families,
with explicit Noto Sans CJK SC and Noto Color Emoji supplementary fallback. Font
files keep original names/content: no proprietary Arial/Georgia binaries or renamed
substitutes. Five unmodified upstream font files, all SIL OFL 1.1, are packaged with
copyright/license notices under runtime/licenses and THIRD_PARTY_NOTICES.txt.
The copies under this directory are the exact upstream font/deb copyright notices;
manifest.json records source revisions, hashes and license hashes. Do not replace
fonts from an installed desktop or unpinned mirror. No need for broad OS font packs.

## Rendering

core.reader_rumble_rendering.render_reader_rumble accepts already-authorized data and
a trusted local PNG asset directory. It starts a short-lived Node child, invokes the
shared Canvas module, validates the fixed 1080x1350 PNG and returns RenderResult.
There is no public endpoint or Discord transport here; caller authorization and
recipient visibility is applied by core.team_discord_rumble before delivery.

Limits: one concurrent child per invoking Python process, 10-second maximum deadline,
96 MiB JS heap (native graphics memory is additional), 256 KiB JSON, 25 rows, local
PNG assets <=5 MiB/16M pixels/6000px side, output <=8 MiB. The child receives only the
minimal renderer environment and has no URL-fetch path. Timeout kills/reaps the
process group. Missing runtime/fonts, invalid inputs or failed PNG encoding return
safe metadata consumed by the accepted formatted-text delivery fallback; the renderer
itself sends no message.
No claim of complete Unicode/emoji coverage: the supplied CJK and moon emoji sample
is validated, along with Latin accents/Cyrillic/Greek and all existing layout variants.
