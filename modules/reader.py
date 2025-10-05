from plistlib import load as loadfile
from os import makedirs, path
from json import dump as jsondump

from modules.utils import OUTPUT_DIR, READING_LIST_FILENAME

def _parse_reading_list(node: dict) -> list:
    """
    Given the data of the reading list from Safari, parse it into a list of objects
    containing only title and url

    Args:
        node(dict): Dictionary containing data extrated
    Returns:
        list:       Object list containing title and url 
    """
    
    results = []
    
    if isinstance(node, dict):
        if node.get("Title") == "com.apple.ReadingList":
            for child in node.get("Children", []):
                url = child.get("URLString")
                title = child.get("URIDictionary", {}).get("title")
                
                if url:
                    results.append({"title": title, "url": url})
        else:
            for child in node.get("Children", []):
                results.extend(_parse_reading_list(child))
                
    return results

def _save_data(data: list):
    """
    Save data into a file inside the data subfolder as json.

    Args:
        data (str): The content to save.

    Returns:
        None
    """
    
    if not isinstance(data, list):
        raise TypeError("Expected 'data' to be a list")
    
    makedirs(OUTPUT_DIR, exist_ok=True)

    filepath = path.join(OUTPUT_DIR, READING_LIST_FILENAME)
    
    with open(filepath, "w", encoding="utf-8") as f:
        jsondump(data, f, indent=4, ensure_ascii=False)

def extract_reading_list(input_url: str):
    """
    Extract the data from the input url and save it in a json file
    
    Args:
        input_url(str): The url from which the data will be retrieved
    Returns:
        None
    """
    
    with open(input_url, "rb") as f:
        data = loadfile(f)
    
    reading_list = _parse_reading_list(data)
    
    _save_data(reading_list)
