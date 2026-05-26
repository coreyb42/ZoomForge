import ollama
import random
import argparse
import logging
from sd_zoom import generate_zoomed_sequence, create_output_folder, compile_video
import webuiapi
import os

from config import *  # Import all configuration variables


EXAMPLE_PROMPTS = [
    "((hyper-detailed)), lush forest, ancient trees, misty atmosphere, sunbeams filtering through leaves, {moss-covered rocks|gnarled roots|hidden streams|wildflowers|fallen logs|ferns|ivy vines|mushroom circles|fairy rings|animal footprints}, hidden fairy houses, glowing mushrooms, ((depth of field)), ethereal lighting, 8k resolution",
    "((ultra-realistic)), sprawling cyberpunk metropolis, neon-lit skyscrapers, flying vehicles, holographic billboards, {rain-slicked streets|bustling hover-trains|crowded marketplaces|dark alleyways|street performers|food stalls|cybernetic citizens|street vendors|neon signs|graffiti murals}, intricate architectural details, moody atmospheric lighting, reflective surfaces, 8k resolution",
    "((photorealistic)), vibrant coral reef, diverse tropical fish, {sea turtles|manta rays|dolphins|whale sharks|jellyfish|seahorses|clownfish|angelfish|starfish|octopus}, shimmering water caustics, schools of colorful fish, intricate coral formations, sunlight filtering through water, underwater flora, crystal clear water, deep ocean background, 8k resolution",
    "((highly detailed)), expansive desert, towering sand dunes, {ancient ruins|mysterious oasis|caravan trails|sandstorms|cactus plants|rock arches|desert wildlife|nomad tents|camel caravans|mirages}, dramatic shadows, heat haze, distant mountains, weathered rock formations, lone nomad figure, golden hour lighting, wispy clouds, 8k resolution",
    "((intricate details)), abstract fractal vines, {emerald|ruby|sapphire|amethyst|topaz|opal|garnet|peridot|aquamarine|diamond} mosaic tiles, spiraling patterns, ((infinite recursion)), gleaming metallic accents, {sacred geometry|mandelbrot set|flower of life|golden ratio|metatron's cube|fractal flames|kaleidoscope patterns|tessellations|sierpinski triangle|penrose tiling}, iridescent color shifts, flowing organic shapes, 8k resolution"
]

def setup_logging(output_folder):
    log_file = os.path.join(output_folder, 'sd_zoom.log')
    logging.basicConfig(filename=log_file, level=logging.INFO,
                        format='%(asctime)s - %(levelname)s - %(message)s')
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    logging.getLogger('').addHandler(console)


def generate_initial_prompt(user_input):
    example = random.choice(EXAMPLE_PROMPTS)
    system_content = (
        'You are a creative assistant that generates detailed Stable Diffusion prompts based on user input. '
        'Use one or more sets of parentheses for emphasis, and use only single sets of curly braces with pipe-separated options for randomization. '
        'When using curly braces for randomization, include up to 10 options where appropriate to add visual variety, and include curly brace options in multiple places in the prompt where it makes sense to vary things visually. '
        'Do not use double curly braces. Here\'s an example of a good prompt:\n\n' + example
    )
    user_content = (
        f'Create a detailed Stable Diffusion prompt based on this idea: {user_input}. '
        'Make sure to include elements like quality descriptors, specific objects or scenes, lighting, atmosphere, and resolution. '
        'Use one or more sets of parentheses for emphasis, and single sets of curly braces with pipe-separated options for randomization. '
        'When using curly braces for randomization, include up to 10 options to add visual variety, and include curly brace options in multiple places in the prompt where it makes sense to vary things visually. '
        'Do not use double curly braces. Do not explain.'
    )
    response = ollama.chat(model=OLLAMA_MODEL, messages=[
        {'role': 'system', 'content': system_content},
        {'role': 'user', 'content': user_content}
    ])
    return response['message']['content'].strip()


def generate_prefix(prompt):
    response = ollama.chat(model=OLLAMA_MODEL, messages=[
        {'role': 'system', 'content': 'You are an assistant that generates short, descriptive prefixes for image prompts. The prefix should be 2-3 lowercase words maximum, separated by underscores. For example, "mystical_forest" or "neon_cityscape".'},
        {'role': 'user', 'content': f'Generate a short prefix (2-3 words max, separated by underscores) that summarizes the essence of this prompt:\n\n{prompt}'}
    ])
    prefix = response['message']['content'].strip()
    # Remove anything that is not a letter, number, or underscore
    prefix = ''.join(c for c in prefix if c.isalnum() or c == '_')
    return prefix

def evolve_prompt(current_prompt, user_feedback):
    response = ollama.chat(model=OLLAMA_MODEL, messages=[
        {'role': 'system', 'content': 'You are a creative assistant that evolves Stable Diffusion prompts based on user feedback. Maintain the existing structure and style of the prompt while incorporating the user\'s suggestions. Use one or more sets of parentheses for emphasis and single sets of curly braces with pipe-separated options for randomization.'},
        {'role': 'user', 'content': f'Current prompt: {current_prompt}\nUser feedback: {user_feedback}\nProvide an evolved version of the prompt, incorporating the feedback while maintaining the overall style and structure. Do not explain.'}
    ])
    return response['message']['content'].strip()

def display_example_prompts():
    print("\nHere are some example prompts for inspiration:")
    for i, prompt in enumerate(EXAMPLE_PROMPTS, 1):
        print(f"\n{i}. {prompt}")

def get_user_preferences():
    while True:
        try:
            video_length = int(input("How long do you want the output video to be (in seconds)? "))
            if video_length <= 0:
                raise ValueError
            break
        except ValueError:
            print("Please enter a positive integer for video length.")

    while True:
        try:
            framerate = int(input("Enter the desired framerate (e.g., 5, 10, 15 - 10 is good): "))
            if framerate <= 0:
                raise ValueError
            break
        except ValueError:
            print("Please enter a positive integer for framerate.")

    while True:
        resolution = input("Do you want to use mobile (320x704) or desktop (960x640) resolution? (m/d): ").lower()
        if resolution in ['m', 'd']:
            break
        print("Please enter 'm' for mobile or 'd' for desktop.")

    width, height = (320, 704) if resolution == 'm' else (960, 640)

    while True:
        try:
            pause_duration = float(input("Enter the pause duration between images (in seconds, can be decimal): "))
            if pause_duration < 0:
                raise ValueError
            break
        except ValueError:
            print("Please enter a non-negative number for pause duration.")

    while True:
        use_hr_upscaler = input("Do you want to use hr_upscaler? (y/n): ").lower()
        if use_hr_upscaler in ['y', 'n']:
            use_hr_upscaler = use_hr_upscaler == 'y'
            break
        print("Please enter 'y' for yes or 'n' for no.")

    hr_scale = 1
    if use_hr_upscaler:
        while True:
            try:
                hr_scale = float(input("Enter the hr_upscaler ratio (e.g., 1.5, 2.0): "))
                if hr_scale <= 1:
                    raise ValueError
                break
            except ValueError:
                print("Please enter a number greater than 1 for the hr_upscaler ratio.")

    return video_length, framerate, width, height, pause_duration, use_hr_upscaler, hr_scale

def get_server_choice():
    while True:
        print("Available servers:")
        for i, server in enumerate(SD_SERVERS):
            print(f"{i + 1}. {server['name']} ({server['host']})")
        choice = input(f"Choose a server (1-{len(SD_SERVERS)}), or press Enter for default: ")
        if choice == "":
            return SD_SERVERS[DEFAULT_SERVER]["host"], SD_SERVERS[DEFAULT_SERVER]["port"]
        try:
            index = int(choice) - 1
            if 0 <= index < len(SD_SERVERS):
                return SD_SERVERS[index]["host"], SD_SERVERS[index]["port"]
        except ValueError:
            pass
        print("Invalid choice. Please try again.")

def main():
    parser = argparse.ArgumentParser(description="Generate a zoomed sequence of images using Stable Diffusion with Ollama-generated prompts")
    args = parser.parse_args()

    print("Welcome to the SD Zoom CLI with Ollama Prompt Generation!")

    display_example_prompts()

    user_input = input("\nDescribe the image you want to create (or type 'example' to use a random example): ")

    if user_input.lower() == 'example':
        current_prompt = random.choice(EXAMPLE_PROMPTS)
    else:
        current_prompt = generate_initial_prompt(user_input)

    print("\nInitial Prompt:")
    print(current_prompt)

    while True:
        user_feedback = input("\nEnter feedback to evolve the prompt (or 'done' to proceed): ")
        if user_feedback.lower() == 'done':
            break

        current_prompt = evolve_prompt(current_prompt, user_feedback)
        print("\nEvolved Prompt:")
        print(current_prompt)

    print("\nFinal Prompt:")
    print(current_prompt)

    prefix = generate_prefix(current_prompt)
    print(f"Generated Prefix: {prefix}")

    video_length, framerate, width, height, pause_duration, use_hr_upscaler, hr_scale = get_user_preferences()
    host, port = get_server_choice()

    # Calculate the number of frames based on video length and framerate
    num_frames = video_length * framerate

    # Create API client
    api = webuiapi.WebUIApi(host=host, port=port)

    # Create output folder
    output_folder = create_output_folder(f"output/sd_zoom_{prefix}")
    print(f"\nCreated output folder: {output_folder}")

    # Setup logging
    setup_logging(output_folder)
    logging.info(f"Starting SD Zoom process with prefix: {prefix}")
    logging.info(f"Prompt: {current_prompt}")
    logging.info(f"Video length: {video_length} seconds, Framerate: {framerate} fps, Resolution: {width}x{height}, Server: {host}:{port}")
    logging.info(f"Pause duration: {pause_duration} seconds, Use HR Upscaler: {use_hr_upscaler}, HR Scale: {hr_scale}")

    # Generate the zoomed sequence
    generate_zoomed_sequence(
        api, current_prompt, DEFAULT_NEGATIVE_PROMPT, -1, DEFAULT_STEPS, DEFAULT_CFG_SCALE,
        width, height, DEFAULT_ZOOM_FACTOR, num_frames, DEFAULT_DENOISING_STRENGTH,
        output_folder, f"zoomed_{prefix}",
        sleep_between_frames=pause_duration,
        hr_upscaler=use_hr_upscaler,
        hr_scale=hr_scale
    )

    # Compile video
    compile_video(output_folder, f"zoomed_{prefix}", framerate)

    logging.info(f"Process complete. Output folder: {output_folder}")
    print(f"\nProcess complete. Check '{output_folder}' for generated images and video.")

if __name__ == "__main__":
    main()
