# Video conversion tool

This tool saves video as an MP4 file with H.264 video and AAC audio. It also works with silent videos.

## Setup

I tested the tool on Windows with Python 3.11 and FFmpeg 9. The Python script uses only the standard library. To install the tools, run these commands in PowerShell.

```powershell
winget install --id Python.Python.3.11 -e
winget install "FFmpeg (Essentials Build)" --source winget
```

Open a new PowerShell window in the folder containing main.py. This example sets the width to 1280 pixels and the height to 720 pixels. Use a separate output path. The tool overwrites an existing output file.

```powershell
python main.py evidence/audio.mkv example.mp4 -r "[1280,720]"
```

## Design

The tool rounds odd dimensions down to the nearest even number. It scales the picture to fit and adds black bars to center it. A square picture inside a 1280 by 720 frame uses 720 by 720 pixels.

FFmpeg uses the first video track and the first audio track when present. It keeps their timing during conversion. Extra tracks and subtitles are skipped.

A stream can be copied when its codec works in the output container and browser and its settings already match. Resizing the picture or adding bars requires encoding the video again. Changing the audio codec requires encoding the audio again. This tool encodes both selected tracks.

## Tests

Tested both local files(in evidence folder) in Chrome on Windows.
| File | Video size | Playback clock (s) | Total frames |
| --- | --- | --- | --- |
| audio.mp4 | 320 × 180 | 0.00 → 4.00 | 100 |
| silent.mp4 | 320 × 180 | 0.00 → 4.00 | 109 |
