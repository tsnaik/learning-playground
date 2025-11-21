import json
import sys
from dotenv import load_dotenv
from jsonschema import validate, ValidationError
from llm_helpers import ask_gemini, ask_ollama


schema_structure = {
  "type": "object",
  "properties": {
    "meta_data": {
      "type": "object",
      "properties": {
        "total_rows_in_image": {"type": "integer"},
        "columns_detected": {
          "type": "array",
          "items": {"type": "string"}
        }
      },
      "required": ["total_rows_in_image", "columns_detected"]
    },
    "data": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "Designation": {"type": "string"},
          "Year of Discovery": {"type": "string"},
          "Year of recovery": {"type": "string"},
          "Notes": {"type": "string"}
        },
        "required": ["Designation", "Year of Discovery", "Year of recovery"]
      }
    }
  },
  "required": ["meta_data", "data"]
}

if __name__ == "__main__":
    load_dotenv() 

    prompt = f"Analyze this image of a table. Extract the data for all entries from the table into a JSON array matching this structure: {json.dumps(schema_structure, indent=2)}"
    image_path = "./test_table_automated.png"

    model_choice = "gemini"  # default
    if len(sys.argv) > 1:
        model_choice = sys.argv[1]

    print(f"analyzing image with {model_choice}...")

    response = None
    if model_choice == "gemini":
        response = ask_gemini(prompt, image_path)
    elif model_choice == "ollama":
        response = ask_ollama(prompt, image_path)
    else:
        print(f"Unknown model: {model_choice}. Please use 'ollama' or 'gemini'.")
        sys.exit(1)

    if response:
        # validate json
        try:
            data = json.loads(response)
            
            # Validate against schema
            try:
                validate(instance=data, schema=schema_structure)
                print("Response validates against schema")
                print(json.dumps(data, indent=2))
            except ValidationError as e:
                print(f"Schema validation failed: {e.message}")
                print(f"Failed at: {' -> '.join(str(p) for p in e.path)}")
                print("\nRaw data:")
                print(json.dumps(data, indent=2))
                
        except json.JSONDecodeError:
            print("Failed to parse JSON. Raw output:")
            print(response)
    else:
        print("No response from model.")
