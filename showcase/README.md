# Ultron showcase

A standalone, dependency-free product site for the Windows desktop release. It uses actual app screenshots and a 63-second H.264 recording served as an inline HTML video. This is a showcase, not an interactive browser version of the native application.

Live site: https://ultron-showcase.vercel.app/

## Local preview

From the repository root:

```powershell
python -m http.server 4174 --bind 127.0.0.1 --directory showcase
```

Open http://127.0.0.1:4174. All fonts, images, captions, and video are local files. The site has no backend or analytics integration.

## Vercel

Select `showcase` as the project Root Directory and Other as the framework. No install or build command is needed; output is `.`. Configuration and security headers are in `vercel.json`. Deploy only this folder, not the desktop application or its local data.

The desktop version remains v0.1.0. Publishing this website does not rebuild the installer or move the release tag. Keep release URLs, platform limitations, and AI assistance disclosure accurate when editing the copy.

## Media

- Screenshots: actual Ultron release UI.
- Video: the owner's `ultron-release-v0.1.0.mp4`, compressed without trimming to about 2.2 MB at its original resolution and duration.
- Captions: descriptions of the visible actions, not an audio transcription.
- Public Sans: licensed under SIL Open Font License; see `assets/public-sans-LICENSE.txt`.
