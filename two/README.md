# Event recording

The recorder plays a local video file at its original speed. Type `e` and press Enter to save the previous 5 seconds and the next 10 seconds. Each event prints its time in the source video and the name of the clip.

## Run on Windows

Install Python 3.11 and FFmpeg with ffprobe. The code uses only the Python standard library. In PowerShell:

```powershell
winget install --id Python.Python.3.11 -e
winget install "FFmpeg (Essentials Build)" --source winget
```

Open a new PowerShell window in the folder containing this README. For a manual run, use the supplied 40-second moving test pattern. Wait for the Ready message before typing an event.

```powershell
python main.py evidence/events/source.mp4 clips
```

The program stops when the source ends. Open the MP4 file in the output folder to play the clip. The matching JSON file gives the start and end times in source seconds. Each event also has times relative to its trigger. For example, -5 to +10 means the clip covers the full requested range.

## Design

- Clips use silent 320 × 180 video at 15 frames per second. Trigger times follow the next frame.
- The buffer keeps the last 75 frames, enough for 5 seconds, and drops the oldest frame as each new one arrives.
- A background worker encodes each clip with a new H.264 keyframe while capture continues.
- A second trigger extends the current clip until 10 seconds after the latest trigger.
- Near the start or end of the source, the recorder saves the available frames and reports the missing seconds.

## Test

Run this command and type `e` followed by Enter about 7, 24 and 28 seconds after Ready appears.

```powershell
python main.py evidence/events/source.mp4 clips/events
```

The first trigger should produce a 15-second clip. The next two share one clip of about 19 seconds. In the saved example, the first clip covers seconds 2–17 and the second covers seconds 19–38.

Run the short source and press `e` followed by Enter about 1 second after Ready appears.

```powershell
python main.py evidence/short/source.mp4 clips/short
```

The clip should cover the full 4 seconds. Open the MP4s to check playback. Use these commands to see the trigger times, missing seconds and measured clip durations. Manual trigger times may differ slightly from the examples under `evidence`.

```powershell
Get-ChildItem clips -Recurse -Filter '*.json' | Get-Content
Get-ChildItem clips -Recurse -Filter '*.mp4' | ForEach-Object {
    $_.Name
    ffprobe -v error -show_entries format=duration -of csv=p=0 $_.FullName
}
```
