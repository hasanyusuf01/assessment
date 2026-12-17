import tkinter as tk
import argparse
import subprocess
from pathlib import Path
from collections import deque
import threading
import time
import csv

WIDTH, HEIGHT, RATE = 160, 90, 25
FRAME_BYTES = WIDTH * HEIGHT * 3


def run(args, writer):
    url = f"udp://127.0.0.1:{args.port}"


    common = ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-nostdin"]

    receive = common + ["-probesize", "32768", "-analyzeduration", "100000",
                        "-threads", "1", "-f", "mpegts", "-i", url,
                        "-an", "-pix_fmt", "rgb24", "-fps_mode", "passthrough",
                        "-f", "rawvideo", "pipe:1"]

    send = common + ["-re", "-stream_loop", "-1", "-i", str(args.source), "-an",
                     "-vf", f"fps={RATE},scale={WIDTH}:{HEIGHT}", "-c:v", "libx264",
                     "-preset", "ultrafast", "-tune", "zerolatency", "-g", "25",
                     "-f", "mpegts", url + "?pkt_size=1316"]
                     
    print("Receiver:", subprocess.list2cmdline(receive), flush=True)
    print("Sender:", subprocess.list2cmdline(send), flush=True)

    window = tk.Tk()
    window.title(f"UDP receiver - {args.mode}")
    canvas = tk.Label(window)
    canvas.pack()
    window.update()
    frames = deque(maxlen=1 if args.mode == "fixed" else None)
    lock = threading.Lock()
    received = dropped = displayed = 0
    processes = []
    reader = None


    try:
        receiver = subprocess.Popen(receive, stdout=subprocess.PIPE)
        processes.append(receiver)

        def read_frames():
            nonlocal received, dropped
            while True:
                raw = receiver.stdout.read(FRAME_BYTES)
                if len(raw) != FRAME_BYTES:
                    return
                with lock:
                    if args.mode == "fixed" and frames:
                        dropped += 1
                    frames.append((time.monotonic(), raw))
                    received += 1


        reader = threading.Thread(target=read_frames, daemon=True)
        reader.start()
        time.sleep(0.4)
        sender = subprocess.Popen(send)
        processes.append(sender)
        print("Seconds | Received fps | Displayed fps | Frame age (ms) | Waiting | Dropped", flush=True)
        deadline = time.monotonic() + 12
        start = None
        previous_rx = previous_display = displayed_seconds = 0
        last_age = 0



        while True:
            with lock:
                item = frames.popleft() if frames else None
            if any(p.poll() is not None for p in processes):
                raise RuntimeError("FFmpeg stopped early.")
            if item:
                arrival, raw = item
                if start is None:
                    start = last_sample = arrival
                if args.mode != "normal":
                    time.sleep(0.08)



                picture = tk.PhotoImage(data=b"P6\n160 90\n255\n" + raw, format="PPM")
                canvas.configure(image=picture)
                window.update()
                displayed += 1
                last_age = (time.monotonic() - arrival) * 1000


            else:
                window.update()
                time.sleep(0.002)
            now = time.monotonic()
            if start is None:
                if now > deadline:
                    raise RuntimeError("No decoded frames arrived.")
                continue
            interval = now - last_sample
            if now >= start + displayed_seconds + 1:
                with lock:
                    count, queued, lost = received, len(frames), dropped
                row = [round(now - start, 2), round((count - previous_rx) / interval, 2),
                       round((displayed - previous_display) / interval, 2),
                       round(last_age, 1), queued, lost]
                writer.writerow(row)
                print(*row, sep=" | ", flush=True)
                previous_rx, previous_display, last_sample = count, displayed, now
                displayed_seconds += 1
                if displayed_seconds == args.seconds:
                    break
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.kill()
            process.wait()
        if reader:
            reader.join(timeout=2)
        window.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)


    parser.add_argument("mode", choices=["normal", "backlog", "fixed"])
    parser.add_argument("--source", type=Path, default=Path("source.mp4"))
    parser.add_argument("--seconds", type=int, default=8)
    parser.add_argument("--port", type=int, default=23987)


    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()



    if not args.source.is_file() or args.seconds < 1 or not 1 <= args.port <= 65535:
        parser.error("Supply an existing source file, positive run length and valid UDP port.")
    args.output.mkdir(parents=True, exist_ok=True)

    
    with (args.output / f"{args.mode}.csv").open("w", newline="") as timing_file:
        writer = csv.writer(timing_file)
        writer.writerow(["second", "received_fps", "displayed_fps", "last_frame_age_ms", "queued", "dropped_total"])
        run(args, writer)

