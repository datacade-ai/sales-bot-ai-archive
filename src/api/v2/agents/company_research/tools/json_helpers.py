import json
import re
from typing import Dict, List, Union

def parse_json_safely(content: str, key: str = "questions") -> Dict[str, List[str]]:
    """
    Safely parse JSON content and ensure it returns in expected format with specified key.
    
    Args:
        content (str): JSON string to parse
        key (str): Expected key in the JSON structure (defaults to "questions")
    
    Returns:
        Dict[str, List[str]]: Parsed data in format {key: [items]}
    """
    try:
        # Try to parse the JSON content
        data = json.loads(content)
        
        # Check if the response has the expected structure
        if isinstance(data, dict) and key in data and isinstance(data[key], list):
            return data
        
        # If response is a list directly, convert to expected format
        if isinstance(data, list):
            return {key: data}
            
        # If we get unexpected format, create default structure
        print("Warning: Unexpected response format. Converting to standard format.")
        if isinstance(data, dict):
            # Extract any list values from the dict
            for value in data.values():
                if isinstance(value, list):
                    return {key: value}
        
        # If no valid items found, return empty list
        return {key: []}
        
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON response: {e}")
        # If JSON parsing fails, try to extract questions using regex
        try:
            # Look for text that appears to be questions
            items = re.findall(r'"([^"]*\?)"', content)
            if items:
                return {key: items}
        except Exception as regex_error:
            print(f"Error extracting with regex: {regex_error}")
        
        return {key: []}
    except Exception as e:
        print(f"Unexpected error processing response: {e}")
        return {key: []} 