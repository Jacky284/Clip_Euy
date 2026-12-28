# Roadmap

Release status, planned work, and release history for **Clip Euy!**. See [README.md](README.md) for setup and usage, and [MCP.md](MCP.md) for AI agent integration.

## Current release

Latest version: [v1.0.0](https://github.com/Jacky284/Clip_Euy/releases/tag/v1.0.0) (local media downloader, TikTok Optimizer, Full Video Studio, and AI Short Clips workspace with 4 subtitle styles and Moonlit Night & Origami Day themes). See the [release notes](https://github.com/Jacky284/Clip_Euy/releases/tag/v1.0.0) for changes.

## Planned

Items below are listed by priority rather than tied to fixed version numbers, so maintenance fixes can ship at any time.

### Near term

- **Long-VOD audio scoring and boundary polish.** Add ranged audio scoring on shortlisted candidates for streams over 2 hours and refine clip start and end boundaries, verified against the `eval/` recall suite.

### Later

- **Full Video Studio captions.** Bring inline subtitle editing and caption styles into Full Video Studio and Video Trimmer workspaces.
- **Local video file import.** Load local recordings from OBS, cameras, or offline podcasts directly into AI Clipper and Full Video Studio without uploading to a platform first.
- **Batch clip export and job queue.** Export multiple clips from one workspace in a single pass and queue multiple URLs without waiting for each job to finish manually.

## Release history

| Version | Summary |
|---------|---------|
| [v1.0.0](https://github.com/Jacky284/Clip_Euy/releases/tag/v1.0.0) | Initial release of **Clip Euy!**: multi-platform downloader (YouTube, Kick, Instagram Reels, TikTok), TikTok Anti-Blur Optimizer, Full Video Studio NLE, AI Short Clips with Zero-API local scoring, Origami Papercraft Day/Night UI themes, and MCP server integration. |
