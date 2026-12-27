# Third-Party Notices

Clip Euy! is licensed under the GNU Affero General Public License, version 3 or later.
See [LICENSE](LICENSE) and [NOTICE](NOTICE). This file records the third-party code and
licenses that ship with it.

## Clip pipeline (MIT)

`clip_euy/clipper/` contains code based on [AI-Youtube-Shorts-Generator](https://github.com/Anil-matcha/AI-Youtube-Shorts-Generator) by Anil Chandra Naidu Matcha. The upstream repository distributes that code under the MIT License. Its copyright and permission notice are preserved in [`clip_euy/clipper/LICENSE`](clip_euy/clipper/LICENSE), and each file in that directory carries an `SPDX-License-Identifier: MIT` header, except the Clip Euy!-original files listed below (`highlights.py`, `fast_http.py`, `local_scorer.py`, and `text_boundaries.py`).

MIT is compatible with the AGPL: the combined work is distributed under AGPL-3.0-or-later while the MIT-licensed component keeps its own terms. Anyone receiving Clip Euy! also receives the MIT notice, so the rights MIT grants cannot be withdrawn.

## Clip Euy! application code (AGPL-3.0-or-later)

Everything outside `clip_euy/clipper/`, plus `clip_euy/clipper/highlights.py`, `clip_euy/clipper/fast_http.py`, `clip_euy/clipper/local_scorer.py`, and `clip_euy/clipper/text_boundaries.py`, is Copyright (C) 2026 Jacky284 (Clip Euy!) and licensed under the GNU Affero General Public License, version 3 or later. Source files carry an `SPDX-License-Identifier: AGPL-3.0-or-later` header. The AGPL requires anyone who distributes a modified version, or lets others use one over a network, to offer the corresponding source under the same license.

## Dependencies

Dependencies are installed from `requirements.txt` under their own licenses, and Clip Euy! does not relicense them. Published Docker images also include FFmpeg and FFprobe from Debian, under FFmpeg's own license terms. The optional local Whisper provider installs `faster-whisper` from `requirements-whisper.txt`, also under its own license.

`clip_euy/clipper/models/face_detection_yunet_2023mar.onnx` is the YuNet face detection model from [OpenCV Zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet), distributed under the MIT License. Clip Euy! uses it locally with OpenCV `FaceDetectorYN` for vertical reframe face tracking.

`clip_euy/assets/fonts/` bundles six static display and sans-serif font files (`Anton-Regular.ttf`, `BebasNeue-Regular.ttf`, `Montserrat-Regular.ttf`, `Montserrat-Bold.ttf`, `Poppins-Bold.ttf`, `Poppins-ExtraBold.ttf`) from [Google Fonts](https://github.com/google/fonts), distributed under the SIL Open Font License 1.1 (`OFL-1.1`). Clip Euy! passes this directory to FFmpeg `libass` (`fontsdir`) for consistent Studio subtitle rendering across platforms.

## UI and frontend libraries

The browser interface in `clip_euy/templates/` and `clip_euy/assets/ui/` loads third-party frontend packages from public CDNs. Each component stays under its respective upstream terms.

| Component | Role in Clip Euy! | Source |
| --- | --- | --- |
| Tailwind CSS (`cdn.tailwindcss.com`) | Layout and utility styling | `https://cdn.tailwindcss.com` |
| Lucide Icons (`0.469.0`) | Interface icons | `https://unpkg.com/lucide@0.469.0` |
| Google Fonts (`Inter`, `Sora`) | Body and heading typefaces | `https://fonts.googleapis.com` |
| player.style (`sutro`) | Video and audio player web component (`media-theme-sutro`) | `https://cdn.jsdelivr.net/npm/player.style/sutro/+esm` |

## Icons and media

The platform logos in `clip_euy/assets/` are trademarks of their respective owners (YouTube/Google, Instagram/Meta, TikTok/ByteDance, Kick) and are used only to identify the supported services. They are not covered by Clip Euy!'s license.
