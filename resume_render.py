import argparse
import logging
import os
import sys

from sd_zoom import generate_zoomed_sequence, compile_video, load_progress
import webuiapi
from config import *

def setup_logging(output_folder):
    log_file = os.path.join(output_folder, 'sd_zoom_resume.log')
    logging.basicConfig(filename=log_file, level=logging.INFO,
                        format='%(asctime)s - %(levelname)s - %(message)s')
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    logging.getLogger('').addHandler(console)

def main():
    parser = argparse.ArgumentParser(description="Resume a Stable Diffusion zoomed sequence render")
    parser.add_argument("folder", help="Folder containing the interrupted render")
    args = parser.parse_args()

    if not os.path.exists(args.folder):
        print(f"Error: Folder '{args.folder}' does not exist.")
        sys.exit(1)

    setup_logging(args.folder)
    logging.info(f"Resuming render from folder: {args.folder}")

    resume_data = load_progress(args.folder)
    if not resume_data:
        logging.error(f"No progress data found in {args.folder}. Unable to resume.")
        sys.exit(1)

    logging.info(f"Loaded progress data: Frame {resume_data['current_frame']}/{resume_data['total_frames']}")
    logging.info(f"Image dimensions: {resume_data['width']}x{resume_data['height']}")

    # Create API client
    api = webuiapi.WebUIApi(host=SD_SERVERS[DEFAULT_SERVER]["host"], port=SD_SERVERS[DEFAULT_SERVER]["port"])
    logging.info("Connected to Stable Diffusion WebUI API")

    # Extract parameters from the first image filename
    first_image = next(f for f in os.listdir(args.folder) if f.endswith('.png'))
    output_prefix = first_image.rsplit('_', 1)[0]

    # Generate the zoomed sequence
    generate_zoomed_sequence(
        api, resume_data['current_prompt'], DEFAULT_NEGATIVE_PROMPT, -1, DEFAULT_STEPS, DEFAULT_CFG_SCALE,
        resume_data['width'], resume_data['height'], DEFAULT_ZOOM_FACTOR, resume_data['total_frames'], DEFAULT_DENOISING_STRENGTH,
        args.folder, output_prefix, DEFAULT_SLEEP_BETWEEN_FRAMES, True, DEFAULT_HR_SCALE,
        resume_data=resume_data
    )

    # Compile video
    compile_video(args.folder, output_prefix, DEFAULT_FRAMERATE)

    logging.info(f"Resume process complete. Check '{args.folder}' for generated images and video.")

if __name__ == "__main__":
    main()
