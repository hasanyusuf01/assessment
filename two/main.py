import argparse
import subprocess
import threading
import sys
from uuid import uuid4
import time
from collections import deque
import json
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Full, Queue
from pathlib import Path



FPS = 15
WIDTH, HEIGHT = 320, 180
FRAME_BYTES = WIDTH * HEIGHT * 3 // 2
PRE = 5 * FPS
POST = 10 * FPS


class Clip:
    def __init__(self, folder, history, boundary):
        self.path = folder / f"clip-{boundary:06d}-{uuid4().hex[:8]}.mp4"
        self.start = boundary - len(history)
        self.end = boundary
        self.events = [boundary]
        self.history = list(history)
        self.frames = Queue(maxsize=PRE)
        self.closed = threading.Event()

    def save(self):
        temporary = self.path.with_suffix(".partial.mp4")
        command = [
            "ffmpeg", "-v", "error", "-nostdin", "-f", "rawvideo","-pixel_format", "yuv420p", "-video_size", f"{WIDTH}x{HEIGHT}","-framerate", str(FPS), "-i", "pipe:0", "-c:v", "libx264","-preset", "veryfast", "-movflags", "+faststart", str(temporary),
        ]




        try:
            with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
                with encoder.stdin as pipe:
                    for frame in self.history:
                            pipe.write(frame)
                    self.history.clear()
                    while True:
                                try:
                                    frame = self.frames.get(timeout=0.05)
                                except Empty:
                                    if self.closed.is_set() and self.frames.empty():
                                        break
                                    continue
                                pipe.write(frame)
                if encoder.wait():
                        raise RuntimeError("FFmpeg failed to save the clip.")
            temporary.replace(self.path)



        finally:
                            temporary.unlink(missing_ok=True)

        def seconds(frames):
            return round(frames / FPS, 3)

        report = {"clip": self.path.name, "start": seconds(self.start),"end": seconds(self.end), "events": []}



        for event in self.events:


            before, after = event - self.start, self.end - event
            report["events"].append({"trigger": seconds(event), "relative_start": -seconds(before),"relative_end": seconds(after), "missing_pre": seconds(max(0, PRE - before)),"missing_post": seconds(max(0, POST - after)),
            })


        self.path.with_suffix(".json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("Saved", json.dumps(report), flush=True)


def read_keys(keys):
    for line in sys.stdin:
        if line.strip().lower() == "e":
            keys.put("event")


def record(source, folder):
    folder.mkdir(parents=True, exist_ok=True)
    history = deque(maxlen=PRE)
    keys = Queue()
    threading.Thread(target=read_keys, args=(keys,), daemon=True).start()
    filters = (f"fps={FPS},scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease:"f"force_divisible_by=2:reset_sar=1,pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2")
    command = ["ffmpeg", "-v", "error", "-nostdin", "-i", str(source), "-map", "0:V:0","-vf", filters, "-pix_fmt", "yuv420p", "-f", "rawvideo", "pipe:1"]
    boundary = 0
    clip = None
    jobs = []



    with ThreadPoolExecutor(max_workers=2) as writers, subprocess.Popen(command, stdout=subprocess.PIPE) as decoder:
                    try:
                        while True:
                            frame = decoder.stdout.read(FRAME_BYTES)
                            if not frame:
                                                break
                            if len(frame) != FRAME_BYTES:
                                                raise RuntimeError("Source ended with an incomplete frame.")


                            if boundary == 0:
                                                started = time.monotonic()
                                                print("Ready. Type e and press Enter to record an event.", flush=True)
                            time.sleep(max(0, started + boundary / FPS - time.monotonic()))
                            for job in jobs[:]:
                                if job.done():
                                                    job.result()
                                                    jobs.remove(job)
                            while not keys.empty():

                                keys.get_nowait()


                                if clip is None:
                                    clip = Clip(folder, history, boundary)
                                    jobs.append(writers.submit(clip.save))
                                else:
                                    clip.events.append(boundary)
                                print(f"Event at {boundary / FPS:.3f}s -> {clip.path.name}", flush=True)



                            if clip:
                                try:
                                    clip.frames.put_nowait(frame)
                                except Full:
                                    raise RuntimeError("Encoder fell more than 5 seconds behind capture.")
                                clip.end = boundary + 1
                                if clip.end >= clip.events[-1] + POST:
                                    clip.closed.set()
                                    clip = None
                            history.append(frame)
                            boundary += 1
                        if decoder.wait() or boundary == 0:
                            raise RuntimeError("Cannot read video from the source.")
                    finally:
                        decoder.stdout.close()
                        if decoder.poll() is None:
                            decoder.kill()
                        if clip:
                            clip.closed.set()
                    for job in jobs:
                        job.result()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Save video around keyboard events.")
    parser.add_argument("source", type=Path, help="Local video file")
    parser.add_argument("folder", type=Path, help="Folder for MP4 clips and timing reports")
    args = parser.parse_args()
    try:
        record(args.source, args.folder)
    except (OSError, RuntimeError) as error:
        sys.exit(str(error))
