import ollama

def test_ollama_connection():
    try:
        # Send a simple chat message to the mistral-small model
        response = ollama.chat(model='mistral-small', messages=[
            {
                'role': 'user',
                'content': 'Hello, can you hear me?',
            },
        ])
        
        # Print the model's response
        print("Ollama Response:")
        print(response['message']['content'])
        
        print("\nConnection test successful!")
    except Exception as e:
        print(f"Error: Failed to connect to Ollama. {str(e)}")

if __name__ == "__main__":
    print("Testing connection to Ollama using mistral-small model...")
    test_ollama_connection()

