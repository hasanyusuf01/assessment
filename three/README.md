# Video delay investigation

This experiment plays a file over UDP on the same computer. A small window displays the decoded video. Three runs show how the age of a displayed frame changes when the receiver cannot keep up.

## Run the tests

Tested on Windows with Python 3.11, Tkinter and FFmpeg 9.0.2. Use a desktop session. Install Python with Tcl/Tk enabled and put FFmpeg on the command path. From this folder, run these commands one at a time.

```powershell
python main.py normal
python main.py backlog
python main.py fixed
```

Each run takes eight measured seconds and saves its timing measurements in results/ under the mode name. The original measurements are in evidence/. The terminal shows the sender and receiver commands, any FFmpeg warnings and one row of measurements each second. Use `--port 23988` if the default port is busy. Use `--seconds 20` for a longer run.

The included source.mp4 is a moving test pattern. To create another copy, run the following command and pass `--source pattern.mp4` to each run.

```powershell
ffmpeg -f lavfi -i testsrc2=size=160x90:rate=25 -t 10 -c:v libx264 -pix_fmt yuv420p pattern.mp4
```

## How the test works

- Each run sends the same H.264 video over local UDP at 25 frames per second, with the same encoder and decoder.
- **normal** displays each decoded frame as soon as it arrives.
- **backlog** keeps every frame and adds 80 ms of work per display update. A new frame arrives every 40 ms.
- **fixed** keeps the same workload but replaces the waiting frame with the newest one. The preview skips frames to stay current.
- Frame age runs from decoded frame arrival to window update. It excludes earlier video stages and physical monitor delay.

## How to investigate the original stream

- For blocky frames, decode a recording from the sender to check whether the damage starts at the source.
- Compare packet continuity counters with decoder warnings. A damaged reference frame can affect later pictures until a clean one arrives.
- Repeat with zero loss and a known loss rate. Keep encoder settings fixed and record when damage starts and clears.
- For growing delay, log source, arrival, decode and display times alongside queue depth. A visible source timestamp and shared clock measure total delay.
- Repeat with display processing bypassed. A growing display queue points to slow processing. Delay before that queue points upstream.

## Recorded results

These eight-second runs confirm a local display backlog. The cause of the original stream problems remains open.

| Mode | Final received frames/s | Final displayed frames/s | Frame age near 1 s | Frame age near 8 s | Frames waiting at end |
| --- | ---: | ---: | ---: | ---: | ---: |
| Normal | 25.00 | 25.00 | 0 ms | 0 ms | 0 |
| Backlog | 25.59 | 11.81 | 750 ms | 4,453 ms | 111 |
| Fixed | 25.59 | 11.81 | 78 ms | 94 ms | 1 |

With the slow receiver, delay grew throughout the test. With the fix, the sampled ages stayed between 78 and 110 milliseconds while the receiver discarded 111 waiting frames. The display still updated about 12 times per second, consistent with the deliberately slow processing.

## FFmpeg commands used

The application starts the receiver first. Its standard output carries raw video frames into Python. These are the commands printed for the recorded runs.

```powershell
ffmpeg -hide_banner -loglevel warning -nostdin -probesize 32768 -analyzeduration 100000 -threads 1 -f mpegts -i udp://127.0.0.1:23987 -an -pix_fmt rgb24 -fps_mode passthrough -f rawvideo pipe:1
ffmpeg -hide_banner -loglevel warning -nostdin -re -stream_loop -1 -i source.mp4 -an -vf fps=25,scale=160:90 -c:v libx264 -preset ultrafast -tune zerolatency -g 25 -f mpegts "udp://127.0.0.1:23987?pkt_size=1316"
```
