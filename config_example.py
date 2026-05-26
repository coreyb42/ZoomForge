# Stable Diffusion Server Configuration
SD_SERVERS = [
    {
        "name": "Server 1",
        "host": "192.168.1.2",
        "port": 7860
    },
    {
        "name": "Server 2",
        "host": "192.168.1.3",
        "port": 7860
    }
]

# Default server (index in SD_SERVERS list)
DEFAULT_SERVER = 0

# Other configuration options
DEFAULT_NEGATIVE_PROMPT = "ugly, blurry, low quality"
DEFAULT_STEPS = 20
DEFAULT_CFG_SCALE = 7.5
DEFAULT_ZOOM_FACTOR = 1.01
DEFAULT_DENOISING_STRENGTH = 0.05
DEFAULT_FRAMERATE = 15
DEFAULT_SLEEP_BETWEEN_FRAMES = 0.0

# HR Upscaler defaults
DEFAULT_HR_UPSCALER = "4x_NMKD-Superscale-SP_178000_G"
DEFAULT_HR_SCALE = 2
DEFAULT_HR_SECOND_PASS_STEPS = 20
DEFAULT_HR_DENOISING_STRENGTH = 0.3

# Ollama model for prompt generation
OLLAMA_MODEL = "mistral-small"
