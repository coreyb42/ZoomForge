import webuiapi

# Create API client
api = webuiapi.WebUIApi(host='192.168.68.116', port=7860)

# Generate an image
result = api.txt2img(
    prompt="((high quality)), professional photograph, beautiful landscape, mountains, lake, sunset, vibrant colors",
    negative_prompt="ugly, blurry, low quality",
    seed=1000,
    steps=30,
    cfg_scale=7.5,
    width=960,
    height=640,
    enable_hr=True,
    hr_scale=2,
    hr_upscaler="4x_NMKD-Superscale-SP_178000_G",
    hr_second_pass_steps=20,
    denoising_strength=0.3
)

# Save the generated image
result.image.save("generated_landscape_hires.png")

print("High-resolution image generated and saved as 'generated_landscape_hires.png'")

