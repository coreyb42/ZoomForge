import argparse
from itertools import product
import os
import json
import logging
import re
import subprocess
import time

from requests.exceptions import ConnectionError, ReadTimeout, ChunkedEncodingError
import webuiapi

from config import *  # Import all configuration variables

def save_progress(output_folder, current_frame, total_frames, current_prompt, current_prompt_index, width, height):
    progress_file = os.path.join(output_folder, 'progress.json')
    progress_data = {
        'current_frame': current_frame,
        'total_frames': total_frames,
        'current_prompt': current_prompt,
        'current_prompt_index': current_prompt_index,
        'width': width,
        'height': height
    }
    with open(progress_file, 'w') as f:
        json.dump(progress_data, f)

def load_progress(output_folder):
    progress_file = os.path.join(output_folder, 'progress.json')
    if os.path.exists(progress_file):
        with open(progress_file, 'r') as f:
            return json.load(f)
    return None

def parse_alternating_elements(prompt):
    pattern = r'\(?\{([^}]+)\}\)?'
    matches = re.findall(pattern, prompt)
    return [match.split('|') for match in matches]

def replace_all_alternating_elements(prompt, replacements):
    def replace_match(match):
        nonlocal replacements
        replacement = replacements.pop(0)
        if match.group(0).startswith('('):
            return f"({replacement})"
        return replacement

    pattern = r'\(?\{([^}]+)\}\)?'
    return re.sub(pattern, replace_match, prompt)

def generate_all_permutations(prompt):
    alternating_elements = parse_alternating_elements(prompt)
    all_combinations = list(product(*alternating_elements))
    return [replace_all_alternating_elements(prompt, list(combination)) for combination in all_combinations]

def zoom_image(api, image, zoom_factor, width, height):
    new_width = int(width / zoom_factor)
    new_height = int(height / zoom_factor)
    left = (width - new_width) // 2
    top = (height - new_height) // 2
    right = left + new_width
    bottom = top + new_height

    cropped_image = image.crop((left, top, right, bottom))

    max_tries = 3
    retries = 0
    result = None
    while retries < max_tries and result is None:
        try:
            result = api.extra_single_image(
                image=cropped_image,
                upscaler_1="4x_NMKD-Superscale-SP_178000_G",
                upscaling_resize=zoom_factor
            )
        except ConnectionError as e:
            logging.error(f"Error connecting to API: {e}")
            retries += 1
            time.sleep(5)
        except ReadTimeout as e:
            logging.error(f"Request timed out: {e}")
            retries += 1
            time.sleep(5)
        except ChunkedEncodingError as e:
            logging.error(f"Chunked encoding error: {e}")
            retries += 1
            time.sleep(5)


    return result.image


def generate_zoomed_sequence(api, initial_prompt, negative_prompt, seed, steps, cfg_scale, width, height,
                             zoom_factor=DEFAULT_ZOOM_FACTOR, count=3, denoising_strength=DEFAULT_DENOISING_STRENGTH,
                             output_folder=None, output_prefix=None, sleep_between_frames=0,
                             hr_upscaler=True, hr_scale=DEFAULT_HR_SCALE, prompt_switch_interval=30,
                             resume_data=None):
    logging.info(f"Initial prompt: {initial_prompt}")

    all_prompts = generate_all_permutations(initial_prompt)
    total_permutations = len(all_prompts)
    logging.info(f"Generated {total_permutations} permutations of the prompt:")

    for i, prompt in enumerate(all_prompts):
        logging.info(f"Permutation {i + 1}/{total_permutations}: {prompt}")

    txt2img_kwargs = {
        "negative_prompt": negative_prompt,
        "seed": seed,
        "steps": steps,
        "cfg_scale": cfg_scale,
        "width": width,
        "height": height,
    }

    if hr_upscaler:
        txt2img_kwargs["enable_hr"] = True
        txt2img_kwargs["hr_scale"] = hr_scale
        txt2img_kwargs["hr_upscaler"] = DEFAULT_HR_UPSCALER
        txt2img_kwargs["hr_second_pass_steps"] = DEFAULT_HR_SECOND_PASS_STEPS
        txt2img_kwargs["denoising_strength"] = DEFAULT_HR_DENOISING_STRENGTH

        width *= hr_scale
        height *= hr_scale

    current_image = None

    start_time = time.time()
    prev_image_time = 0

    if resume_data:
        i = resume_data['current_frame']
        current_prompt_index = resume_data['current_prompt_index']
        current_prompt = resume_data['current_prompt']
        width = resume_data['width']
        height = resume_data['height']
    else:
        i = 0
        current_prompt_index = 0
        current_prompt = all_prompts[0]

    for i in range(i, count):
        iteration_start_time = time.time()
        switched_prompt = False

        if i % prompt_switch_interval == 0 and i > 0:
            current_prompt_index += 1
            if current_prompt_index >= total_permutations:
                current_prompt_index = 0
            current_prompt = all_prompts[current_prompt_index]
            logging.info(f"Switching to prompt {current_prompt_index + 1}/{total_permutations}: {current_prompt}")
            switched_prompt = True

        elapsed_time = iteration_start_time - start_time
        estimated_completion_time = start_time + (elapsed_time / (i + 1)) * count if i > 0 else None

        logging.info(f"Generating image {i + 1}/{count}")
        logging.info(f"Time elapsed: {elapsed_time:.2f} seconds")
        logging.info(f"Previous image generation time: {prev_image_time:.2f} seconds")
        if estimated_completion_time:
            logging.info(f"Estimated completion time: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(estimated_completion_time))}")

        if i == 0:
            # Generate initial image
            txt2img_kwargs["prompt"] = current_prompt
            result = api.txt2img(**txt2img_kwargs)
            current_image = result.image
        else:
            # Generate subsequent images
            zoomed_image = zoom_image(api, current_image, zoom_factor, width, height)

            img2img_kwargs = txt2img_kwargs.copy()
            img2img_kwargs.update({
                "images": [zoomed_image],
                "prompt": current_prompt + '  <lora:more_details:1>',
                "denoising_strength": denoising_strength if not switched_prompt else 2 * denoising_strength,
                "width": width,
                "height": height
            })

            # Remove HR upscaler options for img2img
            img2img_kwargs.pop("enable_hr", None)
            img2img_kwargs.pop("hr_scale", None)
            img2img_kwargs.pop("hr_upscaler", None)
            img2img_kwargs.pop("hr_second_pass_steps", None)
            img2img_kwargs.pop("hr_denoising_strength", None)

            max_tries = 3
            retries = 0
            result = None
            while retries < max_tries and result is None:
                try:
                    result = api.img2img(**img2img_kwargs)
                except ConnectionError as e:
                    logging.error(f"Error connecting to API: {e}")
                    retries += 1
                    time.sleep(5)
                except ReadTimeout as e:
                    logging.error(f"Request timed out: {e}")
                    retries += 1
                    time.sleep(5)
                except ChunkedEncodingError as e:
                    logging.error(f"Chunked encoding error: {e}")
                    retries += 1
                    time.sleep(5)

            if result is None:
                logging.error(f"Failed to generate image {i + 1} after {max_tries} attempts")
                continue

            current_image = result.image
            save_progress(output_folder, i + 1, count, current_prompt, current_prompt_index, width, height)

        filename = os.path.join(output_folder, f"{output_prefix}_{i + 1}.png")
        current_image.save(filename)
        logging.info(f"Saved image {i + 1}/{count} as '{filename}'")

        iteration_end_time = time.time()
        prev_image_time = iteration_end_time - iteration_start_time

        if sleep_between_frames > 0:
            time.sleep(sleep_between_frames)

    logging.info("Image sequence generation complete")

def create_output_folder(output_prefix):
    base_folder = output_prefix
    counter = 0
    while True:
        if counter == 0:
            folder_name = base_folder
        else:
            folder_name = f"{base_folder}_{counter}"
        
        if not os.path.exists(folder_name):
            os.makedirs(folder_name)
            return folder_name
        
        counter += 1

def compile_video(input_folder, output_prefix, framerate):
    input_pattern = os.path.join(input_folder, f"{output_prefix}_%d.png")
    output_file = os.path.join(input_folder, f"{output_prefix}_video.mp4")
    
    ffmpeg_command = [
        "ffmpeg",
        "-framerate", str(framerate),
        "-i", input_pattern,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        output_file
    ]
    
    logging.info("Compiling video from generated images")
    try:
        subprocess.run(ffmpeg_command, check=True, capture_output=True, text=True)
        logging.info(f"Video compilation complete. Output file: {output_file}")
    except subprocess.CalledProcessError as e:
        logging.error(f"Error compiling video: {e.stderr}")

def main():
    parser = argparse.ArgumentParser(description="Generate a sequence of zoomed-in images using Stable Diffusion WebUI API")
    parser.add_argument("--host", default=SD_SERVERS[DEFAULT_SERVER]["host"], help="Stable Diffusion WebUI API host")
    parser.add_argument("--port", type=int, default=SD_SERVERS[DEFAULT_SERVER]["port"], help="Stable Diffusion WebUI API port")
    parser.add_argument("--prompt", required=True, help="Initial prompt for image generation")
    parser.add_argument("--negative_prompt", default=DEFAULT_NEGATIVE_PROMPT, help="Negative prompt")
    parser.add_argument("--seed", type=int, default=-1, help="Seed for image generation (-1 for random)")
    parser.add_argument("--steps", type=int, default=DEFAULT_STEPS, help="Number of steps for image generation")
    parser.add_argument("--cfg_scale", type=float, default=DEFAULT_CFG_SCALE, help="CFG scale for image generation")
    parser.add_argument("--width", type=int, default=960, help="Width of generated images")
    parser.add_argument("--height", type=int, default=640, help="Height of generated images")
    parser.add_argument("--zoom_factor", type=float, default=DEFAULT_ZOOM_FACTOR, help="Zoom factor between iterations")
    parser.add_argument("--count", type=int, default=3, help="Number of images to generate in the sequence")
    parser.add_argument("--denoising_strength", type=float, default=DEFAULT_DENOISING_STRENGTH, help="Denoising strength for img2img")
    parser.add_argument("--output_prefix", default="zoomed_image", help="Prefix for output filenames")
    parser.add_argument("--framerate", type=int, default=DEFAULT_FRAMERATE, help="Framerate for the output video")
    parser.add_argument("--sleep_between_frames", type=float, default=0, help="Sleep duration between frame generations")
    parser.add_argument("--hr_upscaler", action="store_true", help="Use HR upscaler")
    parser.add_argument("--hr_scale", type=float, default=DEFAULT_HR_SCALE, help="HR upscaler scale factor")
    parser.add_argument("--resume", help="Resume rendering from a specific folder")

    args = parser.parse_args()

    # Set up logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    # Create output folder
    output_folder = create_output_folder(args.output_prefix)
    logging.info(f"Created output folder: {output_folder}")

    # Create API client
    api = webuiapi.WebUIApi(host=args.host, port=args.port)
    logging.info("Connected to Stable Diffusion WebUI API")

    if args.resume:
        output_folder = args.resume
        resume_data = load_progress(output_folder)
        if resume_data:
            logging.info(f"Resuming render from frame {resume_data['current_frame']}/{resume_data['total_frames']}")
            args.width = resume_data['width']
            args.height = resume_data['height']
        else:
            logging.error(f"No progress data found in {output_folder}. Starting a new render.")
            resume_data = None
    else:
        output_folder = create_output_folder(args.output_prefix)
        resume_data = None

    # Generate the zoomed sequence
    generate_zoomed_sequence(
        api, args.prompt, args.negative_prompt, args.seed, args.steps, args.cfg_scale,
        args.width, args.height, args.zoom_factor, args.count, args.denoising_strength,
        output_folder, args.output_prefix, args.sleep_between_frames, args.hr_upscaler, args.hr_scale,
        resume_data=resume_data
    )

    # Compile video
    compile_video(output_folder, args.output_prefix, args.framerate)

    logging.info(f"Process complete. Check '{output_folder}' for generated images and video.")

if __name__ == "__main__":
    main()

