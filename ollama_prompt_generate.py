import ollama
import random

EXAMPLE_PROMPTS = [
    "((hyper-detailed)), lush forest, ancient trees, misty atmosphere, sunbeams filtering through leaves, {moss-covered rocks|gnarled roots}, hidden fairy houses, glowing mushrooms, ((depth of field)), ethereal lighting, 8k resolution",
    "((ultra-realistic)), sprawling cyberpunk metropolis, neon-lit skyscrapers, flying vehicles, holographic billboards, {rain-slicked streets|bustling hover-trains}, intricate architectural details, moody atmospheric lighting, reflective surfaces, 8k resolution",
    "((photorealistic)), vibrant coral reef, diverse tropical fish, {sea turtles|manta rays}, shimmering water caustics, schools of colorful fish, intricate coral formations, sunlight filtering through water, underwater flora, crystal clear water, deep ocean background, 8k resolution",
    "((highly detailed)), expansive desert, towering sand dunes, {ancient ruins|mysterious oasis}, dramatic shadows, heat haze, distant mountains, weathered rock formations, lone nomad figure, golden hour lighting, wispy clouds, 8k resolution",
    "((intricate details)), abstract fractal vines, {emerald|ruby|sapphire} mosaic tiles, spiraling patterns, ((infinite recursion)), gleaming metallic accents, {sacred geometry|mandelbrot set}, iridescent color shifts, flowing organic shapes, 8k resolution"
]

def generate_initial_prompt(user_input):
    example = random.choice(EXAMPLE_PROMPTS)
    response = ollama.chat(model='mistral-small', messages=[
        {'role': 'system', 'content': 'You are a creative assistant that generates detailed Stable Diffusion prompts based on user input. Use parentheses for emphasis and curly braces with pipe-separated options for randomization. Here\'s an example of a good prompt:\n\n' + example},
        {'role': 'user', 'content': f'Create a detailed Stable Diffusion prompt based on this idea: {user_input}. Make sure to include elements like quality descriptors, specific objects or scenes, lighting, atmosphere, and resolution.'}
    ])
    return response['message']['content']

def evolve_prompt(current_prompt, user_feedback):
    response = ollama.chat(model='mistral-small', messages=[
        {'role': 'system', 'content': 'You are a creative assistant that evolves Stable Diffusion prompts based on user feedback. Maintain the existing structure and style of the prompt while incorporating the user\'s suggestions. Use parentheses for emphasis and curly braces with pipe-separated options for randomization.'},
        {'role': 'user', 'content': f'Current prompt: {current_prompt}\nUser feedback: {user_feedback}\nProvide an evolved version of the prompt, incorporating the feedback while maintaining the overall style and structure.'}
    ])
    return response['message']['content']

def display_example_prompts():
    print("\nHere are some example prompts for inspiration:")
    for i, prompt in enumerate(EXAMPLE_PROMPTS, 1):
        print(f"\n{i}. {prompt}")

def main():
    print("Welcome to the Ollama-based Stable Diffusion Prompt Generator!")
    
    display_example_prompts()
    
    # Get initial user input
    user_input = input("\nDescribe the image you want to create (or type 'example' to use a random example): ")
    
    # Generate initial prompt
    if user_input.lower() == 'example':
        current_prompt = random.choice(EXAMPLE_PROMPTS)
    else:
        current_prompt = generate_initial_prompt(user_input)
    
    print("\nInitial Prompt:")
    print(current_prompt)
    
    # Evolve prompt based on user feedback
    while True:
        user_feedback = input("\nEnter feedback to evolve the prompt (or 'quit' to exit): ")
        if user_feedback.lower() == 'quit':
            break
        
        current_prompt = evolve_prompt(current_prompt, user_feedback)
        print("\nEvolved Prompt:")
        print(current_prompt)
    
    print("\nFinal Prompt:")
    print(current_prompt)

if __name__ == "__main__":
    main()

