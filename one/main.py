"""
Requirements:
input and output: Accept the input file path, output file path, and target resolution as command-line arguments.

Video conversion: Preserve the original aspect ratio. Fit the video within the requested width and height without stretching it. Document how you handle rounding and padding.

Audio handling: Convert audio to AAC and preserve audio/video synchronisation. Inputs without audio should also work.

Playback: Produce a completed MP4 that plays in a current browser supporting H.264 and AAC. State the browser used for verification.

Progress and errors: Show conversion progress and useful messages for missing files, unsupported inputs, and conversion failures. Return a non-zero exit code on failure.

Testing: Demonstrate at least two inputs, including one with audio and one without. Compare input and output codec, resolution, frame rate, and duration.

Technical explanation: Explain when a stream can be copied without re-encoding and when re-encoding is required.



"""
import argparse
import json
import os
import subprocess


class VideoConverter:
    def __init__(self, input_path, output_path, target_resolution):
        self.input_path = input_path
        self.output_path = output_path
        # optional arg
        self.target_resolution = target_resolution



    def convert(self):
        line = "=" * 35
        if not os.path.isfile(self.input_path):
            print(f"Exiting!! \n{line}\nreason: Input file '{self.input_path}' does not exist.")
            return 1

        try:
            video_info = self.get_video_info(self.input_path)
            print("Input file:")
            self.display_video_info(video_info)

            for stream in video_info["streams"]:
                if stream["codec_type"] == "video" and not stream["disposition"]["attached_pic"]:
                    break
            else:

                print(f"Exiting!! \n{line}\nreason: Input has no video track.")
                return 1

            width, height = self.target_resolution or (stream["width"], stream["height"])
            # Round the canvas down to even dimensions for yuv420p.
            width -= width % 2
            height -= height % 2
            if width < 2 or height < 2:
                print(f"Exiting!! \n{line}\nreason: Both dimensions must be at least 2 pixels.")
                return 1

            self.perform_conversion(width, height)
            print("Output file:")
            self.display_video_info(self.get_video_info(self.output_path))
        except (OSError, ValueError, subprocess.CalledProcessError) as error:
            print(f"Exiting!! \n{line}\nreason: error during conversion: {error}")
            return 1

        print("Conversion completed successfully.")
        return 0




    def perform_conversion(self, new_width, new_height):
        command = (
            f"scale={new_width}:{new_height}:force_original_aspect_ratio=decrease:"
            f"force_divisible_by=2:reset_sar=1,pad={new_width}:{new_height}:(ow-iw)/2:(oh-ih)/2:black"
        )
        # Pad the unused space with black bars.
        subprocess.run([
            "ffmpeg", "-hide_banner", "-stats", "-y", "-i", self.input_path,
            "-map", "0:V:0", "-map", "0:a:0?",
            "-vf", command, "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-f", "mp4", self.output_path,
        ], check=True)
    def get_video_info(self, path):
        info = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams","-of", "json", path,], capture_output=True, encoding="utf-8")
        if info.returncode != 0:
            raise ValueError(f"Cannot read '{path}': {info.stderr.strip()}")
        return json.loads(info.stdout)






    def display_video_info(self, video_info):
        format_info = video_info["format"]
        print("File path:", format_info["filename"])
        print("Duration (seconds):", format_info.get("duration", "unknown"))
        for stream in video_info["streams"]:
            print("Stream:", stream["index"], stream["codec_type"], stream.get("codec_name"))
            if stream["codec_type"] == "video":
                print("  Resolution:", stream["width"], "x", stream["height"])
                print("  Average frame rate:", stream["avg_frame_rate"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert a video to H.264 MP4.")

    parser.add_argument("input", help="Path to the original video")
    parser.add_argument("output", help="Path to the converted MP4")


    parser.add_argument("-r", "--resolution", type=json.loads, help="Target size as a list, e.g. [1280,720]")
    args = parser.parse_args()




    if args.resolution is not None:
        if not isinstance(args.resolution, list) or len(args.resolution) != 2:
            parser.error("Resolution must be a list like [1280,720].")
        if any(type(size) is not int or size < 2 for size in args.resolution):
            parser.error("Each dimension must be an integer of at least 2 pixels.")




    converter = VideoConverter(args.input, args.output, args.resolution)

    raise SystemExit(converter.convert())
