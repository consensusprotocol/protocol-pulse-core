"""Freeze a video's YouTube format table (from `yt-dlp -J`) as an offline fixture with no URL, cookie or signature.

  python3 -I pathc/tools/freeze_formats.py <yt-dlp -J output.json> <fixture.json>

Only the fields yt-dlp's format sorter and selector read are kept; every URL becomes https://example.invalid/<itag>
(the selector never opens it)."""
import json
import sys

KEEP = ("format_id", "format_note", "ext", "protocol", "vcodec", "acodec", "width", "height", "fps", "tbr", "vbr",
        "abr", "asr", "audio_channels", "dynamic_range", "container", "language", "language_preference", "quality",
        "source_preference", "preference", "has_drm", "filesize", "filesize_approx", "audio_ext", "video_ext",
        "resolution", "aspect_ratio", "format", "format_index", "available_at")


def main(src, dst):
    with open(src, encoding="utf-8") as f:
        info = json.load(f)
    formats = []
    for fm in info.get("formats") or []:
        row = {k: fm[k] for k in KEEP if k in fm}
        row["url"] = "https://example.invalid/" + str(fm.get("format_id"))
        formats.append(row)
    out = {"id": info.get("id"), "extractor": "youtube", "extractor_key": "Youtube", "webpage_url_basename": "watch",
           "title": "fixture", "duration": info.get("duration"), "formats": formats,
           "_format_sort_fields": info.get("_format_sort_fields"),
           "_frozen_from": {"downloader": info.get("_version", {}).get("version"),
                            "epoch": info.get("epoch"), "formats": len(formats)}}
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print(f"{dst}: {len(formats)} formats")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
