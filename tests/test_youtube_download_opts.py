import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import clip_euy.app as app_module
from clip_euy.app import ProcessRequest, get_ytdl_base_opts
from clip_euy.clipper import downloader


class _Captured(Exception):
    pass


class TestYoutubeDownloadOpts(unittest.TestCase):
    def assert_tuning_with_warnings(self, opts):
        # no_warnings hid the JS challenge failure that made YouTube throttle downloads
        self.assertNotIn("no_warnings", opts)
        self.assertEqual(opts["socket_timeout"], 15)
        self.assertEqual(opts["retries"], 5)
        self.assertEqual(opts["fragment_retries"], 5)
        self.assertEqual(opts["concurrent_fragment_downloads"], 4)
        self.assertNotIn("http_chunk_size", opts)
        self.assertNotIn("buffersize", opts)

    def test_app_downloads(self):
        opts = get_ytdl_base_opts({"format": "best"})
        self.assert_tuning_with_warnings(opts)
        self.assertEqual(opts["format_sort"], ["lang", "res", "vcodec:h264"])

    def test_clipper_download(self):
        seen = {}

        def fake_ydl(opts):
            seen.update(opts)
            raise _Captured

        fake = MagicMock(YoutubeDL=fake_ydl)
        with tempfile.TemporaryDirectory() as out, patch.object(downloader, "_import_ytdlp", return_value=fake):
            with self.assertRaises(_Captured):
                downloader.download_youtube_local("https://www.youtube.com/watch?v=aqz-KE-bpKQ", out_dir=out)
        self.assert_tuning_with_warnings(seen)
        self.assertEqual(seen["format_sort"], ["lang", "res", "fps", "proto:https", "vbr"])
        self.assertIn("height<=1080", seen["format"])
        self.assertIn("bestaudio[format_note*=original]", seen["format"])

    def test_trimmer_uses_smallest_https_while_full_video_keeps_h264(self):
        trim_seen = {}
        full_seen = {}

        def capture_into(bucket):
            def _fake(opts, **_kwargs):
                bucket.update(opts)
                raise _Captured
            return _fake

        with tempfile.TemporaryDirectory() as out:
            with patch.object(app_module, "create_youtube_dl", side_effect=capture_into(full_seen)):
                with self.assertRaises(_Captured):
                    app_module.download_youtube_video("https://www.youtube.com/watch?v=aqz-KE-bpKQ", out, "1080")
            self.assertEqual(full_seen["format_sort"], downloader.YOUTUBE_FORMAT_SORT)
            self.assertIn("bestaudio[format_note*=original]", full_seen["format"])

            req = ProcessRequest(url="https://www.youtube.com/watch?v=aqz-KE-bpKQ", action="type_yt_clip")
            app_module.jobs["trim_opts_test"] = {
                "id": "trim_opts_test",
                "status": "queued",
                "stage": "queued",
                "progress": 0.0,
                "logs": [],
                "cancelled": False,
            }
            try:
                with patch.object(app_module, "OUTPUT_DIR", out), patch.object(
                    downloader, "create_youtube_dl", side_effect=capture_into(trim_seen)
                ), patch.object(
                    app_module, "create_youtube_dl", side_effect=capture_into(trim_seen)
                ):
                    app_module._worker_process("trim_opts_test", req)
            finally:
                app_module.jobs.pop("trim_opts_test", None)
            self.assertEqual(trim_seen["format_sort"], downloader.CLIPPER_FORMAT_SORT)
            self.assertIn("bestaudio[format_note*=original]", trim_seen["format"])

    def test_format_for_defaults_to_1080_and_honors_explicit_choice(self):
        self.assertIn("height<=1080", downloader._format_for("1080"))
        self.assertIn("height<=1080", downloader._format_for("invalid"))
        self.assertIn("height<=720", downloader._format_for("720"))

    def test_trimmer_uses_section_download_and_relative_offsets(self):
        """Video Trimmer downloads only requested segments and seeks relative to -copyts origin."""
        req = ProcessRequest(
            url="https://www.youtube.com/watch?v=aqz-KE-bpKQ",
            action="type_yt_clip",
            aspect_ratio="9:16",
            quality="720",
            segments=[
                {"start_time": "01:48:35", "end_time": "01:49:05"},
                {"start_time": "02:10:00", "end_time": "02:10:20"},
            ],
        )
        job_id = "trim_section_ok"
        app_module.jobs[job_id] = {
            "id": job_id,
            "status": "queued",
            "stage": "queued",
            "progress": 0.0,
            "logs": [],
            "cancelled": False,
        }
        try:
            with tempfile.TemporaryDirectory() as out:
                sec1 = os.path.join(out, "section_1.mkv")
                sec2 = os.path.join(out, "section_2.mkv")
                with open(sec1, "wb") as f:
                    f.write(b"x" * 2048)
                with open(sec2, "wb") as f:
                    f.write(b"y" * 2048)

                def fake_sections(url, segments, **kwargs):
                    self.assertEqual(url, req.url)
                    self.assertEqual(kwargs["fmt"], "720")
                    self.assertEqual(segments, [(6515.0, 6545.0), (7800.0, 7820.0)])
                    if kwargs.get("info_out") is not None:
                        kwargs["info_out"].update({"title": "Long VOD", "channel": "Streamer"})
                    cb = kwargs.get("on_section_progress")
                    if cb:
                        cb(0, 2)
                        cb(1, 2)
                        cb(2, 2)
                    return [
                        {"path": sec1, "start": 6509.0, "cover_start": 6509.0, "end": 6551.0},
                        {"path": sec2, "start": 7794.0, "cover_start": 7794.0, "end": 7826.0},
                    ]

                with (
                    patch.object(app_module, "OUTPUT_DIR", out),
                    patch.object(app_module, "download_clip_sections", side_effect=fake_sections) as mock_sec,
                    patch.object(app_module, "create_youtube_dl") as mock_full_ydl,
                    patch.object(app_module, "extract_clip_segment") as mock_extract,
                    patch.object(app_module, "_save_project_to_vault", return_value=None),
                ):
                    app_module._worker_process(job_id, req)

                mock_sec.assert_called_once()
                mock_full_ydl.assert_not_called()
                self.assertEqual(mock_extract.call_count, 2)
                c1, c2 = mock_extract.call_args_list
                self.assertEqual(c1.args[0], sec1)
                self.assertAlmostEqual(c1.args[2], 6.0)
                self.assertAlmostEqual(c1.args[3], 36.0)
                self.assertEqual(c1.kwargs["ratio"], "9:16")
                self.assertEqual(c2.args[0], sec2)
                self.assertAlmostEqual(c2.args[2], 6.0)
                self.assertAlmostEqual(c2.args[3], 26.0)
                self.assertEqual(app_module.jobs[job_id]["status"], "completed")
                self.assertEqual(app_module.jobs[job_id]["progress"], 100.0)
                self.assertTrue(any("source segment(s) only" in m for m in app_module.jobs[job_id]["logs"]))
        finally:
            app_module.jobs.pop(job_id, None)

    def test_trimmer_falls_back_to_full_download_when_sections_fail(self):
        """If section download fails, Video Trimmer falls back cleanly with absolute timestamps."""
        req = ProcessRequest(
            url="https://www.youtube.com/watch?v=aqz-KE-bpKQ",
            action="type_yt_clip",
            aspect_ratio="original",
            segments=[{"start_time": "01:00", "end_time": "01:30"}],
        )
        job_id = "trim_section_fallback"
        app_module.jobs[job_id] = {
            "id": job_id,
            "status": "queued",
            "stage": "queued",
            "progress": 0.0,
            "logs": [],
            "cancelled": False,
        }
        try:
            with tempfile.TemporaryDirectory() as out:
                full_file = os.path.join(out, job_id, "full.mp4")

                class FakeFullYDL:
                    def __init__(self, opts):
                        self.opts = opts

                    def __enter__(self):
                        return self

                    def __exit__(self, *args):
                        return False

                    def extract_info(self, url, download=True):
                        with open(full_file, "wb") as f:
                            f.write(b"full")
                        return {"title": "Fallback Video", "uploader": "Chan"}

                with (
                    patch.object(app_module, "OUTPUT_DIR", out),
                    patch.object(app_module, "download_clip_sections", side_effect=RuntimeError("socks unsupported")),
                    patch.object(app_module, "create_youtube_dl", side_effect=FakeFullYDL),
                    patch.object(app_module, "extract_clip_segment") as mock_extract,
                    patch.object(app_module, "_save_project_to_vault", return_value=None),
                ):
                    app_module._worker_process(job_id, req)

                mock_extract.assert_called_once()
                self.assertEqual(mock_extract.call_args.args[0], full_file)
                self.assertAlmostEqual(mock_extract.call_args.args[2], 60.0)
                self.assertAlmostEqual(mock_extract.call_args.args[3], 90.0)
                self.assertEqual(app_module.jobs[job_id]["status"], "completed")
                self.assertTrue(any("falling back to full video" in m for m in app_module.jobs[job_id]["logs"]))
        finally:
            app_module.jobs.pop(job_id, None)


if __name__ == "__main__":
    unittest.main()
