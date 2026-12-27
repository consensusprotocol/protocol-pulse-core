# Protocol Pulse / independent brand candidate

The future is happening. / Money. Technology. Freedom.

V2: clean gradient backgrounds only; contour lines and horizontal horizon rule removed from every banner and card.

Start with `master/heartbeat-orange.svg`, `master/lockup-horizontal-dark-surface.svg`, and `web/favicon.ico`. The official identity is the flat mark; the dimensional mark is optional campaign art. The geometry is an optical reconstruction from the supplied original red 500px PNG, not a recovered original SVG. The main stroke is 20 units in the original 500-unit coordinate space. The tiny 16px icon is an optical simplification; 32–48px use a slightly heavier stroke. Never use the dimensional mark as the default favicon or avatar.

Colors: #F7931A orange, #141C18 charcoal, #F6F3EB ivory, #67D8A0 green, #A4B8AD sage; red for errors. Use dark text on orange buttons; use darker orange and green on light surfaces. Use Inter for corporate identity/UI, Fraunces for editorial display and JetBrains Mono for quantitative data (editorial and data fonts not included). Wordmarks and banners have outlined text, no font files included. Maintain clear space of at least one stroke width around mark; do not stretch or rotate. Use a flat mark for watermark and app icon. Keep the pulse centered in circular avatars. Do not use the mark as a data chart.

Exports: SVG vector masters, transparent PNGs, ICO, PWA examples, avatars, banners, share cards. The dimensional artwork is generated from the same geometry with a rounded cross-section lighting model; the 4096px export is resampled from the 2048px render. No external imagery, inference or stock licensing needed. All files are staged only. No account/site changes. Review actual platform crops before publishing.

Reproduce with Python 3, CairoSVG, Pillow, NumPy, SciPy, fontTools, and locally installed Inter Display OTF fonts. Run `python export_brand.py` in the kit directory. Fonts are not distributed. SVG text is outlined. SHA-256 manifest covers delivered files excluding itself and ZIP. Exact raster bytes may differ between library versions.

Platform specs checked 2026-11-25: X 1500x500 header and 400x400 avatar (https://help.x.com/en/managing-your-account/common-issues-when-uploading-profile-photo); YouTube 2560x1440 with centered 1544x423 scaled safe area (https://support.google.com/youtube/answer/10456525); LinkedIn company 1512x256 and 400x400 (https://www.linkedin.com/help/lms/answer/a567368). Facebook and Nostr crops, Instagram/TikTok/Telegram avatar specifications are conservative working exports, not independently verified platform requirements. Check in-app previews. OG 1200x630 is a common convention. The universal header is a source alternative.

Integration: preserve D/E, use approved vector as shared tokenized identity, no pipeline or production changes without separate approval. This is an independent candidate, not an assertion that Claude's existing canonical vector matches this reconstruction.
